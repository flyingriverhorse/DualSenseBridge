# Train a chase camera classifier

Start with the [built-in driving detector](../../profiles/README.md#driving-detection). It works without training. When it frequently loses a vehicle that stays visible in the center of the screen, try a model trained on that game's camera.

## Prepare one game

Use the [training environment](../../training/README.md#choose-a-training-device). Reserve an entire recording for evaluation. Put only training screenshots in the following folders, using JPG or PNG files. The trainer takes the largest centered square of each image, just like the desktop capture.

| Folder | Examples |
| --- | --- |
| `build/my-game/views/chase/` | Driving straight, turning, drifting, coasting and recovering after a collision |
| `build/my-game/views/background/` | Walking, menus, cutscenes, parked cars, traffic and standing beside a vehicle |

The [007 chase trainer](../../training/007_first_light/chase/train.py) accepts a folder of labeled images from any game. It reads only the two input folders you supply. Keep your recordings, labels and model in your own game project.

Include different routes, weather, vehicles and camera angles. Remove ambiguous frames. Keep the two groups reasonably balanced. Use a fresh output directory for each run.

```powershell
build/cnn/Scripts/python.exe -m training.007_first_light.chase.train build/my-game/views build/my-game/run-01
```

By default the trainer uses CPU and 36 epochs. A CUDA environment can use `--device cuda`. The trainer exports `chase.onnx` and checks two examples against the desktop OpenCV reader. This checks export compatibility. Measure detection quality separately.

## Try it in a game folder

Copy the candidate beside your own `profile.json`. Merge the following object into `detection`. Each game resolves the filename in its own folder.

```json
{
  "driving": {
    "enabled": true,
    "preset": "racing",
    "model": "chase.onnx",
    "enter_threshold": 0.90,
    "keep_threshold": 0.60
  }
}
```

The [reader](../../src/detection/driving.py) resizes the square to 96 × 96 pixels, converts it to grayscale, subtracts its mean, divides by its standard deviation plus 10, and clips to the range −3 to 3. The ONNX input is a single float32 image of shape `1 × 1 × 96 × 96`. The two output logits are background then chase.

Replay the reserved recording before publishing a profile. Check how often the effect drops during driving and how often it starts on foot. Increase the entry threshold if the model starts too easily. A lower hold threshold can help during turns, but may delay the return to normal feedback. Keep another recording for a final check after tuning. See [the 007 trial](../../training/007_first_light/chase/results.md) for a worked comparison.
