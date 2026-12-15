# DualSenseBridge model training

The app loads packaged ONNX models from [game folders](../profiles/README.md). Training dependencies, source screenshots and experiments stay outside the desktop executable.

## 007 First Light

**[Türkçe başlangıç rehberi ve diyagram](007_first_light/README.md)** · [Training and export](007_first_light/cnn/README.md) · [Local image gallery](007_first_light/cnn/gallery/index.html) · [Source index](007_first_light/cnn/csv/README.md)

The active [CNN](007_first_light/cnn/) holds the game-specific Python code, 435 reviewed screenshots, the exact 40 × 20 grayscale inputs and the frozen model. The [007 experiments](007_first_light/experiments/README.md) preserve source selection, visual review sheets, two extraction passes and the no-augmentation control. The original [kernel ridge experiment](experiments/kernel_ridge/README.md) retains its own 6 × 4 grids, labels, code, profile and reference export.

## Run locally

From the repository root, create a Python 3.12 environment. The commands below use PowerShell.

```powershell
py -3.12 -m venv build/cnn
$python = "build/cnn/Scripts/python.exe"
& $python -m pip install -r training/requirements.txt pytest
& $python -m pip install -r training/007_first_light/cnn/requirements.txt
& $python -m training.007_first_light.cnn.prepare --audit
& $python -m training.007_first_light.cnn.evaluate
& $python -m training.experiments.kernel_ridge.train 007_first_light --check
& $python -m pytest -q training
```

On Linux use `python3.12 -m venv build/cnn` and `build/cnn/bin/python`. The CPU PyTorch installation is only needed for training and the two PyTorch-specific tests. The main training command is `python -m training.007_first_light.cnn.train` in the activated environment. It updates only the game’s training artifacts. Review the [promotion steps](007_first_light/cnn/README.md) before changing any shipped profile.

## Data handling

Keep new, unreviewed full screenshots in an ignored `raw/` folder. Record origins and hashes before accepting a source. Separate related frames by publisher or recording session. Preserve negative examples, validation and test images. Count augmented views separately from independent images.

The 007 CNN only classifies HUD icons. The [vehicle detector](../profiles/_models/README.md) uses separate pretrained weights. Melee feedback follows controller input.
