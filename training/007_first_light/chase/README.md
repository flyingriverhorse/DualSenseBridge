# 007 First Light · Chase camera training

[Driving walkthrough](../../../guide/examples/007_first_light/chase.md) · [Interactive gallery](../gallery/index.html#chase) · [Recorded results](results.md#driving)

The [selected classifier](chase.onnx) is the training copy of the [profile model](../../../profiles/007_first_light/chase.onnx). The [007 profile](../../../profiles/007_first_light/profile.json) controls when a score starts or sustains driving feedback. The [HUD project](../hud/README.md) trains a separate classifier.

Use [prepare.py](prepare.py) for sampling, [train.py](train.py) for fitting and ONNX export, and [replay.py](replay.py) for the gallery sequence. See the [driving guide](../../../guide/driving/README.md) to use the trainer with another game.

## Find the data

The [driving table](driving.csv) gives source times in seconds. Match each `video_id` to a local MP4 in `training/007_first_light/raw/videos/`. The two on-foot recordings also supply the [archived contact experiment](../experiments/video/README.md). Git excludes every `raw/` folder. A fresh checkout contains the table, preparation code and selected weights. Supply local copies of the training recordings to rebuild the images.

| Source filename | Use |
| --- | --- |
| [90crz8Gm6X4.mp4](https://www.youtube.com/watch?v=90crz8Gm6X4) | Training chase and background intervals every 300 ms |
| [5QsEmlsb9iU.mp4](https://www.youtube.com/watch?v=5QsEmlsb9iU) | On-foot backgrounds every 3 s |
| [VlEdQKxQY5o.mp4](https://www.youtube.com/watch?v=VlEdQKxQY5o) | On-foot backgrounds every 5 s |
| [GvEnxAAJ3OI.mp4](https://www.youtube.com/watch?v=GvEnxAAJ3OI) | Validation and model selection only |

| Local path inside this folder | Recorded run |
| --- | --- |
| `raw/driving/chase/` | 3,210 positive images |
| `raw/driving/background/` | 5,183 negative images including 431 [HUD screenshots](../hud/screenshots/) |
| `raw/runs/driving/` | Three trial models and the validation summary. The selected export was `trial3.onnx`. |

## Rebuild the training views

Run from the repository root in the [training environment](../../README.md#choose-a-training-device). Use a new directory for each run.

```powershell
$python = "build/cnn/Scripts/python.exe"
$run = "training/007_first_light/chase/raw/" + [guid]::NewGuid().ToString("N")
& $python -m training.007_first_light.chase.prepare "$run/views"
& $python -m training.007_first_light.chase.train "$run/views" "$run/model"
```

The [preparation script](prepare.py) uses the training rows, including both endpoints on the sampling grid. It saves centered 128 × 128 video crops and adds the reviewed background screenshots. Four vehicle examples are excluded from those backgrounds. The [chase trainer](train.py) learns from one 96 × 96 grayscale square at a time. Use `--device cuda` with a CUDA environment to train on GPU.

Compare the candidate at `$run/model/chase.onnx` with the selected model on the reserved recording. Measure drops during driving and false starts on foot before changing the profile. The original run used CUDA and a different image ordering, so a new export can have different weights.
