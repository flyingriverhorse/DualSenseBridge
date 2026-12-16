# Red Dead Redemption 2

This folder contains the training data, model and offline checks for the [RDR2 profile](../../../profiles/red_dead_redemption_2/README.md). The desktop app uses its own [copy of the ONNX model](../../../profiles/red_dead_redemption_2/menu.onnx). Moving or running the training project does not change player settings.

| What you want to do | Where to start |
| --- | --- |
| Follow an example from menu text to controller output | [RDR2 walkthrough](../../../guide/examples/red_dead_redemption_2/README.md) |
| Step through a wheel selection and see both trigger effects | [Offline gallery](gallery/index.html) · [Preview](gallery/preview.png) |
| Reproduce training or run the checks | [Check the model](#check-the-saved-model) and [reproduce training](#reproduce-the-archived-run) |
| Browse the 541 original game frames | [Screenshots](screenshots/) |
| Check sources, checksums and data splits | [Frame manifest](csv/frames.csv) |
| Compare the 50 open wheels with reviewed directions | [Wheel labels](csv/wheel_tabs.csv) |
| Inspect the training run | [Settings and validation](models/training.json) · [Loss per epoch](csv/menu.csv) |
| Locate the exported weights | [Training copy](models/menu.onnx) · [Desktop copy](../../../profiles/red_dead_redemption_2/menu.onnx) |

## What the model does

The [binary CNN](models/menu.onnx) decides whether the wheel is open. When it is, the app checks the active tab and the position of the red arc using the [OpenCV reader](../../../src/games/red_dead_redemption_2.py). A separate [icon matcher](../../../src/detection/wheel_marker.py) compares the selected graphic with known trigger groups. It cannot confirm which item the character equipped.

```mermaid
flowchart TD
    A["One game capture"] --> B["Crop the CNN input"]
    B --> C{"Wheel visible?"}
    C -->|Yes| D["Check the tab, outer arc and highlighted icon"]
    D --> E{"Two matches for direction and preset?"}
    E -->|Yes| F["Keep a pending effect"]
    E -->|No| G["Wait for a stable highlight"]
    C -->|No| H{"Two closed frames and a pending effect?"}
    H -->|Yes| I["Apply the preset and display the position"]
    H -->|No| J["No new preset"]
```

## Quick check

From the repository root, use the [training environment](../../README.md#check-the-saved-models) and run the saved model without starting the game.

```powershell
build/cnn/Scripts/python.exe -m training.games.red_dead_redemption_2.replay
```

The [marker results](#marker-results) describe the checks on the reviewed screenshots. For another game, start with the [radial menu guide](../../../guide/radial/README.md). Check its menu layout, active tab and highlight before reusing a reader. The shared [geometry stress test](../../experiments/radial_menu/README.md) uses synthetic wheels.

## Replay a selection

Open [gallery/index.html](gallery/index.html) in a browser. The [first example](screenshots/wheel-i001.jpg) shows an upper-left pistol icon. Click the four **DualSense replay** steps. The first three keep both triggers off. The fourth applies `gun_semi` with L2 feedback at strength 2/8 and R2 at 6/8. Expand **Trigger effect bytes** to inspect both 11-byte settings.

[![Wheel replay with both trigger settings](gallery/preview.png)](gallery/index.html)

The replay repeats one open screenshot twice, followed by two copies of a [closed frame](screenshots/ppr003-005.jpg). The desktop detector starts from a neutral profile each time. The [Windows UI test](../../../tests/test_feedback_ui.py) also checks the USB and Bluetooth reports written to a simulated device for this example. The example supplied an icon template. It demonstrates the decision sequence and does not measure live accuracy.

The gallery includes 541 full screenshots and 996 simulated partial views. The gold box and [RGB inputs](images/) show the visibility crop. Only full frames have desktop readings. Filter by reviewed preset to compare icons, or choose **Errors only** for visibility mistakes. [Predictions](csv/predictions.csv) and [summary counts](metrics.json) are available offline.

Run `build/cnn/Scripts/python.exe -m training.games.red_dead_redemption_2.make_gallery` to refresh the inputs and results. Add `--pages build/rdr2-gallery` to generate a standalone copy in a new directory without changing the local gallery.

## Check the saved model

Use the [training environment](../../README.md#check-the-saved-models) and run these commands from the repository root. They use local files and require no game or controller.

```powershell
build/cnn/Scripts/python.exe -m training.games.red_dead_redemption_2.replay
build/cnn/Scripts/python.exe -m pytest -q training/games/red_dead_redemption_2 tests/test_wheel_marker.py
```

[replay.py](replay.py) checks the model checksum and sends each test image through the [desktop menu detector](../../../src/detection/radial.py). The replay scores each frame independently. It also removes some screen edges in four ways to simulate incomplete window captures.

The CNN receives an RGB crop from each JPEG. The crop is resized in memory and scaled to the range 0–1. This project needs no separate PGM files. The marker reader checks the full centered square so that it can see the tab heading above the wheel.

| Split | Open | Closed | Purpose |
| --- | ---: | ---: | --- |
| Train | 15 | 211 | Learn the menu outline |
| Validation | 4 | 62 | Choose the saved epoch |
| Test | 3 | 69 | Original replay |
| Confirmation | 2 | 52 | Second set of source pages |
| Additional | 26 | 97 | Last set of source pages |

The saved model classified all 31 open and 218 closed full test frames correctly. With the four simulated crops per frame, it missed 12 of 124 open views and flagged 5 of 872 closed views. The crops reuse the same 249 frames. Earlier results influenced the later experiments, so these checks cannot predict live accuracy.

## Marker results

The second part of the replay runs the shipped profile on all 541 original screenshots. This is a regression check. The same images helped calibrate the marker reader.

| Screen state | Expected result | Observed |
| --- | --- | ---: |
| Weapons tab active | Reviewed direction | 22 of 22 |
| Individual icon highlighted | Reviewed trigger group | 21 of 21 |
| Dual Wield arrows highlighted | Top direction without an item preset | 1 of 1 |
| Items, Horse or Fishing tab active | No direction | 28 of 28 |
| Menu closed | No direction | 491 of 491 |

Compare the [paired arrows](gallery/index.html#wheel-l022) with the [single icon in the same position](gallery/index.html#wheel-l018). The [left entry](gallery/index.html#wheel-l036) reads **Carbine Repeater** and maps to the shared effect `gun_old`. The [Horse tab](screenshots/wheel-a056.jpg) also has a red arc, but the first tab is dim. The reader ignores it.

The [desktop tests](../../../tests/test_wheel_marker.py) check all eight directions with drawn markers. They also cover darkened screenshots, interrupted captures, competing highlights and changes just before closing. A hidden tab heading, a changed interface scale or a very quick selection can still prevent a reading. A replay of still images cannot verify a live game session.

## Wheel icon references

The [builder](../../../scripts/rdr2_wheel_icons.py) reads 61 transparent 256 × 128 PNGs from the `multiwheel_weapons` section of the [RDR2 texture index](https://github.com/femga/rdr3_discoveries/tree/master/useful_info_from_rpfs/textures/inventory_items). It groups the artwork into nine trigger presets and a separate mode symbol, accounting for rotation, mirroring and size. Seven small examples from the 22 reviewed frames help with overlapping prompts and low resolution. The replay is a regression check on those same scenes. It does not validate every texture independently.

The desktop reads [wheel_icons.npz](../../../profiles/red_dead_redemption_2/wheel_icons.npz) offline. Each key records sector, left, top, sample number and preset. The reader normalizes the highlighted area to 64 × 64, then uses normalized correlation. The best group needs a score of at least 0.70 and a lead of at least 0.035 over another group. These scores are separate from the CNN's visibility threshold.

To rebuild the archive, place the transparent wheel PNGs listed in `GROUPS` under `build/rdr-textures`, keeping the `weapon_` prefix and original names. From the repository root run `build/cnn/Scripts/python.exe -m scripts.rdr2_wheel_icons build/rdr-textures`. This replaces the profile's icon archive and leaves the menu ONNX unchanged.

## Files and data

- [screenshots/](screenshots/) contains 541 screenshots. The closed examples include ordinary gameplay and other menus that could resemble a wheel.
- [csv/frames.csv](csv/frames.csv) records the split, visibility, source page, original URL and checksums for each image. `trim` counts pixels removed from both the top and bottom before resizing. The saved JPEGs keep the original proportions and are at most 768 pixels wide.
- [csv/wheel_tabs.csv](csv/wheel_tabs.csv) records the manually reviewed headings of the 50 visible menus. The `selected_direction` and `preset` columns are blank on other tabs. A mode can have a direction and no preset. Optional `menu_text` transcriptions distinguish example labels from controller effects. The CNN trainer reads only the visibility label.
- [data.py](data.py) loads the manifest and checks for missing or changed files, similar images and test publishers shared with training or validation.
- [models/menu.onnx](models/menu.onnx) is the retained model. [models/training.json](models/training.json) records the crop, input size, threshold, device, model checksum and validation results. [csv/menu.csv](csv/menu.csv) lists the training and validation losses for each epoch.
- [test_wheels.py](test_wheels.py) checks the dataset, the training split, a short CPU training run and the recorded desktop results.

## Reproduce the archived run

[train.py](train.py) follows the saved configuration. It crops the menu region, resizes it to 64 × 64 RGB pixels and uses fixed edge filters before the learned layers. During training it varies brightness, position, sharpness and framing. It uses PyTorch and AdamW for 60 epochs with seed 704. The lowest validation loss in the archived run occurred at epoch 53.

Choose a new output directory. The script refuses to overwrite an existing one.

```powershell
build/cnn/Scripts/python.exe -m training.games.red_dead_redemption_2.train --device cpu --output build/rdr2-menu-check
```

To repeat the original GPU run, use the [CUDA environment](../../README.md#choose-a-training-device).

```powershell
build/cnn-cuda/Scripts/python.exe -m training.games.red_dead_redemption_2.train --device cuda --output build/rdr2-menu-cuda
```

Both commands write `models/menu.onnx`, `models/training.json` and `csv/menu.csv` inside the chosen output folder. Training verifies the exported ONNX outputs in OpenCV on the validation images. Different devices or library versions can change the weights. The app reads [profiles/red_dead_redemption_2/menu.onnx](../../../profiles/red_dead_redemption_2/menu.onnx). A new run never overwrites that file.

See the [radial menu guide](../../../guide/radial/README.md) for how the app handles an open or closing wheel.
