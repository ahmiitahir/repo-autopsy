"""CLI entry point: python main.py INPUT.txt [--config CONFIG.json]"""
import argparse

from textpipe.config import load_order
from textpipe.pipeline import run_pipeline
from textpipe.report import build_report


def main(argv=None):
    p = argparse.ArgumentParser(description="Text-processing pipeline")
    p.add_argument("input")
    p.add_argument("--config")
    args = p.parse_args(argv)
    order = load_order(args.config)
    with open(args.input, encoding="utf-8") as f:
        text = f.read()
    result, stats = run_pipeline(text, order)
    print(build_report(order, text, result, stats))


if __name__ == "__main__":
    main()
