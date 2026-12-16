"""Check a new game's export with generated frames and no controller."""

from pathlib import Path

import cv2
import numpy as np
import pytest


def test_normalization_matches_desktop_for_each_frame() -> None:
    torch = pytest.importorskip("torch")
    pytest.importorskip("onnx")
    from .train import normalize

    frames = np.full((2, 1, 96, 96), 90, dtype=np.float32)
    frames[1, 0, 20:60, 35:65] = 220
    expected = [np.clip((frame - frame.mean()) / (frame.std() + 10), -3, 3) for frame in frames]
    np.testing.assert_allclose(normalize(torch.from_numpy(frames)).numpy(), expected, atol=1e-6)


def test_center_square_and_two_class_export(tmp_path: Path) -> None:
    torch = pytest.importorskip("torch")
    pytest.importorskip("onnx")
    from .train import samples, train

    source = tmp_path / "example"
    for name in ("chase", "background"):
        (source / name).mkdir(parents=True)
    frame = np.full((96, 192, 3), 255, dtype=np.uint8)
    frame[:, 48:144] = 0
    assert cv2.imwrite(str(source / "background/road.png"), frame)
    with pytest.raises(ValueError, match="chase"):
        samples(source)
    frame[50:85, 66:126] = 240
    assert cv2.imwrite(str(source / "chase/car.png"), frame)
    images, labels = samples(source)
    assert labels.tolist() == [0, 1]
    assert not images[0].any() and images[1, 70, 48] == 240
    output = tmp_path / "run"
    with torch.random.fork_rng(devices=[]):
        assert train(source, output, 1).is_file()
    with pytest.raises(FileExistsError):
        train(source, output, 1)
