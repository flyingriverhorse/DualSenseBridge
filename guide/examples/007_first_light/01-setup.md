# 1. Set up a practice run

[Guide](README.md) · [File reference](files.md) · [Next step →](02-gather-and-label.md)

You need a local copy of this repository, PowerShell and 64-bit Python 3.12. The reviewed screenshots are already in the repository. You can complete the exercises without running the game or connecting a controller.

## Open the repository root

Use the folder that contains `src/`, `training/` and `profiles/`. The following check should print `True`.

```powershell
Test-Path "training/games/007_first_light/hud/train.py"
```

Run each numbered chapter in the same PowerShell window. Commands that temporarily change folders return you to the repository root.

## Choose a Python environment

**If the project already has a working `build/cnn/Scripts/python.exe`, skip the installation block.** Run it only to set up a new environment. The first installation downloads the packages.

```powershell
py -3.12 -m venv build/cnn
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
& $python -m pip install -r training/requirements.txt pytest
```

| Package | Job in this guide |
| --- | --- |
| Pillow | Opens the original JPG, PNG or WebP screenshot. |
| NumPy | Holds pixels as rows and columns of numbers. |
| OpenCV | Finds connected shapes, resizes the selected shape and runs the exported network. |
| ONNX | Describes the layers and weights in a format the app can load. |
| PyTorch | Learns weights from training images. Choose the CPU or CUDA installation in [step 5](05-train-and-export.md). |
| pytest | Runs the repository's checks for data, models and saved results. |

The [shared requirements](../../../training/requirements.txt) cover image processing and model files. If you have an environment created with `uv`, it may have no `pip` command. To inspect that environment, run `uv pip check --python build/cnn/Scripts/python.exe`. To add a package to it, use `uv pip install --python build/cnn/Scripts/python.exe` followed by the package name or requirements option.

## Create an isolated copy of the training code

Run this block even if your Python environment already exists. It creates a new practice directory and copies only the Python modules and settings used in the exercise.

```powershell
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
$cnn = (Resolve-Path "training/games/007_first_light/hud").Path
$lab = Join-Path $PWD ("build/guide-" + [guid]::NewGuid().ToString("N").Substring(0,8))
New-Item -ItemType Directory -Path "$lab/cnn/csv", "$lab/cnn/images", "$lab/src/detection", "$lab/training" | Out-Null
$modules = "__init__.py", "config.json", "data.py", "prepare.py", "train.py", "export.py", "evaluate.py"
foreach ($file in $modules) {
    Copy-Item -LiteralPath "$cnn/$file" -Destination "$lab/cnn"
}
Copy-Item -LiteralPath src/detection/hud_cnn.py -Destination "$lab/src/detection"
Copy-Item -LiteralPath training/onnx_graph.py -Destination "$lab/training"
New-Item -ItemType File -Path "$lab/src/__init__.py", "$lab/src/detection/__init__.py", "$lab/training/__init__.py" | Out-Null
Write-Output $lab
& $python -c "import cv2, numpy, PIL, onnx; print('Image tools ready')"
```

The output shows your new directory and `Image tools ready`. Keep the path in case you close PowerShell. A second run creates another directory.

| Variable | What it points to |
| --- | --- |
| `$python` | The absolute path to the Python interpreter with the shared image tools |
| `$cnn` | The existing [CNN folder](../../../training/games/007_first_light/hud/) in the repository |
| `$lab` | The new practice directory where you will write labels, inputs, weights and reports |

Your folder now has this layout.

```text
build/guide-…/
  cnn/
    __init__.py
    config.json
    data.py
    prepare.py
    train.py
    export.py
    evaluate.py
    csv/
    images/
  src/
    __init__.py
    detection/
      __init__.py
      hud_cnn.py
  training/
    __init__.py
    onnx_graph.py
```

**Why copy these files?** [data.py](../../../training/games/007_first_light/hud/data.py) sets its data directory to the folder containing that file. Inside the practice directory, `python -m cnn.train` therefore reads the inputs you rebuild there. It writes its output there as well. The original screenshots stay in the repository and can be read by both copies.

The long module name `training.games.007_first_light.hud.prepare` refers to the original package from the repository root. The shorter name `cnn.prepare` refers to the copy when your current directory is `$lab`. Use each command from the folder shown in the examples.

## Resume in a new window

If you close PowerShell, reopen it in the repository root. Replace the example folder name with the one printed by the setup block.

```powershell
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
$cnn = (Resolve-Path "training/games/007_first_light/hud").Path
$lab = (Resolve-Path "build/guide-REPLACE-ME").Path
```

If you have already trained a model, repeat the device selection block in [step 5](05-train-and-export.md) to restore `$runner`, `$device` and `$run`. You can then go directly to evaluation.

**Checkpoint.** You should have empty `cnn/csv/` and `cnn/images/` directories under the new practice folder. The original [model](../../../training/games/007_first_light/hud/model.onnx) and the [game profile](../../../profiles/007_first_light/) are untouched.

[Next · Gather and label images →](02-gather-and-label.md)
