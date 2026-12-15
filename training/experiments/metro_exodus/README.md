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
