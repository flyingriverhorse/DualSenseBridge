"""Exercise the path checks used by local dataset and gallery commands."""

import argparse
from pathlib import Path

import pytest

from training.cli_paths import workspace_path


def test_workspace_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "work"
    root.mkdir()
    monkeypatch.chdir(root)
    target = root / "new" / "gallery"
    parser = argparse.ArgumentParser()
    assert workspace_path(parser, "new/gallery") == target.resolve()
    assert workspace_path(parser, str(target)) == target.resolve()
    for outside in (".", "../other", str(tmp_path / "work-copy")):
        with pytest.raises(SystemExit) as exc:
            workspace_path(parser, outside)
        assert exc.value.code == 2


def test_workspace_rejects_external_link(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "work"
    root.mkdir()
    monkeypatch.chdir(root)
    try:
        (root / "link").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable")
    with pytest.raises(SystemExit) as exc:
        workspace_path(argparse.ArgumentParser(), "link/gallery")
    assert exc.value.code == 2
