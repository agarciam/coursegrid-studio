"""Support python -m coursegrid_studio as an alternative to the installed command."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
