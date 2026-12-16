"""Exercise model selection, reproducible evaluation and the PyTorch to OpenCV boundary."""

import json

import numpy as np
import pytest

from .data import ROOT, configuration, read_records
from .evaluate import evaluate, summarize


def test_rejections_count_as_errors_for_known_inputs():
    """Report support, precision, recall and false activations with their proper denominators."""
    report = summarize([0, 0, 1, 1, 2], [0, 2, 1, 0, 1], ["a", "b", "unknown"])
    assert report["confusion"] == [[1, 0, 1], [1, 1, 0], [0, 1, 0]]
    assert report["correct"] == 2
    assert report["accuracy"] == 0.4
    assert report["known_rejected"] == 1
    assert report["unknown_activated"] == 1
    assert report["classes"]["a"] == {"support": 2, "precision": 0.5, "recall": 0.5, "f1": 0.5}
    assert report["macro_f1"] == pytest.approx(1 / 3, abs=1e-6)


def test_fitting_rejects_forbidden_splits():
    """Protect the held-out set even when fit is called outside the command line."""
    pytest.importorskip("torch")
    from .train import fit

    rows = read_records(ROOT)
    assert rows[-1].split == "test"
    with pytest.raises(ValueError, match="split"):
        fit([rows[0], rows[-1]], [r for r in rows if r.split == "validation"], epochs=1)
    with pytest.raises(ValueError, match="split"):
        fit([r for r in rows if r.split == "train"], [rows[-1]], epochs=1)


def test_torch_can_train_and_export_to_opencv(tmp_path):
    """Run two short training epochs, then compare validation logits on all reviewed grids."""
    pytest.importorskip("torch")
    from .train import fit, export

    rows = read_records(ROOT)
    validation = [r for r in rows if r.split == "validation"]
    trained, history = fit([r for r in rows if r.split == "train"], validation, epochs=2)
    assert len(history["epochs"]) == 2 and 1 <= history["best_epoch"] <= 2
    destination = tmp_path / "weights.onnx"
    error = export(trained, validation, destination)
    assert np.isfinite(error) and error < 1e-4 and destination.is_file()


def test_delivered_onnx_matches_frozen_report_and_profile():
    """Use only the checked-in model and PGMs, independent of PyTorch and network access."""
    hud, _ = configuration(ROOT)
    profile = ROOT.parents[2] / "profiles" / ROOT.parent.name
    settings = json.loads((profile / "profile.json").read_text(encoding="utf-8"))["hud"]
    assert settings["classifier"] == "cnn"
    assert hud["region"] == settings["region"] and hud["classes"] == settings["classes"]
    assert (ROOT / "model.onnx").read_bytes() == (profile / "model.onnx").read_bytes()
    expected = json.loads((ROOT / "metrics.json").read_text(encoding="utf-8"))
    assert evaluate(ROOT) == expected


def test_cuda_is_opt_in_and_keeps_the_cpu_artifacts_separate(monkeypatch, capsys):
    """A missing CUDA build must not silently overwrite or retrain the CPU reference."""
    torch = pytest.importorskip("torch")
    from .train import destination_for, training_device, main

    assert training_device("cpu") == torch.device("cpu")
    assert destination_for("cpu", False) == ROOT
    assert destination_for("cpu", True) == ROOT.parent / "experiments/no_augmentation"
    assert destination_for("cuda", False) == ROOT.parent / "experiments/cuda"
    assert destination_for("cuda", True) == ROOT.parent / "experiments/cuda_no_augmentation"
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    with pytest.raises(RuntimeError, match="CUDA"):
        training_device("cuda")
    monkeypatch.setattr("sys.argv", ["train", "--device", "cuda"])
    with pytest.raises(SystemExit) as failure:
        main()
    assert failure.value.code == 2
    assert "requirements-cuda.txt" in capsys.readouterr().err


def test_evaluate_candidate_without_modifying_reference(tmp_path, monkeypatch):
    """An explicitly selected export uses the shared manifest and its own weight hash."""
    from hashlib import sha256

    import onnx
    from .evaluate import main

    reference = ROOT / "model.onnx"
    graph = onnx.load(reference)
    graph.doc_string = "Test candidate with distinct metadata"
    candidate = tmp_path / "model.onnx"
    onnx.save(graph, candidate)
    report = evaluate(ROOT, model_path=candidate)
    assert report["model_sha256"] == sha256(candidate.read_bytes()).hexdigest()
    assert report["model_sha256"] != sha256(reference.read_bytes()).hexdigest()
    assert not (tmp_path / "metrics.json").exists()
    monkeypatch.setattr("sys.argv", ["evaluate", "--model", str(candidate), "--write"])
    main()
    assert json.loads((tmp_path / "metrics.json").read_text(encoding="utf-8")) == report


def test_cuda_export_is_portable_to_the_cpu_runtime():
    """Recheck the recorded GPU run through OpenCV without requiring a GPU on CI."""
    run = ROOT.parent / "experiments" / "cuda"
    history = json.loads((run / "history.json").read_text(encoding="utf-8"))
    report = json.loads((run / "metrics.json").read_text(encoding="utf-8"))
    assert history["device"] == "cuda" and history["cuda"] and history["gpu_name"]
    assert history["model_sha256"] == report["model_sha256"]
    assert history["opencv_max_absolute_error"] <= 1e-4
    assert evaluate(ROOT, model_path=run / "model.onnx") == report
