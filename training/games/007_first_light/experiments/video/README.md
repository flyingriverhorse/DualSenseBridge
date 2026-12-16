# 007 gameplay video files

The [driving results and contact replay](../video-replay.md) explain what was tested. The [007 profile](../../../../../profiles/007_first_light/README.md#driving-model) bundles a copy of [chase.onnx](chase.onnx) and falls back to NanoDet if needed. The experimental contact models only generate simulated pulses during offline replay.

## Find a recording

Match the `video_id` in [driving.csv](driving.csv) or [contacts.csv](contacts.csv) to the filename under `raw/videos/`. Driving times are in seconds. Contact times are in milliseconds from the start of the full recording. For example, `236850` is 3 min 56.850 s into the video.

| Local file in `raw/videos/` | Use |
| --- | --- |
| [90crz8Gm6X4.mp4](https://www.youtube.com/watch?v=90crz8Gm6X4) | Chase and background training views |
| [GvEnxAAJ3OI.mp4](https://www.youtube.com/watch?v=GvEnxAAJ3OI) | Driving validation only |
| [5QsEmlsb9iU.mp4](https://www.youtube.com/watch?v=5QsEmlsb9iU) | Contact training and driving background |
| [VlEdQKxQY5o.mp4](https://www.youtube.com/watch?v=VlEdQKxQY5o) | Contact test and driving background |
| [dFFOPQzmjR0.mp4](https://www.youtube.com/watch?v=dFFOPQzmjR0) | Takedown test |

Git excludes `raw/`. A fresh clone contains the annotations, preparation code and selected driving model. To rebuild the inputs, supply local copies of the recordings with these filenames. Keep new, unedited footage in `raw/recordings/` until it is annotated.

| Local path | Contents |
| --- | --- |
| `raw/driving/chase/` | 3,210 positive images |
| `raw/driving/background/` | 5,183 negative images, including 431 screenshots |
| `raw/contacts/` | 19 short clips and `labels.csv` with clip-relative contact times |
| `raw/runs/driving/` | Three trial models and the validation summary. The 007 profile uses `trial3.onnx` under the name `chase.onnx`. |
| `raw/runs/grayscale20/` | Original contact model, class order and replay report |
| `raw/runs/motion20/` and `raw/runs/motion60/` | Exploratory motion and color trials with separate preprocessing |

## Rebuild inputs and train

Run from the repository root in the [training environment](../../../../README.md#choose-a-training-device). Each command writes to a new directory. Change the suffix when repeating a run.

```powershell
$python = "build/cnn/Scripts/python.exe"
$raw = "training/games/007_first_light/experiments/video/raw"
& $python -m training.games.007_first_light.experiments.video.prepare driving "$raw/driving-02"
& $python -m training.games.007_first_light.experiments.video.prepare contacts "$raw/contacts-02"
& $python -m training.experiments.driving.train "$raw/driving-02" "$raw/runs/driving-02"
& $python -m training.experiments.impacts.train "$raw/contacts-02/labels.csv" "$raw/runs/contacts-02"
```

The [preparation script](prepare.py) uses the 007 annotations and sampling schedule. The [driving trainer](../../../../experiments/driving/README.md) classifies one grayscale square at a time. The desktop confirms multiple observations before starting the effect. The [contact trainer](../../../../experiments/impacts/README.md) stacks three grayscale frames sampled 50 ms apart. The inputs span 100 ms and end at the decision time.

A single uncut recording can include landed punches, opponent blocks, misses and incoming hits. Keep all clips from one recording in the same split. Add a `blocked_ms` column to the source contact table when a clear block is available. The shared trainer needs every tested contact type to appear in training.
