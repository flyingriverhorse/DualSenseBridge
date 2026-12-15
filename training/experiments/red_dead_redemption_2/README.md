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
