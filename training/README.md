# Training HUD models

This folder contains the data and code needed to rebuild game-specific HUD classifiers. The desktop app uses OpenCV to run the exported model. It does not import the training package. The [007 dataset](007_first_light/README.md) provides a complete small example.

## Reproduce the included model

From the repository root, create a separate environment. Python 3.12 is the CI baseline.

```powershell
py -3.12 -m venv build/train
build/train/Scripts/python.exe -m pip install -r training/requirements.txt pytest
build/train/Scripts/python.exe -m training.train 007_first_light --check
build/train/Scripts/python.exe -m pytest -q training
```

On Linux, use `python3.12 -m venv build/train` and `build/train/bin/python`. The commands below assume the training environment is active.

The check uses the same class order and feature extraction as the application. It fits the model, runs the candidate through OpenCV on training and check samples and compares the ONNX bytes with the packaged file. It leaves the packaged model in place.

## Prepare a dataset

1. Add a [game profile](../profiles/README.md). Use the same folder name under `profiles/` and `training/`. In the profile, define at least two distinct `hud.classes` entries. Each entry has a display `name` and a shared `preset` key. Output order follows this list.
2. Collect examples from gameplay that you can use. For the current extractor, use a tightly cropped white icon on a dark background, ideally the icon mask saved by the app. Keep source frames and any personal information out of Git. The folder `training/<game>/raw/` is ignored.
3. Convert an icon into the 24 grayscale cells used by the model. The command refuses to overwrite an existing grid.

```powershell
python -m training.prepare training/example_game/raw/icon.png training/example_game/images/icon_01.pgm
```

4. Review the printed row and supply its label and split in `training/example_game/samples.csv`. The columns are `image,aspect,preset,split`. The image is a filename under `images/`. The aspect is the original icon width divided by its height. Set `preset` to a configured class or use `unknown` for a check image that should be rejected.
5. Give every class at least one `train` row. Reserve independent sessions for `check`, including different resolutions, HUD scales and scenes with unrelated icons. Keep neighboring frames from one sequence together. Duplicate vectors and unexpected labels fail validation. Record the sources, capture conditions and limitations in the game's README.

## Fit and verify

```powershell
python -m training.train example_game
python -m training.train example_game --check
python -m pytest -q training tests/test_hud_model.py
```

The first command replaces `profiles/example_game/model.onnx` only after a successful export and prediction check. Commit the reviewed inputs, manifest, profile, model and notes together. Rebuild the desktop executable to refresh the bundled copy. Files in `training/` stay out of the application package.

## How the classifier works

Each PGM file is a 6-column by 4-row coverage grid. Values from 0 to 9 represent the fraction of foreground pixels in a cell. The input combines these 24 normalized values with 1.5 times the natural logarithm of the original aspect ratio. The last ONNX input value is the squared length of that vector.

[The trainer](train.py) fits kernel ridge regression against one target column per preset, using a radial basis kernel with gamma 0.8 and regularization 0.04. It exports a small graph using Gemm, Exp and MatMul. [The runtime](../src/hud_model.py) rejects scores below 0.55 and results whose two leading scores differ by less than 0.15. Scores are uncalibrated. [The monitor](../src/dynamic.py) requires consecutive matches before changing effects.

This model handles icons. The [vehicle detector](../profiles/_models/README.md) uses separate pretrained weights. Melee feedback follows controller input.
