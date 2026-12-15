"""Train and check a first-person CNN from a local game workspace."""

import argparse
from pathlib import Path

from .train import train


def main() -> None:
    """Keep the original screenshots, trained run and installed game in separate folders."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Workspace from new_project.py --first-person")
    parser.add_argument(
        "destination", type=Path, help="New run directory outside the profiles folder"
    )
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--epochs", type=int, default=40)
    args = parser.parse_args()
    try:
        report = train(args.project, args.destination, epochs=args.epochs, device=args.device)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    result = report["test"]
    print(f"Selected epoch {report['selected_epoch']} · Test accuracy {result['accuracy']:.1%}")
    print(f"False activations on unknown views: {result['false_activations']}")
    print(f"Review {args.destination / 'metrics.json'} before copying the game folder.")


if __name__ == "__main__":
    main()
