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
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--file", self.path, *args])
        return code, out.getvalue(), err.getvalue()

    def test_add_list_low_remove(self):
        self.assertEqual(self.run_cli("add", "bolt", "1", "--min", "4")[0], 0)
        self.assertIn("bolt", self.run_cli("list")[1])
        self.assertIn("bolt", self.run_cli("low")[1])
        self.assertEqual(self.run_cli("remove", "bolt")[0], 0)
        self.assertIn("empty", self.run_cli("list")[1])

    def test_error_exit_code(self):
        code, _, err = self.run_cli("remove", "ghost")
        self.assertEqual(code, 1)
        self.assertIn("no such item", err)


if __name__ == "__main__":
    unittest.main()
