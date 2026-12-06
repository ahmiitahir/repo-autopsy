import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from inventory.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = str(Path(folder.name) / "data.json")

    def run_cli(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = main(["--file", self.path, *args])
        return code, output.getvalue()

    def test_full_flow(self):
        self.assertEqual(self.run_cli("add", "nut", "1", "--min", "4")[0], 0)
        self.assertIn("nut: quantity 1", self.run_cli("list")[1])
        self.assertIn("nut", self.run_cli("low")[1])
        self.assertEqual(self.run_cli("remove", "nut")[0], 0)
        self.assertIn("empty", self.run_cli("list")[1])

    def test_error_exit_code(self):
        code, output = self.run_cli("remove", "ghost")
        self.assertEqual(code, 1)
        self.assertIn("no such item", output)
