# HUD model experiments

The application loads ONNX models from [game folders](../profiles/README.md). Offline experiments live under [experiments](experiments/). Each has separate input data, preprocessing, training instructions and evaluation. The desktop executable contains only runtime assets.

## Baseline

[Experiment 1](experiments/kernel_ridge/README.md) preserves the original 6 × 4 grids, labels, fitting code and ONNX model. Its check command reads the archived profile, so later changes to the game cannot silently change the baseline.

## Setup

From the repository root, create a development environment with Python 3.12. The commands below use PowerShell.

```powershell
py -3.12 -m venv build/train
build/train/Scripts/python.exe -m pip install -r training/requirements.txt pytest
build/train/Scripts/python.exe -m training.experiments.kernel_ridge.train 007_first_light --check
build/train/Scripts/python.exe -m pytest -q training
```

On Linux use `python3.12 -m venv build/train` and `build/train/bin/python`. Experiment instructions assume you have activated this environment.

## Data handling

Keep full screenshots in an ignored `raw/` or `build/` folder. Commit only reviewed measurements, their label manifest, source references and experiment notes. Reserve separate scenes or sources for evaluation. Keep related frames together and never count augmented copies as independent examples.

HUD classifiers only select icon feedback. The [vehicle detector](../profiles/_models/README.md) uses separate pretrained weights. Melee feedback follows controller input.
