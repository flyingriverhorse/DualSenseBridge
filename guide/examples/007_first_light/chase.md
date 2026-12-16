# 007 First Light · Chase camera and driving feedback

[Guide](../../README.md) · [HUD walkthrough](README.md) · [Chase training files](../../../training/games/007_first_light/chase/README.md)

Open the [local chase gallery](../../../training/games/007_first_light/hud/gallery/index.html#chase). Use the arrow keys to step through six observations. The gallery combines stills from different scenes using simulated times. The scores come from the shipped model and the feedback decisions come from the desktop app's [driving code](../../../src/detection/driving.py).

## What the camera sees

The yellow outline shows the largest centered square of the game window. In a 1024 × 576 frame it starts 224 pixels from the left and covers 576 × 576 pixels. The app resizes that square to 96 × 96 pixels, converts it to grayscale and normalizes contrast. The gallery shows the grayscale input before normalization.

The [007 profile](../../../profiles/007_first_light/profile.json) uses `chase.onnx` to score how much **one frame** resembles a chase camera. A car can be visible even when the score is low. The model has no separate output for speed, altitude or contact with the road. The [HUD model](README.md) reads a different crop and uses its own weights.

## Why the same picture gives different feedback

**This frame** shows the score. **Trigger feedback** shows what happens after the app considers earlier scores. Compare steps 1 and 4 with the **Same frame** button.

| Step | Time | Chase score | Trigger feedback |
| --- | ---: | ---: | --- |
| [1 · Warehouse](../../../training/games/007_first_light/hud/gallery/index.html#chase) | 0.0 s | 98.22% | Off. Starting requires two consecutive scores of at least 99.5% within 1.2 s. |
| 2 | 0.4 s | 99.99% | First strong view. The app waits for confirmation. |
| 3 | 0.8 s | 100.00% | Second strong view. The `racing` preset starts. |
| [4 · Same warehouse](../../../training/games/007_first_light/hud/gallery/index.html#chase-4) | 1.4 s | 98.22% | Active. This clears the 65% hold threshold and refreshes the timer. |
| [5 · Airborne car](../../../training/games/007_first_light/hud/gallery/index.html#chase-5) | 2.0 s | 6.94% | The model misses the car. Only 0.6 s have elapsed since step 4, leaving 0.5 s of grace. |
| 6 | 2.6 s | 0.00% | The next check is 1.2 s after the last match. The 1.1 s grace period has expired. |

## Check an interruption in play

1. In **Manage Game Profiles**, check the [007 driving settings](../../../profiles/007_first_light/README.md#driving-model). The default allows checks without a pedal press. A model warning indicates the app has switched to the fallback detector.
2. Record a few seconds before and after the interruption. Keep the whole game window visible so the center crop can be reproduced. Include normal driving and the transition back to walking.
3. Check whether the car stays inside the crop, whether driving had already started and how long the scores stay low. A single screenshot can show a missed view. Diagnosing a dropout also requires the preceding views and their timing.

## Train and evaluate a candidate

Follow the [007 preparation commands](../../../training/games/007_first_light/chase/README.md#rebuild-the-training-views) to extract labeled views from the recordings and train a separate candidate. Keep entire recordings apart when fitting and evaluating. Include turns, camera changes, jumps and landings alongside on-foot scenes and parked cars.

The [recorded comparison](../../../training/games/007_first_light/experiments/video-replay.md#driving) found feedback active for **96.69%** of nine selected driving sections, with **12 drops**. This measures time with feedback active. Grace periods count toward that time even when individual predictions miss. Check false starts on foot as well. Use another play session for a final check before changing the profile or its thresholds.
