# Red Dead Redemption 2 · From the wheel to DualSense

[All guides](../../README.md) · [Build a radial profile](../../radial/README.md) · [Training files](../../../training/games/red_dead_redemption_2/cnn/README.md)

## 1. Try it in the game

Connect a DualSense and enable **Xbox mode**. In **Dynamic triggers** choose **rdr2.exe**. Enable **Switch triggers automatically for this game in Xbox mode**. In **Automatic feedback**, leave **Radial menu** and **Switch triggers from highlighted wheel icons** checked.

Bring the game to the foreground. Open the **Weapons** tab, hold the highlight briefly on one icon and close the wheel. The previous effect stays active while browsing. Check **Last wheel position** for the direction and **Last match** for the last recognized effect. Moving focus away clears the temporary output. A remembered status can still be visible.

## 2. Compare two positions

Open [the offline gallery](../../../training/games/red_dead_redemption_2/cnn/gallery/index.html) locally and choose **All labels → Reviewed menu text**. The labels in this filter were transcribed from the screen. The desktop reader compares graphics and does not read the text.

| [Dual Wield](../../../training/games/red_dead_redemption_2/cnn/gallery/index.html#wheel-l022) | [Carbine Repeater](../../../training/games/red_dead_redemption_2/cnn/gallery/index.html#wheel-l036) |
| --- | --- |
| ![Red highlight on paired arrows at the top](../../../training/games/red_dead_redemption_2/cnn/screenshots/wheel-l022.jpg) | ![Red highlight on the left entry](../../../training/games/red_dead_redemption_2/cnn/screenshots/wheel-l036.jpg) |
| The arrows indicate a mode. The reader reports **top** and assigns no item preset. The base effect resumes on closure. | The menu says **Carbine Repeater**. Its [profile entry](../../../profiles/red_dead_redemption_2/profile.json) shares the `gun_old` effect with several other entries. |

Compare the [single icon in the top slot](../../../training/games/red_dead_redemption_2/cnn/gallery/index.html#wheel-l018) with the paired arrows. The same direction can lead to different results.

## 3. Follow a change through four frames

[![Three RDR2 selections produce two item presets and one mode with no item preset](../../diagrams/rdr2-wheel-example.svg)](../../diagrams/rdr2-wheel-example.svg)

[Edit the RDR2 example in draw.io](../../diagrams/rdr2-wheel-example.drawio) · [See the shared timing rules](../../radial/README.md#how-visibility-pauses-item-recognition)

Open [wheel-i001](../../../training/games/red_dead_redemption_2/cnn/gallery/index.html#wheel-i001). Under **DualSense replay**, click steps 1 through 4.

| Capture | Observation | Active effect in this replay |
| --- | --- | --- |
| 1 | Upper left, first icon match | `off` |
| 2 | Same direction and same preset | `off` |
| 3 | First closed frame | `off` |
| 4 | Second closed frame | `gun_semi` |

Expand **Trigger effect bytes** to inspect the two 11-byte settings. The replay starts each example at `off` and uses two copies of the original screenshot and two copies of a closed scene. In the live app the starting effect depends on your current profile. Cancellation can look identical to confirmation. Changes made outside the wheel can leave the last effect active.

## 4. Trace the profile

The shipped folder contains [profile.json](../../../profiles/red_dead_redemption_2/profile.json), [menu.onnx](../../../profiles/red_dead_redemption_2/menu.onnx) and [wheel_icons.npz](../../../profiles/red_dead_redemption_2/wheel_icons.npz). The following block is the value of `detection.radial`.

```json
{
  "enabled": true,
  "model": "menu.onnx",
  "model_region": [0.1266667, 0.155, 0.7466667, 0.75],
  "input_size": [64, 64],
  "open_threshold": 0.85,
  "marker": "red_arc",
  "icons": true
}
```

1. The [shared detector](../../../src/detection/radial.py) takes a centered square. The smaller `model_region` feeds the RGB visibility model. Its two classes are open and closed.
2. On open frames the [RDR2 reader](../../../src/games/red_dead_redemption_2.py) checks the first tab, finds the red arc and normalizes its sector. The full square keeps the tab heading visible.
3. The [template matcher](../../../src/detection/wheel_marker.py) compares that sector with the archive. RDR2 treats a paired-arrow match as a mode. The [manager](../../../src/detection/manager.py) applies a stable item preset after closure. A marked choice without a reliable preset clears the previous wheel override. Browsing another tab alone preserves the previous effect.

## 5. Reproduce the checks

Use the [training environment](../../../training/README.md#check-the-saved-models) in the repository root. These commands use the saved examples and require no game or controller.

```powershell
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
& $python -m training.games.red_dead_redemption_2.cnn.replay
& $python -m pytest -q tests/test_wheel_marker.py training/games/red_dead_redemption_2/cnn/test_wheels.py
```

Compare [the results](../../../training/games/red_dead_redemption_2/cnn/metrics.json) with [the reviewed rows](../../../training/games/red_dead_redemption_2/cnn/csv/wheel_tabs.csv).

- **Visibility** was correct on 249 full evaluation frames. The 996 simulated partial views produced 12 missed menus and 5 false openings.
- **Direction** matched 22 highlighted entries. The reader ignored 28 other tabs and 491 closed frames.
- **Effects** matched 21 individual choices. One paired-arrow mode produced no item preset. Seven examples supplied calibration templates, including `wheel-i001` and `wheel-l036`. These counts check the recorded cases. Test new capture sizes and UI scales separately.

## 6. Rebuild the visibility model or gallery

For a practice run, install the [CPU training dependencies](../../../training/games/red_dead_redemption_2/cnn/README.md#reproduce-the-archived-run). Choose a fresh output folder.

```powershell
& $python -m training.games.red_dead_redemption_2.cnn.train --device cpu --output build/rdr2-practice
```

The trainer learns visibility from [frames.csv](../../../training/games/red_dead_redemption_2/cnn/csv/frames.csv). It writes `models/menu.onnx`, `models/training.json` and `csv/menu.csv` in the practice folder. The installed model stays unchanged. Icon templates have a [separate build process](../../../training/games/red_dead_redemption_2/cnn/README.md#wheel-icon-references).

To refresh the local gallery from the saved model and current desktop profile, run the following command. This replaces generated predictions, inputs and metrics. Add `--pages build/rdr2-gallery` to write a separate standalone copy in a new directory instead.

```powershell
& $python -m training.games.red_dead_redemption_2.cnn.make_gallery
```

For a new game, begin with [the generic wheel check](../../radial/README.md#for-game-profile-authors). The RDR2 reader assumes a particular tab layout, arc and icon arrangement.
