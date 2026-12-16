# 007 First Light · Archived contact experiment

The [offline replay](../video-replay.md#contact-timing) did not support activating a model in the game. Melee feedback still uses the controller button rule. For driving, see the [chase training project](../../chase/README.md).

## Find a recording

Match each `video_id` in [contacts.csv](contacts.csv) to the MP4 in `training/games/007_first_light/raw/videos/`. Times are in milliseconds from the start of the full recording. For example, `236850` is 3 min 56.850 s into the video.

| Source filename | Use |
| --- | --- |
| [5QsEmlsb9iU.mp4](https://www.youtube.com/watch?v=5QsEmlsb9iU) | Contact training and driving background |
| [VlEdQKxQY5o.mp4](https://www.youtube.com/watch?v=VlEdQKxQY5o) | Contact test and driving background |
| [dFFOPQzmjR0.mp4](https://www.youtube.com/watch?v=dFFOPQzmjR0) | Takedown test |

Git excludes the source videos, clips and local runs. The following paths are relative to this folder.

| Local path | Contents |
| --- | --- |
| `raw/contacts/` | 19 short clips and `labels.csv` with clip-relative contact times |
| `raw/runs/grayscale20/` | Original contact model, class order and replay report |
| `raw/runs/motion20/` and `raw/runs/motion60/` | Exploratory motion and color trials with separate preprocessing |

## Rebuild inputs and train

Run from the repository root in the [training environment](../../../../README.md#choose-a-training-device). Each command writes to a new directory. Change the suffix when repeating a run.

```powershell
$python = "build/cnn/Scripts/python.exe"
$raw = "training/games/007_first_light/experiments/video/raw"
& $python -m training.games.007_first_light.experiments.video.prepare "$raw/contacts-02"
& $python -m training.experiments.impacts.train "$raw/contacts-02/labels.csv" "$raw/runs/contacts-02"
```

The [preparation script](prepare.py) converts source timestamps to clip-relative offsets. The [contact trainer](../../../../experiments/impacts/README.md) stacks three grayscale frames sampled 50 ms apart. The inputs span 100 ms and end at the decision time.

A single uncut recording can include landed punches, opponent blocks, misses and incoming hits. Keep all clips from one recording in the same split. Add a `blocked_ms` column to the source contact table when a clear block is available. The shared trainer needs every tested contact type to appear in training.
