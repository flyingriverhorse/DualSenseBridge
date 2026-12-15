# 1. Create a project for one game

[Guide](README.md) · [File reference](files.md) · [Next · Gather screenshots](02-gather-and-label.md)

Start from a local checkout of DualSenseBridge. This chapter uses Windows PowerShell. Choose one game to work on. Each project has its own screenshots, HUD settings, weights and reports.

## What you need to decide

| Setting | How to choose it | Example only |
| --- | --- | --- |
| Folder ID | A unique name starting with a lowercase letter or digit. Use only lowercase letters, digits and underscores. | `my_game` |
| Game process | The executable that owns the actual game window. You can check **Manage Game Profiles → Last game** while the game is running. | `my_game.exe` |
| Actions | States you can distinguish by the active icon's shape | Inspect, Charge |
| Feedback | One distinct preset ID per action from [profiles/profiles.json](../../profiles/profiles.json) | `investigate`, `charge_hold` |
| Base preset | The normal profile setting for the game | `light_all` |

Pick a unique folder ID and executable mapping. An existing catalog key or a remembered game choice can take priority when the app loads profiles.

## Set up Python once

Open PowerShell in the repository root, the folder containing `guide/`, `src/` and `profiles/`. Use 64-bit Python 3.12. If you already have the shared training environment, skip the installation block.

```powershell
py -3.12 -m venv build/cnn
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
& $python -m pip install -r training/requirements.txt
```

Pillow opens the screenshots. NumPy holds pixel arrays. OpenCV finds shapes and runs the final model. ONNX stores the network and its weights. Add PyTorch for [training](05-train-and-export.md) when you are ready.

## Create the workspace

Change `my_game` to your folder ID. Run the following from the repository root. The command creates a new project under your Windows home directory. You can change `$projects` to another location you control.

```powershell
$repo = (Get-Location).Path
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
$game = "my_game"
$projects = Join-Path $HOME "DualSenseBridge-training"
$project = Join-Path $projects $game
& $python guide/starter/new_project.py $project
if ($LASTEXITCODE) { throw "Check the folder name and choose a new project path." }
Set-Location -LiteralPath $project
Get-Content presets.json
```

If the game uses a centered selection wheel, append `--radial-menu` to the `new_project.py` command above. Keep `"radial_menu": true` in the generated configuration. The [automatic wheel check](../radial/README.md#for-game-profile-authors) needs no additional labels.

The starter refuses to replace an existing directory. If you are returning to a project, use [Resume later](#resume-later). Keep this PowerShell window open for the other chapters. From this point, run the exercise commands in **your project folder**.

```text
my_game/
  screenshots/          Full original game frames
  labels.csv            One human decision per image
  splits.csv            One assignment per recording session
  presets.json          Available preset IDs copied from the app
  cnn/                  Your configuration and training code
    config.json
    requirements.txt
    requirements-cuda.txt
    data.py
    local.py
    prepare.py
    train.py
    export.py
    onnx_graph.py
    evaluate.py
  src/detection/hud_cnn.py        Copy of the app's image processor and classifier
```

The starter copies the trainer's Python modules and supplies a local data reader. No reference game images, labels, learned weights or executable mappings are copied. The [file reference](files.md) explains the complete folder after training.

## Configure your game

Open `cnn/config.json` with a text editor. Your project will have settings similar to these.

```json
{
  "game": "my_game",
  "exe": "my_game.exe",
  "preset": "light_all",
  "region": [0.55, 0.60, 0.40, 0.30],
  "classes": [
    {"name": "Inspect", "preset": "investigate"},
    {"name": "Charge", "preset": "charge_hold"}
  ]
}
```

- **game** must match your folder name. Leave this value as generated.
- **exe** is the foreground process filename, including `.exe`. Omit the full path and launcher. Use a valid Windows filename without a leading dot.
- **preset** is the base effect. Use a valid ID in `presets.json`.
- **region** is a starting example. Measure the rectangle for your own screenshots in [step 3](03-prepare-images.md).
- **classes** defines the order of the model's outputs. Each display name describes an action in your game. Each preset must be an existing, unique ID. Use at least two. The label in the worksheet is the preset ID.

Leave `unknown` out of `classes`. It is added automatically. With two presets the model has three outputs. With four presets it has five. The starter consumes one icon and chooses one effect at a time. If two actions should feel identical, you can label them with the same preset and keep a single entry for that preset.

## Resume later

Open PowerShell at the repository root again. Restore the paths you used earlier and change to your project. This block does not create or reset files.

```powershell
$repo = (Get-Location).Path
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
$game = "my_game"
$projects = Join-Path $HOME "DualSenseBridge-training"
$project = Join-Path $projects $game
Set-Location -LiteralPath $project
```

If you resume after training, repeat the device selection in [step 5](05-train-and-export.md) to restore the path to the model you want to evaluate.

[Next · Gather and label images →](02-gather-and-label.md)
