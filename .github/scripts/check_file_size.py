"""Check the line limit for Python sources, excluding generated and vendor files."""

from pathlib import Path


def main() -> None:
    """Report every oversized module in a single failed check."""
    oversized = []
    for folder in ("src", "tests", "scripts", "training", ".github/scripts"):
        for path in Path(folder).rglob("*.py"):
            lines = len(path.read_text(encoding="utf-8").splitlines())
            if lines > 1500:
                oversized.append(f"{path}: {lines} lines (limit 1500)")
    if oversized:
        raise SystemExit("\n".join(oversized))


if __name__ == "__main__":
    main()
