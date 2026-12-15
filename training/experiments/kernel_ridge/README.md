# Experiment 1 · Kernel ridge regression on 6 × 4 grids

This directory preserves the first 007 HUD experiment independently of the model used by the desktop app. The input data, label order, preparation code, trainer and reference ONNX export live together. Rebuilding this experiment cannot replace a game profile.

## What was measured

The first 007 profile stored six numeric descriptions of bright icons, originally derived from gameplay references. We transcribed those values into readable PGM grids and stored each original width-to-height ratio in [samples.csv](007_first_light/samples.csv). The numeric grids and labels were not generated at random. The original measurements did not record source filenames. The [dataset notes](007_first_light/README.md) describe their limitations.

| Split | Semi | Automatic | Heavy | Unknown | Purpose |
| --- | ---: | ---: | ---: | ---: | --- |
| train | 3 | 2 | 1 | 0 | Fit the coefficients |
| check | 2 | 2 | 0 | 1 | Exercise known behavior and abstention |

## Turning an icon into numbers

The app extracts one bright component in the game's HUD. [prepare.py](prepare.py) accepts a tightly cropped icon on a dark background. Each RGB channel must reach 190 to count as foreground. OpenCV reduces this binary mask to six columns and four rows with area interpolation. Each cell stores coverage rounded to a digit between 0 and 9.

For example, [auto_01.pgm](007_first_light/images/auto_01.pgm) contains the following rows.

```text
3 3 4 4 3 2
3 3 4 8 4 5
0 0 1 4 2 2
0 0 2 2 1 0
```

The feature vector has 24 normalized cells and 1.5 times the natural logarithm of the original aspect ratio. For this sample, the ratio is 3.11. The ONNX graph also receives the squared vector length, computed from those 25 values.

## Fitting and predicting

[train.py](train.py) uses NumPy to solve a regularized linear system with a radial basis kernel. Each row of the target matrix marks the expected preset with a 1. The six labeled vectors produce a 6 × 6 similarity matrix. The kernel is `exp(-0.8 × squared_distance)`. Solving `(K + 0.04 I) × alpha = targets` yields six coefficients for each of three groups. There is no random initialization, gradient descent or training epoch.

The exported ONNX graph uses Gemm, Exp and MatMul. [OpenCV inference](../../../src/detection/hud_model.py) compares a new icon with all six training examples. The largest score, clipped to 0–1, must reach 0.55 and lead the second by 0.15. Scores are uncalibrated. The checks are regression examples and cannot establish accuracy on unseen sessions.

## Reproduce from the repository root

Use the [shared training environment](../../README.md).

```powershell
python -m training.experiments.kernel_ridge.train 007_first_light --check
python -m pytest -q training/experiments/kernel_ridge tests/test_hud_model.py
```

The check fits a fresh model, compares its serialized bytes with the [archived ONNX](007_first_light/model.onnx), then runs all 11 records through OpenCV. Without `--check`, the trainer validates and replaces only the archived candidate. The original [profile snapshot](007_first_light/profile.json) fixes the label order.

To create another dataset, copy the folder structure under this experiment, change the class list and use your own tightly cropped masks. Example conversion command from the repository root.

```powershell
python -m training.experiments.kernel_ridge.prepare icon.png training/experiments/kernel_ridge/example/images/icon_01.pgm
```

Record the reported aspect ratio and a reviewed label in `samples.csv` using the columns `image,aspect,preset,split`. Every class needs at least one training sample. Use `unknown` only for rejection checks. Keep separate sessions for checks.
