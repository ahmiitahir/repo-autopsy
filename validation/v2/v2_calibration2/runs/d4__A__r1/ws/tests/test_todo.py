import tempfile
import unittest
from datetime import date
from pathlib import Path

from todo.cli.app import main
from todo.models.database import Database
from todo.models.recurrence import Recurrence
from todo.services.report import build_report
from todo.services.task_service import TaskService
from todo.storage.json_store import JsonStore
from todo.utils.dates import add_months, parse_date

TODAY = date(2026, 1, 15)


class Tests(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(parse_date("+3d", TODAY), date(2026, 1, 18))
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        with self.assertRaises(ValueError):
            parse_date("nope")

    def test_recurrence(self):
        self.assertEqual(Recurrence.parse("2w").next_after(TODAY), date(2026, 1, 29))
        with self.assertRaises(ValueError):
            Recurrence.parse("x")

    def test_recurring_complete_spawns_next(self):
        svc = TaskService(Database())
        t = svc.add_task("water", due=TODAY, recurrence=Recurrence.parse("weekly"))
        nxt = svc.complete(t.id, TODAY)
        self.assertEqual(nxt.due, date(2026, 1, 22))
        self.assertTrue(t.done)

    def test_report(self):
        svc = TaskService(Database())
        svc.add_task("a", tags=["x"], due=date(2026, 1, 1))
        svc.add_task("b", due=date(2026, 1, 17))
        r = build_report(svc.db, TODAY)
        self.assertEqual(len(r["overdue"]), 1)
        self.assertEqual(len(r["due_this_week"]), 1)
        self.assertEqual(r["by_tag"], {"x": 1})

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "t.json")
            self.assertEqual(main(["--file", f, "project", "add", "work"], TODAY), 0)
            self.assertEqual(main(["--file", f, "add", "ship", "-p", "work", "-t", "a",
                                   "-d", "2026-01-20", "-r", "daily"], TODAY), 0)
            self.assertEqual(main(["--file", f, "done", "1"], TODAY), 0)
            db = JsonStore(f).load()
            self.assertEqual(len(db.tasks), 2)
            self.assertEqual(db.tasks[1].due, date(2026, 1, 21))
            self.assertEqual(main(["--file", f, "add", "x", "-p", "nope"], TODAY), 1)
            self.assertEqual(main(["--file", f, "report"], TODAY), 0)


if __name__ == "__main__":
    unittest.main()
