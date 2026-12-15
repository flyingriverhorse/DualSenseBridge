# RDR2 wheel visibility and marker replay

The [binary CNN](models/menu.onnx) reports `open` or `closed`. A separate [OpenCV reader](../../../src/detection/wheel_marker.py) checks for a bright first tab and a red arc around the rim. It reports a direction. The [desktop profile](../../../profiles/red_dead_redemption_2/README.md) keeps the last stable direction when the wheel closes. Neither step confirms what the character equipped.

## Check the saved model

Use the [training environment](../../README.md#check-the-saved-models) and run these commands from the repository root. They use local files and require no game or controller.

```powershell
build/cnn/Scripts/python.exe -m training.experiments.red_dead_redemption_2.replay
build/cnn/Scripts/python.exe -m pytest -q training/experiments/red_dead_redemption_2
```

[replay.py](replay.py) checks the model checksum and sends each test image through the [desktop menu detector](../../../src/detection/radial.py). The replay scores each frame independently. It also removes some screen edges in four ways to simulate incomplete window captures.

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
| Items, Horse or Fishing tab active | No direction | 28 of 28 |
| Menu closed | No direction | 491 of 491 |

For example, the [left marker](images/rmenu04-001.jpg) and [top marker](images/wheel-l018.jpg) have different directions. The [Horse tab](images/wheel-a056.jpg) also has a red arc, but the first tab is dim. The reader ignores it.

The [desktop tests](../../../tests/test_wheel_marker.py) check all eight directions with drawn markers. They also cover darkened screenshots, interrupted captures, competing highlights and changes just before closing. A hidden tab heading, a changed interface scale or a very quick selection can still prevent a reading. A replay of still images cannot verify a live game session.

## Files and data

- [images/](images/) contains 541 screenshots. The closed examples include ordinary gameplay and other menus that could resemble a wheel.
- [csv/frames.csv](csv/frames.csv) records the split, visibility, source page, original URL and checksums for each image. `trim` counts pixels removed from both the top and bottom before resizing. The saved JPEGs keep the original proportions and are at most 768 pixels wide.
- [csv/wheel_tabs.csv](csv/wheel_tabs.csv) records the manually reviewed headings of the 50 visible menus. The `selected_direction` column is blank on other tabs. The CNN trainer reads only the visibility label.
- [data.py](data.py) loads the manifest and checks for missing or changed files, similar images and test publishers shared with training or validation.
- [models/menu.onnx](models/menu.onnx) is the retained model. [models/training.json](models/training.json) records the crop, input size, threshold, device, model checksum and validation results. [csv/menu.csv](csv/menu.csv) lists the training and validation losses for each epoch.
- [test_wheels.py](test_wheels.py) checks the dataset, the training split, a short CPU training run and the recorded desktop results.

## Reproduce the archived run

[train.py](train.py) follows the saved configuration. It crops the menu region, resizes it to 64 × 64 RGB pixels and uses fixed edge filters before the learned layers. During training it varies brightness, position, sharpness and framing. It uses PyTorch and AdamW for 60 epochs with seed 704. The lowest validation loss in the archived run occurred at epoch 53.

Choose a new output directory. The script refuses to overwrite an existing one.

```powershell
build/cnn/Scripts/python.exe -m training.experiments.red_dead_redemption_2.train --device cpu --output build/rdr2-menu-check
```

For the original device, use the [CUDA environment](../../README.md#choose-a-training-device), its Python executable and `--device cuda`. Training verifies the exported ONNX outputs in OpenCV on the validation images. Different devices or library versions can change the weights.

See the [radial menu guide](../../../guide/radial-menu.md) for how the app handles an open or closing wheel.
