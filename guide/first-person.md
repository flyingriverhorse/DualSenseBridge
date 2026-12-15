# Train a first-person model for your game

Use this route if the active item is visible in the game world and the HUD has no useful icon. For example, a scanner and a lantern may both appear in the bottom right corner of the screen.

**Try a few examples in the app first.** Open **Dynamic triggers → Automatic feedback → Teach a view…**. Add detailed views from different backgrounds. Check another screenshot with **Test screenshot…**. The app can match saved examples locally without training. See [first-person setup](../profiles/README.md#first-person-view).

Try the RGB model below when the same item changes appearance between scenes or animations. A model needs visible evidence. When two states look identical, a single frame cannot reliably distinguish them.

## What changes compared with HUD training

| | HUD icon | First-person view |
| --- | --- | --- |
| What to select | The active icon | The part of the view where the item appears |
| Input | Grayscale shape in a 40 × 20 PGM | RGB pixels, 160 × 128 by default |
| Images on disk | Full screenshots and prepared PGM files | Full screenshots only |
| Model in the game folder | `model.onnx` | `equipment.onnx` |
| Profile settings | `hud` | `detection.equipment` |

```mermaid
flowchart LR
    A["Game screenshots"] --> C["Crop the same area as the app"]
    C --> R["Resize and keep RGB colors"]
    L["Labels and sessions"] --> S["Train, validation, test"]
    R --> S
    S -->|Train| T["Fit a PyTorch CNN"]
    S -->|Validation| V["Select the best epoch"]
    T --> V
    V --> E["Export ONNX and compare with OpenCV"]
    S -->|Test| M["Measure mistakes on held-out views"]
    E --> M
    M --> G["Review before installing the game folder"]
```

## 1. Create a separate workspace

Use the [Python 3.12 environment](01-setup.md#set-up-python-once). Stay in the **repository root** for all commands on this page. The CPU requirements file is shared with the icon trainer. PyTorch is only needed on the training computer.

```powershell
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
& $python -m pip install -r training/007_first_light/cnn/requirements.txt
$projects = Join-Path $HOME "DualSenseBridge-training"
$project = Join-Path $projects "my_game"
& $python guide/starter/new_project.py $project --first-person
```

Pick a fresh folder name for each project. Save a separate run for each training attempt. For an NVIDIA training environment use the [CUDA setup](../training/007_first_light/cnn/README.md#train-on-an-nvidia-gpu), set `$python` to that environment's Python, and use `--device cuda` below.

## 2. Choose the visible area and feedback

Edit `$project/cnn/config.json`. Keep `game` equal to the folder name. Set `exe` to the actual game process, including `.exe`. The starter example uses two controller effects from `presets.json`.

```json
{
  "game": "my_game",
  "exe": "my_game.exe",
  "mode": "first_person",
  "preset": "off",
  "region": [0.55, 0.60, 0.40, 0.30],
  "input_size": [160, 128],
  "confidence": 0.85,
  "classes": [
    {"name": "Scanner", "preset": "investigate"},
    {"name": "Lantern", "preset": "charge_hold"}
  ]
}
```

- `region` gives left, top, width and height as fractions of the game window. You can copy `detection.equipment.region` from a personal profile created with **Teach a view…**. For a 1920 × 1080 screenshot the example starts at (1056, 648) and covers 768 × 324 pixels. Keep the whole item inside as it moves.
- `input_size` gives the model width and height. `confidence` is the minimum accepted probability for a known class. Check the effect of this cutoff on validation frames.
- Use at least two distinct preset IDs. List only known states. The trainer adds `unknown` last. The order of `classes` in the exported profile must stay aligned with the trained weights.
- The outer `preset` is the base effect. Set it to `off` for normal trigger travel while the game has no active match.

## 3. Gather, label and split the screenshots

Put full game screenshots in `$project/screenshots/`. Use lowercase names with letters, digits, underscores or dashes and the extension `.png`, `.jpg`, `.jpeg` or `.webp`. Use a unique filename stem. Keep different backgrounds, lighting, camera positions and animation phases for every class. Include empty hands, unrelated items, menus and unclear frames as `unknown`.

Use the same [labeling rules](02-gather-and-label.md) as the icon guide. The label is the preset ID. Assign whole recording sessions to one split each. Include every label in every split. These nine rows illustrate the file format. Real evaluation needs many varied examples.

```csv
file,session,label
scanner_day.png,day,investigate
lantern_day.png,day,charge_hold
empty_day.png,day,unknown
scanner_indoor.png,indoor,investigate
lantern_indoor.png,indoor,charge_hold
menu_indoor.png,indoor,unknown
scanner_night.png,night,investigate
lantern_night.png,night,charge_hold
empty_night.png,night,unknown
```

Save the first table as `labels.csv` and the next as `splits.csv` in the project folder.

```csv
session,split
day,train
indoor,validation
night,test
```

The trainer checks duplicate files and identical resized crops, even when the rest of the screen differs. Keep near-duplicate frames in the same session. Screenshots are cropped in memory using the same rounding, RGB order and scaling as the app. You can skip the PGM preparation commands.

## 4. Train and verify

```powershell
$run = Join-Path $projects "runs/my_game_01"
& $python -m training.first_person $project $run --device cpu --epochs 40
Get-Content (Join-Path $run "metrics.json")
```

The trainer applies small brightness changes only to training images. It chooses the epoch with the lowest validation loss. It exports a static ONNX graph and compares the scores and decisions on every validation frame with the app's OpenCV loader. A mismatch stops the export. The final test report uses the exported model.

Inspect `test.mistakes` and `test.false_activations`. Each row of `confusion` names the true label and each column names the prediction. A false activation means an unknown frame selected an effect. Use independent sessions for a new final evaluation if you change the data or settings after seeing the test results.

## 5. Install only the game folder

Check `$run/my_game/`. It should contain `profile.json` and `equipment.onnx`. Keep the CSV files, metrics and screenshots in the training workspace. An existing game folder may already contain a HUD model or wheel settings. In that case copy `equipment.onnx` and merge only `detection.equipment` into its profile, keeping its other settings.

For a new game, copy the folder to `profiles/my_game/` next to the executable or to the repository's `profiles/` when running from source. Use a unique game ID and executable mapping. Restart the app, select the game, confirm **First-person view** is selected, then enable **Switch triggers automatically for this game in Xbox mode**. Test a new screenshot before playing.

[Training files and outputs](../training/first_person/README.md) · [Automatic feedback](../profiles/README.md) · [Training guide](README.md)
