"""Entry point for `python3 -m inventory`.

Allowed imports: __main__ -> cli -> (service, storage) -> models.
"""
import sys

from inventory.cli import main

sys.exit(main())
