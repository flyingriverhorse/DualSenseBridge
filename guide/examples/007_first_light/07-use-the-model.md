# 7. Use the model in DualSenseBridge

[Guide](README.md) · [Previous · Test the model](06-evaluate.md) · [File reference](files.md)

The training output is `model.onnx`. DualSenseBridge is the Windows program that opens it. The app reads a matching `profile.json` to decide which game, HUD region and controller presets the model belongs to. You do not need to install Python or PyTorch just to play.

## Find the right copy

| Location from the repository root | Purpose |
| --- | --- |
| `$lab/cnn/model.onnx` | Your practice CPU export |
| `$lab/experiments/cuda/model.onnx` | Your practice GPU export, if you ran CUDA |
| [training/007_first_light/cnn/model.onnx](../../../training/007_first_light/cnn/model.onnx) | The selected CPU-trained reference used for the recorded measurements and local gallery |
| [training/007_first_light/experiments/cuda/model.onnx](../../../training/007_first_light/experiments/cuda/model.onnx) | The recorded GPU experiment, kept separate for comparison |
| [profiles/007_first_light/](../../../profiles/007_first_light/) | The model and profile used by the source application and included by the build script |
| `dist/0.4.0-vision/DualSenseBridge.exe` | The local Windows build with the 007 CNN and per-game visual feedback |
| `dist/DualSenseBridge-0.4.0-vision-portable-x64.zip` | The matching portable bundle. Extract the complete folder before launching. |

The `dist/` directory contains local build outputs and is ignored by Git. A fresh checkout will not include those files. In the verified 0.4.0 CNN bundle, the embedded model and the external profile model match the selected CPU reference. A plain `dist/DualSenseBridge.exe` can be from a different build. Check the versioned folder first if both exist.

## Use the built-in profile

1. Start the CNN-enabled app and connect a DualSense. Turn on **Xbox mode**.
2. Open **Dynamic triggers**. Select `007firstlight.exe` for **007 First Light**.
3. Under **Automatic feedback**, select **HUD icons** and enable **Switch triggers automatically for this game in Xbox mode**. To isolate the CNN and personal icons, leave only HUD icons enabled. Button rules have their own tab.
4. Bring the game window to the front. Wait for the active icon in the lower right, then change to an item that belongs to a different preset group.

No setup capture is needed. The classifier returns one of three preset IDs or no match. Several items can share a preset. The list of 24 item names helps with personal corrections.

## Check the contract between the files

The [training configuration](../../../training/007_first_light/cnn/config.json) and the [game profile](../../../profiles/007_first_light/profile.json) must agree on the region and ordered classes. The model stores numbered outputs. The profile supplies their meaning.

```powershell
$profile = Get-Content profiles/007_first_light/profile.json -Raw | ConvertFrom-Json
$profile.hud.classifier
$profile.hud.region -join ", "
$profile.hud.classes | Format-Table name, preset
```

Look for `cnn`, the region `0.70, 0.76, 0.28, 0.23` and the following order. The JSON profile lists only the first three outputs. The classifier reserves the last one for rejection.

| Index | ID | Action |
| ---: | --- | --- |
| 0 | `gun_semi` | Pistol feedback |
| 1 | `gun_auto` | Automatic feedback |
| 2 | `gun_heavy` | Heavy feedback |
| 3 | `unknown` | Return no preset |

After [training](05-train-and-export.md), you can compare your export with both reference locations. In these commands, `$run` points to the device you chose.

```powershell
Get-FileHash "$run/model.onnx", "$cnn/model.onnx", "profiles/007_first_light/model.onnx" |
    Format-List Path, Hash
```

The selected reference and source profile should match exactly. A GPU-trained model may have a different hash and still give the same decisions. Compare your candidate with its own `metrics.json` and `history.json`.

## How the app gets from a frame to an effect

This is the path for the built-in HUD region. A custom region uses personal matching only.

```mermaid
flowchart TD
    A{"One usable shape?"} -->|Yes| B{"Personal match?"}
    B -->|No| C["Run CNN on 40 × 20 grid"]
    C --> D{"Preset score ≥ 0.80?"}
    B -->|Clear match| E["Confirm two matching frames"]
    D -->|Yes| E
    A -->|No| F["No match"]
    B -->|Ambiguous| F
    D -->|No| F
    E --> G["Apply preset"]
    F --> H["Previous effect expires after about 1 s"]
```

The [profile loader](../../../src/games/bridge_profiles.py) prefers a matching external profile folder beside the executable. Otherwise the packaged app can use its embedded default. [Pack and Detector](../../../src/detection/dynamic.py) resolve `model.onnx` beside the game profile, check personal templates and pass the selected shape to [CnnModel](../../../src/detection/hud_cnn.py). OpenCV runs the saved model on the CPU, even if training used CUDA.

A personal capture region overrides the built-in region. **Save item** writes a personal template. It leaves the network weights alone. Use **Open folder** in the app to inspect personal settings under `%APPDATA%/DualSenseBridge/profiles/007firstlight.exe/`. The game's ONNX file belongs with the application profile.

## Optional exercise · Try a candidate in a portable copy

Use this only after [step 6](06-evaluate.md), with the desired `$run` and its `$report` still in the same shell. The commands create a fresh test folder inside your practice directory. They leave the source profile, packaged build and installed files alone.

Set `$exe` to the path of a compatible portable executable on your computer. The example uses the versioned 0.4.0 build. Quit any running copy from the tray before starting the test copy. Both copies use the same Windows account settings, so existing personal templates can still affect live tests.

```powershell
$exe = "dist/0.4.0-vision/DualSenseBridge.exe"
$testApp = Join-Path $lab "portable"
$target = Join-Path $testApp "profiles/007_first_light"
if (-not (Test-Path -LiteralPath $exe)) { throw "Choose a CNN-enabled portable executable." }
if (Test-Path -LiteralPath $testApp) { throw "Choose a fresh test folder." }
if ((Get-FileHash "$run/model.onnx").Hash -ne $report.model_sha256) { throw "Model and report differ." }
New-Item -ItemType Directory -Path $target -Force | Out-Null
Copy-Item -LiteralPath $exe -Destination "$testApp/DualSenseBridge.exe"
Copy-Item -LiteralPath profiles/007_first_light/profile.json -Destination $target
Copy-Item -LiteralPath "$run/model.onnx" -Destination $target
(Get-FileHash "$target/model.onnx").Hash -eq $report.model_sha256
```

The last line should print `True`. The resulting directory looks like this.

```text
portable/
  DualSenseBridge.exe
  profiles/
    007_first_light/
      profile.json
      model.onnx
```

Launch the copied executable in `$lab/portable/` and follow the built-in profile steps above. The external model takes priority in this copy. To return to the original build, quit the test copy and open your usual executable. No model files need to be restored in the original folder.

## When a result looks wrong

| Symptom | Check first |
| --- | --- |
| Training succeeded but the app still behaves the same | Training writes to the training directory. Verify the app's chosen profile path, check the hash and restart the tray process. |
| A specific item always uses the same effect | Look for a personal template, a custom region or two items assigned to the same preset. |
| The gallery shows a match but the app does nothing | The gallery shows one stored image. Live detection needs the right foreground process, a visible icon, Xbox mode and two matching decisions. |
| An experiment predicts different names for identical pixels | Compare the three preset IDs in order, the input shape and the region. |
| A copied model fails to load | Keep the name `model.onnx` beside `profile.json`. Verify its checksum and run the [OpenCV evaluation](06-evaluate.md). |

To change the default in a future release, follow [the maintainer instructions](../../../training/007_first_light/cnn/README.md#update-the-version-shipped-from-source). They explain how to refresh the reports, copy a reviewed model into the source profile, run tests and build a new executable.

[Explore the file reference →](files.md) · [Back to the guide](README.md)
