import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.loader import discover, load
from pipeline.runner import run_pipeline
from pipeline.report import format_report


class PipelineTests(unittest.TestCase):
    def test_discover(self):
        self.assertEqual(set(discover()), {"lowercase", "strip_punctuation", "word_count"})

    def test_unknown_plugin(self):
        with self.assertRaises(KeyError):
            load(["nope"])

    def test_run(self):
        text, m = run_pipeline("Hello, hello World!", ["lowercase", "strip_punctuation", "word_count"])
        self.assertEqual(text, "hello hello world")
        self.assertEqual(m["total_words"], 3)
        self.assertEqual(m["top_words"][0], ("hello", 2))

    def test_order_matters(self):
        _, m = run_pipeline("A a", ["word_count", "lowercase"])
        self.assertEqual(m["unique_words"], 2)

    def test_report(self):
        out = format_report("f.txt", ["lowercase"], "x", {"k": 1})
        self.assertIn("k: 1", out)


if __name__ == "__main__":
    unittest.main()
