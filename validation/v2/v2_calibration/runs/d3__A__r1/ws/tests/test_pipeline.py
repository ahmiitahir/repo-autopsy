import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from textpipe.config import DEFAULT_ORDER
from textpipe.loader import discover
from textpipe.pipeline import run_pipeline
from textpipe.report import build_report


class PipelineTests(unittest.TestCase):
    def test_discover(self):
        self.assertEqual(set(discover()), set(DEFAULT_ORDER))

    def test_default_order(self):
        out, stats = run_pipeline("Hello, World! hello.", DEFAULT_ORDER)
        self.assertEqual(out, "hello world hello")
        self.assertEqual(stats["word_count"], 3)
        self.assertEqual(stats["unique_words"], 2)

    def test_order_matters(self):
        _, stats = run_pipeline("A a", ["word_count", "lowercase"])
        self.assertEqual(stats["unique_words"], 2)

    def test_unknown_plugin(self):
        with self.assertRaises(KeyError):
            run_pipeline("x", ["nope"])

    def test_report(self):
        out, stats = run_pipeline("Hi!", DEFAULT_ORDER)
        self.assertIn("word_count: 1", build_report(DEFAULT_ORDER, "Hi!", out, stats))


if __name__ == "__main__":
    unittest.main()
