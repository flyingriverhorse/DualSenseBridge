# 7. Package and use your game model

[Guide](README.md) · [Previous · Evaluate](06-evaluate.md) · [File reference](files.md)

DualSenseBridge is the program you run. Your CNN is a data file called `model.onnx`. The matching `profile.json` tells the app which game window to watch, where to look and which controller effect each output represents. The desktop app uses OpenCV on the CPU, including for models trained on a GPU. Players need no training environment.

## Make the game folder

Run from the training project after reviewing [the evaluation](06-evaluate.md). Use the same `$model` you evaluated. The starter checks its training history, rebuilds the inputs from the originals and compares a fresh evaluation with `metrics.json`.

```powershell
& $python -m cnn.local package --model $model
if ($LASTEXITCODE) { throw "Check the selected model, history, evaluation and package directory." }
$pack = Join-Path $project "package/profiles/$game"
Get-Content (Join-Path $pack "profile.json")
(Get-FileHash (Join-Path $pack "model.onnx")).Hash -eq (Get-FileHash $model).Hash
```

The final line should print `True`. The starter refuses to overwrite a previously staged game folder. It checks consistency. You decide whether the results are good enough to play with.

| Setting in `profile.json` | What to check |
| --- | --- |
| `_exe` | A list containing the actual foreground game process from `cnn/config.json` |
| `preset` | The starting effect for this game |
| `hud.classifier` | The value `cnn` selects the 40 × 20 model |
| `hud.region` | The same four fractions that produced the training inputs |
| `hud.classes` | The same ordered names and preset IDs as in training. The last, implicit output is `unknown`. |

If you created the project with `--radial-menu`, the game profile will also include `detection.radial.enabled`. This pauses item recognition while the wheel is open.

**Keep the pair together.** Output 0 means the first entry in `hud.classes`. Reordering the list after training can silently swap the effects. Copy the generated folder as a unit.

## Install in a portable test copy

1. Quit DualSenseBridge from the system tray.
2. Extract a CNN-enabled portable build into a **fresh** folder named `test-app` in your project. Make sure `test-app/DualSenseBridge.exe` exists. If you already have a separate test copy elsewhere, point `$app` to that directory instead.
3. From your project, run this block to add one new folder to the copy. It stops if this game ID already exists there.

```powershell
$app = Join-Path $project "test-app"
if (-not (Test-Path -LiteralPath (Join-Path $app "DualSenseBridge.exe") -PathType Leaf)) {
    throw "Choose the directory containing the CNN-enabled DualSenseBridge.exe."
}
$profiles = Join-Path $app "profiles"
$destination = Join-Path $profiles $game
if (Test-Path -LiteralPath $destination) { throw "Choose a fresh test copy or back up this game first." }
New-Item -ItemType Directory -Path $profiles -Force -ErrorAction Stop | Out-Null
Copy-Item -LiteralPath $pack -Destination $destination -Recurse -ErrorAction Stop
(Get-FileHash (Join-Path $destination "model.onnx")).Hash -eq (Get-FileHash $model).Hash
```

Expect `True`. The installed files should look like this, with your own folder ID in place of `my_game`.

```text
test-app/
  DualSenseBridge.exe
  profiles/
    my_game/
      profile.json
      model.onnx
```

The [profile loader](../../src/games/bridge_profiles.py) discovers `profiles/*/profile.json` on startup. A matching external folder takes precedence over an embedded folder. An older entry in `profiles/profiles.json` can still claim the same key. Give each game its own ID and executable mapping. You can add another sibling folder for a second game without rebuilding the executable.

If you run the app from source, the corresponding location is `profiles/<game>/` at the repository root. See [game folders](../../profiles/README.md) for the application layout. Keep the two files out of the personal settings folder.

## Try it in the game

1. Start the test copy, connect a DualSense and activate **Xbox mode**.
2. In **Manage Game Profiles**, choose the executable you configured. If you are unsure of the process name, bring the game to the foreground and check **Last game**.
3. In **Automatic feedback**, select **HUD icons** and enable **Switch triggers automatically for this game in Xbox mode**. A profile containing the CNN settings needs no first capture. For an isolated model test, disable other visual sources and leave **Button rules → Controller input** off.
4. Switch back to the game. Show a clear icon for one trained action, then a different trained action. Hold each long enough for two consecutive detections.
5. Check a menu, an unrelated icon and a hidden HUD. Look for an unexpected change or an effect that stays active. Repeat with a different scene and the HUD scale you normally use.

```mermaid
flowchart TD
    A{"One usable icon?"} -->|Yes| B{"Personal match?"}
    B -->|No| C{"CNN preset score ≥ 0.80?"}
    B -->|Clear match| D["Confirm two matching frames"]
    C -->|Yes| D
    A -->|No| E["No match"]
    B -->|Ambiguous| E
    C -->|No| E
    D --> F["Apply the preset"]
    E --> G["Expire temporary effect after about 1 s"]
```

The [detector](../../src/detection/dynamic.py) checks personal templates first. A different personal capture region disables the built-in HUD path for that executable. **Save item** writes a personal template and leaves CNN weights unchanged. Use **Open folder** to inspect personal settings under `%APPDATA%/DualSenseBridge/profiles/<game.exe>/`. Portable copies on one Windows account can share those settings.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| The game never appears or the switch cannot stay enabled | Confirm the selected executable, the game folder under `profiles/` and both files. Restart the tray process after adding the folder. |
| The app reports that the HUD model is unavailable | Check that the build supports CNN profiles. Compare the installed hash with the evaluated export and verify the class count. |
| The same effect keeps playing | Review personal templates, the custom region, the class order and whether the two actions share a preset. |
| Offline tests pass, but the live app rarely reacts | Check foreground focus, Xbox mode, the visible icon, HUD scale and actual capture region. Live detection needs two matches and can reject a frame before it reaches the model. |
| A new training run changes nothing in the app | Training writes only to the project. Evaluate, package, install the new pair and restart the app. |

To go back, disable the game's automatic switching if you enabled it just for this test, quit the test copy and reopen your usual copy. If you installed a profile in your usual application folder, move the new game folder outside `profiles/` while the app is closed and restore the old pair from your backup.

## Train another version or another game

For a different game, repeat [step 1](01-setup.md) with a new `$game`. Each game needs its own foreground process, region, labels, split plan, model and profile. You can reuse the Python environments.

For a new dataset revision of the **same game**, keep the old project and create a fresh one under a different parent. The final folder name stays the same, so the profile ID stays consistent. The following example copies only the source images, worksheets and settings into a new workspace.

```powershell
$previous = $project
$revision = Join-Path $projects "revision_2/$game"
& $python "$repo/guide/starter/new_project.py" $revision
if ($LASTEXITCODE) { throw "Choose a new revision folder." }
Copy-Item -LiteralPath "$previous/labels.csv", "$previous/splits.csv" -Destination $revision -ErrorAction Stop
Copy-Item -LiteralPath "$previous/cnn/config.json" -Destination "$revision/cnn" -ErrorAction Stop
Get-ChildItem -LiteralPath "$previous/screenshots" -File |
    Copy-Item -Destination "$revision/screenshots" -ErrorAction Stop
$project = $revision
Set-Location -LiteralPath $project
```

Review your changes from [step 2](02-gather-and-label.md) onward. When you resume this revision later, restore `$project` to the revision path. Keep the old trained files for comparison. Back up any existing installed game folder **outside** the app's `profiles/` directory before trying the new pair.

[Explore the file reference →](files.md) · [Back to the guide](README.md)
