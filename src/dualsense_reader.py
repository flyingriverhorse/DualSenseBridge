"""Launch dualsense reader from source."""

from pathlib import Path
import sys

if __name__ == "__main__":
    if not __package__ and not getattr(sys, "frozen", False):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src.controller.dualsense_reader import main

    sys.exit(main())
