import os
import tempfile
import unittest
from datetime import date

from todoapp.cli.commands import run
from todoapp.models.recurrence import Recurrence
from todoapp.reports.report import build_report
from todoapp.services.task_service import TaskService
from todoapp.storage.jsonstore import JsonStore
from todoapp.utils.dates import parse_date

D = date(2024, 1, 31)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "t.json")
        self.svc = TaskService(JsonStore(self.path))

    def tearDown(self):
        self.tmp.cleanup()


class TestDatesAndRecurrence(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_date("+2w", D), date(2024, 2, 14))
        self.assertEqual(parse_date("tomorrow", D), date(2024, 2, 1))
        with self.assertRaises(ValueError):
            parse_date("nope", D)

    def test_monthly_clamps(self):
        self.assertEqual(Recurrence.parse("monthly").next_date(D), date(2024, 2, 29))
        self.assertEqual(Recurrence.parse("2w").next_date(D), date(2024, 2, 14))
        with self.assertRaises(ValueError):
            Recurrence.parse("0d")


class TestService(Base):
    def test_persistence_and_filters(self):
        self.svc.add_task("a", D, "work", ["x", "X"], date(2024, 1, 1))
        self.svc.add_task("b", D, "home", due=date(2024, 3, 1))
        again = TaskService(JsonStore(self.path))
        self.assertEqual(len(again.db.tasks), 2)
        self.assertEqual(again.db.tasks[0].tags, ["x"])
        self.assertEqual([t.title for t in again.list_tasks(D, overdue=True)], ["a"])
        self.assertEqual([t.title for t in again.list_tasks(D, project="home")], ["b"])

    def test_recurring_complete(self):
        t = self.svc.add_task("r", D, due=date(2024, 1, 30), recurrence="weekly")
        done, nxt = self.svc.complete(t.id, D)
        self.assertTrue(done.done)
        self.assertEqual(nxt.due, date(2024, 2, 6))
        self.assertEqual(len(self.svc.list_tasks(D)), 1)

    def test_errors(self):
        with self.assertRaises(ValueError):
            self.svc.add_task("r", D, recurrence="daily")
        with self.assertRaises(KeyError):
            self.svc.complete(99, D)


class TestReportAndCli(Base):
    def test_report(self):
        self.svc.add_task("a", D, "work", ["x"], date(2024, 1, 1))
        t = self.svc.add_task("b", D, "work", ["x"], D)
        self.svc.complete(t.id, D)
        r = build_report(self.svc.db.tasks, D)
        self.assertEqual((r["total"], r["open"], r["done"], r["overdue"]), (2, 1, 1, 1))
        self.assertEqual(r["tags"], {"x": 1})

    def test_cli(self):
        self.assertEqual(run(["--file", self.path, "add", "hi", "-d", "today", "-r", "daily"]), 0)
        self.assertEqual(run(["--file", self.path, "report"]), 0)
        self.assertEqual(run(["--file", self.path, "done", "42"]), 1)


if __name__ == "__main__":
    unittest.main()
