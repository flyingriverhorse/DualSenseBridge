# Red Dead Redemption 2 screenshots

[Browse the frames](images/), see the [source and label table](csv/frames.csv) or follow the [shared experiment guide](../gameplay/README.md).

## What the two answers mean

Look at the [open wheel in the gallery](../gameplay/gallery/index.html#red_dead_redemption_2/menu/rmenu04-001.jpg). The wheel model says **Open**. The map model says **No map**. In the CSV this is recorded as `open` and `unknown`. Both are correct. Choosing a menu entry does not prove which object the character actually picked up.

## Original set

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

## More wheel examples

The [expanded wheel experiment](wheel_study/README.md) compares three runs on the same screens and measures misses on partial windows.

The [third table](csv/wheels.csv) adds 193 gameplay views from 89 new pages across 31 source hosts. These bring the RDR2 set to 541 images with 50 open wheels. The first two runs use only the original tables, so their results remain reproducible.

| Additional images | Open wheel | Other screens | Total |
| --- | ---: | ---: | ---: |
| Training | 11 | 44 | 55 |
| Validation | 2 | 13 | 15 |
| Test | 26 | 97 | 123 |

Gamepressure and GamingPH supply the new training pages. LaRevueD'Geek, RDR2.org and GosuNoob supply validation. All other new hosts are reserved for testing. The split keeps a whole source host together. The original source tables and the new table have no common pages. The [data checks](../gameplay/data.py) compare near-identical frames and check file hashes across all three tables.

The [reviewed headings](csv/wheel_tabs.csv) document the bright **active tab** in each open menu. The words of the other tabs may still be visible in gray. The original 35 wheel examples contained only seven on the Weapons tab. A targeted follow-up added 15 more screens on that tab, including [French](images/wheel-m017.jpg) and [Japanese](images/wheel-k032.jpg) examples. The total is now 22 Weapons, 14 Items, 11 Fishing and 3 Horse. The heading is a human annotation for comparing results across tabs. The model still only asks whether the wheel is open.

The 22 Weapons tab images split into three training, one validation, two previous confirmation and 16 new test views. The new test includes 12 images deliberately collected for this tab. The sample does not reflect how frequently a player opens any particular menu. Some pages show similar moments from the same scripted mission, especially the snowy opening chapter.

Compare [a full wheel in town](images/wheel-b030.jpg), [a dark scene](images/wheel-d096.jpg), [a different UI language](images/wheel-a069.jpg), [a fishing overlay](images/wheel-c074.jpg), [a guide with markings](images/wheel-g010.jpg) and [a rectangular inventory](images/wheel-g034.jpg). The dataset preserves visible markings and watermarks. The `trim` column records the video preview bars removed from each horizontal edge. A frame's `page` and `image_url` columns give the exact source.
