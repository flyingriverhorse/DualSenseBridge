# RDR2 wheel replay

**Question.** Is a selection wheel visible? A positive answer pauses item changes until the wheel closes. It has no information about the selected slot. Recognition of a held map happens separately.

[Frame gallery](../../gameplay/gallery/index.html#red_dead_redemption_2/menu/rmenu04-001.jpg) · [Screenshots and sources](../csv/wheels.csv) · [Reviewed active tabs](../csv/wheel_tabs.csv) · [Results](evaluation/summary.json)

## Data and results

The first two runs used four open wheel images for training. The expanded run adds eleven more, including three examples of the Weapons **tab**. The first run saw none with that heading in training. Each open wheel has a [manually reviewed heading](../csv/wheel_tabs.csv). The heading is used to break down the results after inference. It is never a class for the model.

| Check on 123 new test frames | Original | Revised | Expanded |
| --- | ---: | ---: | ---: |
| Wheel open, all tabs | 17/26 | 19/26 | 26/26 |
| Of those, Weapons tab active | 10/16 | 12/16 | 16/16 |
| Wheel closed | 96/97 | 96/97 | 97/97 |
| Total correct | 113/123 | 115/123 | 123/123 |

Each number in the second row measures **whether the menu was seen**. The 16 images are already included in the 26 above them. Even a perfect count cannot tell us what the player equipped. Some screenshots come from the same article or game chapter. Three of the training examples and 12 of the test examples were collected specifically to improve coverage of this heading.

The expanded model also found all five open wheels in the two previous sets and avoided the previous false pause on [the satchel](../images/rvid08-000.jpg). Two catalogues still fooled the unchanged held-map model. The replay exercised 310 timed observations over 31 open wheels. All steps matched, using controlled sequences of saved images. There was no live video, screen capture or hardware.

## What happens if the screen is cut off?

We repeat each menu check with four different sets of missing screen edges. These copies are stress tests. They do not increase the count of independent screenshots. On the 123 new frames this produces 104 open and 388 closed views.

| Partial captures | Revised | Expanded |
| --- | ---: | ---: |
| Correct opens | 36/104 | 93/104 |
| False opens | 0/388 | 3/388 |

The complete game window remains the most reliable input. The [per-view table](evaluation/csv/crops.csv) includes every error. The score for the full screenshot can differ from a gallery screenshot with a cropped or shifted window.

## Reproduce

From the repository root, use the [training environment](../../../README.md#check-the-saved-models).

```powershell
# Check the models, per-frame decisions, partial views and timing trace
build/cnn/Scripts/python.exe -m training.experiments.radial_menu.wheels --check

# Train a new copy. For CPU, use the CPU environment and --device cpu
build/cnn-cuda/Scripts/python.exe -m training.experiments.radial_menu.train_wheels --device cuda --output build/wheel-study
build/cnn/Scripts/python.exe -m training.experiments.radial_menu.wheels --study build/wheel-study
```

1. [train_wheels.py](../../radial_menu/train_wheels.py) combines the original and additional development rows. Training uses 226 images and validation uses 66. The [shared trainer](../../gameplay/train.py) uses seed 704, 60 epochs and a fixed 0.85 threshold. The 72 first-test images, 54 confirmation images and 123 new test images stay out of fitting and selection.
2. Six candidates compare color, edges and both, with or without extra cropping. For the latter, half the augmented batch on average uses different horizontal and vertical scales and a wider range of horizontal offsets. Validation combines the earlier cost with the error on four partial views, weighting false opens twice. The [comparison table](models/csv/selection.csv) selected the edge network with extra cropping at epoch 53.
3. [training.json](models/training.json) records the verified weights, label order, settings and validation results. [menu.csv](models/csv/menu.csv) stores the selected loss history. The [wheel network](models/menu.onnx) expects 64 × 64 RGB and applies its own edge filters. The [map network](models/equipment.onnx) is byte-identical to the previous model.
4. [wheels.py](../../radial_menu/wheels.py) loads the [offline profile](models/profile.json), uses the desktop manager and writes [full-frame results](evaluation/csv/predictions.csv), [partial views](evaluation/csv/crops.csv) and [timing sequences](evaluation/csv/sequences.csv). The profile uses `offline.exe`. None of these files are installed in the app.
