# 007 First Light · Archived contact experiment

The [offline replay](#contact-timing) did not support activating a model in the game. Melee feedback still uses the controller button rule. For driving, see the [chase training project](../../chase/README.md).

## Find a recording

Match each `video_id` in [contacts.csv](contacts.csv) to the MP4 in `training/007_first_light/raw/videos/`. Times are in milliseconds from the start of the full recording. For example, `236850` is 3 min 56.850 s into the video.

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

## Rebuild the annotated clips

Run from the repository root in the [training environment](../../../README.md#choose-a-training-device). Each command writes to a new directory. Change the suffix when repeating a run.

```powershell
$python = "build/cnn/Scripts/python.exe"
$raw = "training/007_first_light/experiments/video/raw"
& $python -m training.007_first_light.experiments.video.prepare "$raw/contacts-02"
```

The [preparation script](prepare.py) converts source timestamps to clip-relative offsets. The archived trial stacked three grayscale frames sampled 50 ms apart. The inputs span 100 ms and end at the decision time.

A single uncut recording can include landed punches, opponent blocks, misses and incoming hits. Keep all clips from one recording in the same split. Add a `blocked_ms` column to the source contact table when a clear block is available.

## Contact timing

The [contact annotations](contacts.csv) refer to source video milliseconds, rounded to 50 ms. End times are exclusive. For each clip, subtract its start time from each event time and put landed events in `contacts_ms`. Use the source ID as the session. The pilot used 384 × 216 clips at 20 fps.

| Source | Split | Clips | Landed | Received |
| --- | --- | ---: | ---: | ---: |
| [First fight recording](https://www.youtube.com/watch?v=5QsEmlsb9iU&t=236s) | Train | 9 | 7 | 4 |
| [Second fight recording](https://www.youtube.com/watch?v=VlEdQKxQY5o) | Test | 7 | 6 | 2 |
| [Takedowns](https://www.youtube.com/watch?v=dFFOPQzmjR0) | Test | 3 | 2 | 0 |

The grayscale CNN matched 0 of 10 contacts within 100 ms. A separate trial using frame differences and increasing red intensity matched one incoming blow and none of the eight landed contacts. Neither trial supports enabling live feedback. No opponent blocks were clear enough to label reliably. The next useful recordings show the opponent blocking the player's punch alongside ordinary hits and misses from the same camera.
