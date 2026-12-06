"""CLI entry point: python main.py INPUT.txt [--config order.json]"""
import argparse

from pipeline.config import load_order
from pipeline.report import format_report
from pipeline.runner import run_pipeline


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input")
    ap.add_argument("--config")
    args = ap.parse_args(argv)
    order = load_order(args.config)
    with open(args.input, encoding="utf-8") as f:
        text = f.read()
    result, metrics = run_pipeline(text, order)
    print(format_report(args.input, order, result, metrics))


if __name__ == "__main__":
    main()
