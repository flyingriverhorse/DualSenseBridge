# Red Dead Redemption 2 screenshots

[Browse the frames](images/), see the [source and label table](csv/frames.csv) or follow the [shared experiment guide](../gameplay/README.md).

| Split | Frames | Map in hand | Open wheel |
| --- | ---: | ---: | ---: |
| Train | 171 | 16 | 4 |
| Validation | 51 | 7 | 2 |
| Test | 72 | 12 | 3 |

The first-person class means the character is [holding a paper map](images/pprt-004.jpg). The [world map](images/pprt-003.jpg), [catalogue](images/iig-r-013.jpg) and [ordinary gameplay](images/iig-r-027.jpg) are negative examples. This is a visual state classifier. It does not tell whether the camera is in first person in every scene.

The [fishing overlay](images/iig-r-031.jpg) and [item wheel](images/pprf-005.jpg) both mean that the player is choosing. The selected wedge has no item label. A new item has to be visible after the wheel closes.

PowerPyx supplies the training articles. Validation uses Interface In Game, GosuNoob, Vandal and RDR2.org. The test uses separate pages from GamesRadar+, Shacknews, How To Video Game, GameNavi, Angela Clemons and an in-game YouTube preview. The two preview frames have 45-pixel letterbox bars removed from the top and bottom. Only three independent test images show an open wheel.

## First offline run

[Model settings](models/training.json) · [Replay profile](models/profile.json) · [Confusion matrices](evaluation/summary.json) · [Per-frame predictions](evaluation/csv/predictions.csv) · [Timing trace](evaluation/csv/sequences.csv)

| Test | What happened on the 72 reserved screenshots |
| --- | --- |
| First-person map | All 12 maps found. The [open catalogue](images/howto4-003.jpg) also activated the map class. |
| Wheel | The CNN found two of the three open wheels and had no false opens. Both centered geometry and the reference missed all three. |
| Combined desktop decision | 71 correct. The catalogue still caused a false activation. |
| Timing | 25 of 30 steps matched. All five differences came from the sequence using the [small video preview](images/ytr05-002.jpg). |

The small preview is a real case where item checks resumed too soon. Menu accuracy alone would hide this problem because most frames have no wheel. Confirm more layouts on new recordings before considering a release.

## Shifted overlay experiment

The [revised profile](layout_jitter/models/profile.json) keeps the hybrid map model and uses the new RGB wheel model. See the [training comparison](layout_jitter/models/csv/selection.csv) and [training record](layout_jitter/models/training.json).

- The [first test repeated](layout_jitter/evaluation/summary.json) found all three open wheels and passed 30 of 30 timing steps. That test had already been used to diagnose the original failure.
- The [54 new images](csv/confirmation.csv) include two open wheels and one held map. Both the [first run](confirmation/summary.json) and the [second run](layout_jitter/confirmation/summary.json) found these. A [satchel screen](images/rvid08-000.jpg) caused a false pause and a [catalogue](images/rmenu01-001.jpg) was mistaken for a held map.
- Inspect the [individual predictions](layout_jitter/confirmation/csv/predictions.csv) and [two timing sequences](layout_jitter/confirmation/csv/sequences.csv). The latter matched 20 of 20 expected steps.
