"""Path validation for local training commands that read or create files."""

import argparse
from pathlib import Path


def workspace_path(parser: argparse.ArgumentParser, value: str) -> Path:
    """Keep command-line paths inside the working tree, including through links."""
    root = Path.cwd().resolve()
    try:
        relative = Path(value).resolve().relative_to(root)
    except (OSError, RuntimeError, ValueError):
        parser.error(f"Choose a path inside {root}.")
    if not relative.parts:
        parser.error("Choose a file or subdirectory, not the working directory itself.")
    return root / relative
