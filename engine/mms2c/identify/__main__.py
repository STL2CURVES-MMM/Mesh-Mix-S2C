# identify/__main__.py: new 2026-12-13. python -m mms2c.identify FILE [FILE...]
import sys

from .verdict import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
