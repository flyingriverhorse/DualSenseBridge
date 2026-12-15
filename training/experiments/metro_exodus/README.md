# Metro Exodus screenshots

[Open the image folder](images/) or look up a frame in the [label and source table](csv/frames.csv). See the [shared experiment guide](../gameplay/README.md) for reproduction steps.

| Split | Frames | Map in hand | Book prompt | Bag prompt | Four-way overlay |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 127 | 23 | 43 | 12 | 6 |
| Validation | 71 | 9 | 18 | 5 | 2 |
| Test | 212 | 21 | 69 | 21 | 1 |

A single frame can contribute to several columns. The [map in hand](images/ppmv-001.jpg) shows the navigation device in first-person view. The [journal](images/iig-m-009.jpg) and [full-screen map](images/iig-m-033.jpg) are different states.

The lower-left [four-way selector](images/ppmv-063.jpg) is the decision to pause recognition. A [book prompt and selector together](images/ppmv-017.jpg) demonstrate why both labels matter. A prompt means something nearby can be interacted with. It does not confirm the item in the player's hands.

Training uses PowerPyx walkthroughs. Validation uses a different PowerPyx chapter, Hold To Reset and GamesRadar+. The test uses only PlayStation Universe and Interface In Game. One test frame shows an open selector. This is a limited check of one layout.

## First offline run

[Model settings](models/training.json) · [Replay profile](models/profile.json) · [Confusion matrices](evaluation/summary.json) · [Per-frame predictions](evaluation/csv/predictions.csv) · [Timing trace](evaluation/csv/sequences.csv)

| Test | What happened on the 212 reserved screenshots |
| --- | --- |
| First-person map | 21 of 21 held maps found. Two false activations on the [options screen](images/iig-m-021.jpg) and [full-screen map](images/iig-m-033.jpg). |
| Four-way selector | The CNN found the one open menu and incorrectly paused on eight other screens. Both centered geometry and the fixed reference missed that menu. |
| HUD prompt | 35 of 69 books and all 21 bags found. Three false activations and 34 missed books. |
| Combined desktop decision | 211 correct. One incorrect menu pause hid a map false positive. |
| Timing | 10 of 10 steps matched the fixture with [the one open selector](images/psu-196.jpg). |

Several source images have a different aspect ratio. Compare the book in [this training frame](images/ppmv-006.jpg) and [this missed test frame](images/psu-000.jpg). It shifts vertically within the fixed input box. These tests cover individual screenshots and cannot establish reliability in a live game.

## Shifted overlay experiment

The [revised profile](layout_jitter/models/profile.json) uses the same RGB map model, a hybrid RGB and edge menu classifier and a separate edge model for prompt measurements. See the [training comparison](layout_jitter/models/csv/selection.csv) and [training record](layout_jitter/models/training.json).

- On the [original test repeated](layout_jitter/evaluation/summary.json), HUD results improved from 175/212 to 211/212. Incorrect menu pauses fell from eight to one. The [full-screen map](images/iig-m-033.jpg) is still a false pause.
- On the [85 new images](csv/confirmation.csv), the [first run](confirmation/summary.json) found the open selector and made seven false pauses. The [second run](layout_jitter/confirmation/summary.json) found it without a false pause. It misread [another prompt](images/et-d-011.jpg) as a book and [this scene](images/et-y-006.jpg) as a map. All 11 books were found. There were no bag prompts in this set.
- Inspect [each new prediction](layout_jitter/confirmation/csv/predictions.csv) and the [ten-step trace](layout_jitter/confirmation/csv/sequences.csv). The [open selector](images/mvt04-000.jpg) comes from a small video preview.
