# First-person detection

[All guides](../README.md) · [Radial menu detection](../radial/README.md) · [Complete game profile](../../profiles/README.md#a-portable-game-folder)

**Held item view** lets the app recognize what the character holds, even if the game has no HUD icon. A supported profile supplies the game-specific model or matching images and tells the app where to look. There is no interactive setup for this method.

## During play

Connect the DualSense, turn on **Xbox mode** and enable **Switch triggers automatically for this game in Xbox mode** once. Return to the game and change items normally. You can leave **Button rules** off. No screenshot, drawn rectangle, item label or preset assignment is needed from the player.

For example, the character puts away a scanner and takes out a lantern. If the game profile recognizes both, the effect changes from `investigate` to `charge_hold` after two matching frames. The app can also recognize a distinct melee state such as raised gloves if the profile includes it.

![A demonstration profile with automatic held item and menu detection](../../docs/screenshot-feedback-auto.png)

If **Held item view** is missing from **Automatic feedback**, the profile does not supply that detector. Other sources, including HUD icons, can still work independently.

## How the app recognizes a held item

The app reads a fixed area relative to the foreground game window. This works best in first person. It can also work in third person when the held item remains large enough and in a consistent part of the view.

| Source supplied by the game profile | What the app does |
| --- | --- |
| An RGB model (`equipment.onnx`) | OpenCV resizes the crop, keeps its colors and runs the trained network locally. A confident known class supplies the item's effect. The final class means unknown. |
| Example images (`visuals/*.png`) | OpenCV compares distinctive details such as corners and markings using ORB. The app checks whether these points still line up after a small shift, rotation or change of scale. |
| Both | The app tries the images first. When no example qualifies, it tries the model. A close tie between different example presets gives no decision for that frame. |

```mermaid
flowchart TD
    A["Gameplay crop with the menu closed"] --> B{"Saved views match?"}
    B -->|Clear match| C["Candidate item"]
    B -->|Conflicting examples| D["No clear match"]
    B -->|No qualifying example| E{"RGB model available?"}
    E -->|No| D
    E -->|Yes| F{"Confident known class?"}
    F -->|Yes| C
    F -->|No| D
    C --> G{"Same item twice in a row?"}
    G -->|Yes| H["Use its effect"]
    G -->|No| I["Wait for the next gameplay frame"]
```

Two consecutive matches activate the effect. A short gap of up to one second allows for movement or animation. After that, another active source or the profile fallback takes over. The app keeps the screen crops in memory. Running the model does not train it or store new examples.

When [a radial menu](../radial/README.md) is open, recognition pauses. After it closes, a fresh held item match takes priority over an outdated HUD icon. With wheel detection off, a confirmed HUD icon has priority.

**Limits.** An item can move outside the crop or disappear during an animation. If two states look identical, a single image cannot distinguish them. An empty HUD alone cannot establish that the character switched to melee. The app reads the picture and has no access to the game's internal inventory.

[Example matcher](../../src/detection/equipment.py) · [RGB model](../../src/detection/scene_cnn.py) · [Decision order](../../profiles/README.md#how-sources-work-together)

## Train a first-person model for your game

Follow the RGB branch in the [training diagram](../diagrams/model-training.svg) or open the [editable draw.io file](../diagrams/model-training.drawio).

The rest of this page is for **game profile authors**. You can skip it when playing with a ready-made profile.

### What changes compared with HUD training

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

### 1. Create a separate workspace

Use the [Python 3.12 environment](../hud/01-setup.md#set-up-python-once). Stay in the **repository root** for all commands on this page. The CPU requirements file is shared with the icon trainer. PyTorch is only needed on the training computer.

```powershell
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
& $python -m pip install -r training/games/007_first_light/hud/requirements.txt
$projects = Join-Path $HOME "DualSenseBridge-training"
$project = Join-Path $projects "my_game"
& $python guide/starter/new_project.py $project --first-person
```

For a game with a centered selection wheel, append `--radial-menu` to the project creation command. Both the HUD and first-person starters support this option. It enables the [automatic menu check](../radial/README.md#for-game-profile-authors) when packaging.

Pick a fresh folder name for each project. Save a separate run for each training attempt. For an NVIDIA training environment use the [CUDA setup](../../training/games/007_first_light/hud/README.md#train-on-an-nvidia-gpu), set `$python` to that environment's Python, and use `--device cuda` below.

### 2. Choose the visible area and feedback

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

- `region` gives left, top, width and height as fractions of the game window. Choose this area from the training screenshots. For a 1920 × 1080 screenshot the example starts at (1056, 648) and covers 768 × 324 pixels. Keep the whole item inside as it moves.
- Keep `"radial_menu": true` if you created the project with `--radial-menu`. This option affects the profile, leaving the image labels and CNN output order unchanged.
- `input_size` gives the model width and height. `confidence` is the minimum accepted probability for a known class. Check the effect of this cutoff on validation frames.
- Use at least two distinct preset IDs. List only known states. The trainer adds `unknown` last. The order of `classes` in the exported profile must stay aligned with the trained weights.
- The outer `preset` is the base effect. Set it to `off` for normal trigger travel while the game has no active match.

### 3. Gather, label and split the screenshots

Put full game screenshots in `$project/screenshots/`. Use lowercase names with letters, digits, underscores or dashes and the extension `.png`, `.jpg`, `.jpeg` or `.webp`. Use a unique filename stem. Keep different backgrounds, lighting, camera positions and animation phases for every class. Include empty hands, unrelated items, menus and unclear frames as `unknown`.

Use the same [labeling rules](../hud/02-gather-and-label.md) as the icon guide. The label is the preset ID. Assign whole recording sessions to one split each. Include every label in every split. These nine rows illustrate the file format. Real evaluation needs many varied examples.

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

### 4. Train and verify

```powershell
$run = Join-Path $projects "runs/my_game_01"
& $python -m training.experiments.first_person $project $run --device cpu --epochs 40
Get-Content (Join-Path $run "metrics.json")
```

The trainer applies small brightness changes only to training images. It chooses the epoch with the lowest validation loss. It exports a static ONNX graph and compares the scores and decisions on every validation frame with the app's OpenCV loader. A mismatch stops the export. The final test report uses the exported model.

Inspect `test.mistakes` and `test.false_activations`. Each row of `confusion` names the true label and each column names the prediction. A false activation means an unknown frame selected an effect. Use independent sessions for a new final evaluation if you change the data or settings after seeing the test results.

### 5. Install only the game folder

Check `$run/my_game/`. It should contain `profile.json` and `equipment.onnx`. Keep the CSV files, metrics and screenshots in the training workspace. An existing game folder may already contain a HUD model or wheel settings. In that case copy `equipment.onnx` and merge `detection.equipment` into the existing profile. Include `detection.radial` when the game uses the automatic wheel check. Preserve the existing HUD model and other settings.

For a new game, copy the folder to `profiles/my_game/` next to the executable or to the repository's `profiles/` when running from source. Use a unique game ID and executable mapping. Restart the app. Check that the profile loads **Held item view** automatically. With the game in front, try the [playback checks](../radial/README.md#during-play) if the game has a wheel. Also try unseen items and empty views to check for false activations.

[Training files and outputs](../../training/experiments/first_person/README.md) · [Automatic feedback](../../profiles/README.md) · [Training guide](../README.md)
