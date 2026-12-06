"""Entry point: python -m todoapp."""
import sys

from todoapp.cli.commands import run

if __name__ == "__main__":
    sys.exit(run())
