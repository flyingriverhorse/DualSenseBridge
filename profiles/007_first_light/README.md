# 007 First Light in 0.4.0

Connect a DualSense and open the app and game. The bundled [profile](profile.json) enables Xbox mode and local recognition by default. To review or disable it, open **Manage Game Profiles → 007firstlight.exe**.

| Source | Default | What happens |
| --- | --- | --- |
| HUD icons | On | Check the lower-right icon, try personal matches and then run `model.onnx`. Two consecutive matches change feedback. |
| Driving detection | On | Check the chase camera using [chase.onnx](chase.onnx). Two qualifying views select `racing`. No pedal input is needed by default. |
| Button rules | Off | The optional Square / Xbox X rule uses press duration for melee feedback. Other actions using that button can also trigger it. |

**During a tutorial**, an empty HUD can be normal. The icon model has no visual evidence of the selected item until the icon appears. Unmatched frames relax the triggers. The two bundled models do not classify melee animations.

Use **Areas** if the icon can appear in another location. Use **Restore game defaults** to return to the settings above if you previously changed the sources. Personal crops remain available. Your master switch and learned items live in the [per-game settings folder](../README.md#local-settings-and-compatibility).

## Driving model

Use the [chase walkthrough](../../guide/examples/007_first_light/chase.md) to compare a frame's score with the feedback state. The [training files](../../training/games/007_first_light/chase/README.md) include the chosen model and the intervals used to evaluate it.

The 007 classifier checks the largest centered square of the game window. Two consecutive scores of at least 0.995 start driving feedback. A score of 0.65 or higher keeps it active through camera movement. After roughly a second without a qualifying view, the app returns to normal feedback. If the classifier is missing or fails, the app shows a warning and uses [NanoDet](../_models/README.md).

The [gameplay replay](../../training/games/007_first_light/experiments/video-replay.md) found occasional false starts on foot. To restrict when checks begin, enable **Start checking only when L2 or R2 is pressed**.

## HUD model

The [007 pipeline](../../training/games/007_first_light/README.md) fits a compact convolutional neural network in PyTorch. The desktop app uses OpenCV to run the [ONNX export](model.onnx) locally. The model input is a single 40 × 20 grayscale mask. The output order follows the three classes in [profile.json](profile.json) plus an unknown class. A known preset needs a softmax score of at least 0.80 and two consecutive matches. Unrecognized frames let the previous preset expire after one second.

The 24 item names are manual suggestions. The CNN only predicts three effect groups or no match. Manual templates still work if loading the model fails. Changing the capture area to a custom region preserves personal template matching.

The [evaluation](../../training/games/007_first_light/hud/metrics.json) recorded 84 correct decisions on 88 held-out candidate masks. Two backgrounds activated effects. The heavy group had a single test example. These results do not measure capture success, driving detection or live play. See [training](../../training/README.md) for reproduction and the archived 6 × 4 comparison.
