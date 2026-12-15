# 007 First Light in 0.4.0

The application selects feedback from the game window and mapped controller input.

| Input | Decision |
| --- | --- |
| HUD | Extract the bright icon in the lower right. Check personal templates, then run `model.onnx`. Require two consecutive matches. |
| Chase camera and L2 or R2 | Use the separate [NanoDet model](../_models/README.md). Driving takes priority while the car remains visible. |
| Square / Xbox X | Use press duration for melee feedback. Other actions on this button can trigger it too. |

## HUD model

The [training set](../../training/experiments/kernel_ridge/007_first_light/README.md) contains six labeled measurements. Each example provides a 6 × 4 grid of icon coverage and an aspect ratio. Three examples map to `gun_semi`, two to `gun_auto` and one to `gun_heavy`. These are effect groups. Individual item names in the UI are manual suggestions.

The training script fits a regularized radial basis kernel classifier. The output scores measure similarity and are uncalibrated. Low scores and close ties leave the item unknown. OpenCV runs inference locally using the packaged model. If the model fails to load, manual templates still work.

The small dataset limits generalization, particularly for the group with a single example. Use independent play sessions, HUD scales and scenes with no active item to evaluate changes. Include menus and subtitles to check for false matches.

See the [training guide](../../training/README.md) to prepare data, train, and verify an export.
