"""Path validation for local training commands that read or create files."""

import argparse
from pathlib import Path


def workspace_path(value: str) -> Path:
    """Keep command-line paths inside the working tree, including through links."""
    root = Path.cwd().resolve()
    path = Path(value).resolve()
    if path == root or not path.is_relative_to(root):
        raise argparse.ArgumentTypeError(f"Choose a path inside {root}.")
    return path
