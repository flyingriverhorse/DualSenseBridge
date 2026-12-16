"""Offline comparisons for the 007 CNN, with one access point to the training package."""

from typing import TYPE_CHECKING

# A numeric directory is valid for python -m but cannot head a Python import statement.
if TYPE_CHECKING:
    from hud import data, evaluate, prepare
else:
    from ..hud import data, evaluate, prepare

__all__ = ["data", "evaluate", "prepare"]
