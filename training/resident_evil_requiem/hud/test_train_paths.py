"""Requiem training should only use local inputs and a fresh output directory."""

from unittest.mock import patch

import pytest

from training.resident_evil_requiem.hud import train


def test_training_arguments_stay_in_workspace(tmp_path, monkeypatch):
    root = tmp_path / "workspace"
    (root / "existing").mkdir(parents=True)
    monkeypatch.chdir(root)
    with patch.object(train, "train") as fit:
        for output, data in (
            ("../outside", "review.npz"),
            ("new", "../outside.npz"),
            (".", "review.npz"),
            ("existing", "review.npz"),
        ):
            with pytest.raises(SystemExit) as exc:
                train.main([output, "--data", data])
            assert exc.value.code == 2
        fit.assert_not_called()
        train.main(["new", "--data", "review.npz"])
        fit.assert_called_once_with(root / "review.npz", root / "new")
