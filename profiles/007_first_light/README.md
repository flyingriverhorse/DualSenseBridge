# 007 First Light in 0.4.0

The application selects feedback from the game window and mapped controller input.

Choose `007firstlight.exe` in **Dynamic triggers → Automatic feedback**. The profile offers all three sources by default. Turn on **Switch triggers automatically for this game in Xbox mode** to start. For training without a HUD, leave **Controller input** on and turn off **HUD icons** and **Driving detection**. This configuration uses no automatic screen capture. You can enable driving independently later.

The [profile](profile.json) stores button, driving and icon switches in `detection`. The separate `hud` object describes the icon model. See [game folders](../README.md) to configure your own actions or fixed item slots.

| Input | Decision |
| --- | --- |
| HUD | Extract the bright icon in the lower right. Check personal templates, then run `model.onnx`. Require two consecutive matches. |
| Chase camera and L2 or R2 | Use the separate [NanoDet model](../_models/README.md). Driving takes priority while the car remains visible. |
| Square / Xbox X | Use press duration for melee feedback. Other actions on this button can trigger it too. |

## HUD model

The [007 pipeline](../../training/007_first_light/README.md) fits a compact convolutional neural network in PyTorch. The desktop app uses OpenCV to run the [ONNX export](model.onnx) locally. The model input is a single 40 × 20 grayscale mask. The output order follows the three classes in [profile.json](profile.json) plus an unknown class. A known preset needs a softmax score of at least 0.80 and two consecutive matches. Unrecognized frames let the previous preset expire after one second.

The 24 item names are manual suggestions. The CNN only predicts three effect groups or no match. Manual templates still work if loading the model fails. Changing the capture area to a custom region preserves personal template matching.

The [evaluation](../../training/007_first_light/cnn/metrics.json) recorded 84 correct decisions on 88 held-out candidate masks. Two backgrounds activated effects. The heavy group had a single test example. These results do not measure capture success, driving detection or live play. See [training](../../training/README.md) for reproduction and the archived 6 × 4 comparison.
