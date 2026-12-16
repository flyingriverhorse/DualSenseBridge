# 007 First Light gameplay replay

The [007 profile](../../../../profiles/007_first_light/profile.json) uses the selected driving classifier by default. NanoDet serves as a fallback. Contact feedback from video remains an offline experiment. See the [chase training files](../chase/README.md) and [contact experiment](video/README.md) for local recordings, inputs and preparation commands. Git excludes the raw files.

## Driving

The [chase compilation](https://www.youtube.com/watch?v=90crz8Gm6X4) supplied the training intervals in [driving.csv](../chase/driving.csv). The available copy was 720p60. Every 300 ms, the trial took the center square, saved a 128 × 128 JPEG at quality 94 and prepared a 96 × 96 grayscale input. Training included both interval endpoints. The 8,393 views comprised 3,210 chase views, 3,823 other views from the compilation, 396 and 533 views from the first two contact recordings below, and 431 HUD project screenshots. The screenshot set excluded `qd10-068`, `qd10-069`, `qd01-006` and `rk10-020`.

The [selected model](../chase/chase.onnx) used the [driving trainer](../../../experiments/driving/README.md) architecture with seed 704, 36 epochs, AdamW, batches of 64, and CUDA. The original run read cached images in video order. The shared trainer sorts files by name. The bundled profile uses these fields under `detection.driving`.

```json
{
  "model": "chase.onnx",
  "enter_threshold": 0.995,
  "keep_threshold": 0.65
}
```

The [second recording](https://www.youtube.com/watch?v=GvEnxAAJ3OI) served for model selection and validation. It was never used to fit weights. Replay sampled the original 480p30 frames every nine frames, fed each detector the same center square and checked the driving state on a 300 ms grid with no pedal requirement. The desktop can retry sooner. Validation intervals use the nearest grid index at each boundary and exclude the end index. State carries across boundaries. A drop is a switch from active to inactive within an interval.

| Manually selected intervals | Sample count | NanoDet active | 007 CNN active | NanoDet drops | 007 CNN drops |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nine driving sections | 2,718 | 34.58% | 96.69% | 33 | 12 |
| Nine background sections | 2,404 | 1.16% | 0% | 4 | 0 |

These are time fractions for approximate intervals. They do not measure frame accuracy. The final chase at 1778–1833 seconds still had four drops. Across the three full contact recordings, six false starts kept the driving state active for about 12 seconds in menus or on foot. Two recordings contributed background samples to training. A new play session is needed to evaluate generalization and hardware timing.

## Contact timing

The [contact annotations](video/contacts.csv) refer to source video milliseconds, rounded to 50 ms. End times are exclusive. To use the [shared contact trainer](../../../experiments/impacts/README.md), cut the clips, subtract each start time from its event times, and put landed events in `contacts_ms`. Use the source ID as the session. The pilot used 384 × 216 clips at 20 fps.

| Source | Split | Clips | Landed | Received |
| --- | --- | ---: | ---: | ---: |
| [First fight recording](https://www.youtube.com/watch?v=5QsEmlsb9iU&t=236s) | Train | 9 | 7 | 4 |
| [Second fight recording](https://www.youtube.com/watch?v=VlEdQKxQY5o) | Test | 7 | 6 | 2 |
| [Takedowns](https://www.youtube.com/watch?v=dFFOPQzmjR0) | Test | 3 | 2 | 0 |

The grayscale CNN matched 0 of 10 contacts within 100 ms. A separate trial using frame differences and increasing red intensity matched one incoming blow and none of the eight landed contacts. Neither trial supports enabling live feedback. No opponent blocks were clear enough to label reliably. The next useful recordings show the opponent blocking the player's punch alongside ordinary hits and misses from the same camera.
