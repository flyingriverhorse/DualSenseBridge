"""Launch the DualSense Bridge desktop app from source or the packaged executable."""

from pathlib import Path
import sys

if __name__ == "__main__":
    if not __package__ and not getattr(sys, "frozen", False):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src.ui.app import main

    sys.exit(main())
