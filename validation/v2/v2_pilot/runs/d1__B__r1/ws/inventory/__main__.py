"""Allow `python3 -m inventory`."""

import sys

from .cli import main

sys.exit(main())
