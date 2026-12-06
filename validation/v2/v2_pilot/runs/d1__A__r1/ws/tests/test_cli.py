import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from inventory.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = str(Path(temp.name) / "data.json")

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--file", self.path, *args])
        return code, out.getvalue(), err.getvalue()

    def test_add_then_low(self):
        self.assertEqual(self.run_cli("add", "nut", "1", "--min", "3")[0], 0)
        code, out, _ = self.run_cli("low")
        self.assertEqual(code, 0)
        self.assertIn("nut", out)

    def test_error_exit_code(self):
        code, _, err = self.run_cli("remove", "missing")
        self.assertEqual(code, 1)
        self.assertIn("no such item", err)


if __name__ == "__main__":
    unittest.main()
