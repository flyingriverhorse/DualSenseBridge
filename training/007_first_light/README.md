# 007 First Light HUD dataset

[The manifest](samples.csv) links each effect label to a small [grayscale coverage grid](images/). These PGM images are the actual training and check inputs. They store 24 aggregate measurements per icon. The original source frames and UI artwork are excluded.

| Preset | Training | Check |
| --- | ---: | ---: |
| `gun_semi` | 3 | 2 |
| `gun_auto` | 2 | 2 |
| `gun_heavy` | 1 | 0 |
| `unknown` | 0 | 1 |

## Data origin and scope

The six training grids preserve the numeric icon examples from the first 007 profile. The profile used references from [Interface In Game](https://interfaceingame.com/games/007-first-light/), [PowerPyx](https://www.powerpyx.com/007-first-light-all-intel-locations-mi6-files/) and QuestDuo. The original profile did not record individual training-frame IDs.

The five check grids come from QuestDuo gameplay references for [chapter 3](https://questduo.com/007-first-light/chapter-3-all-the-time-in-the-world-walkthrough/), [chapter 5](https://questduo.com/007-first-light/chapter-5-beyond-the-grave-walkthrough/), [chapter 9](https://questduo.com/007-first-light/chapter-9-wave-of-the-future-walkthrough/) and [chapter 10](https://questduo.com/007-first-light/chapter-10-for-england-walkthrough/). Names record the chapter and local frame index. Their expected outputs are regression checks based on prior HUD matches. Some views are closely related to training examples.

The [profile](../../profiles/007_first_light/profile.json) searches the lower-right region of the client. A bright connected component is reduced to a 6 × 4 occupancy grid. The CSV preserves the approximate aspect ratio before resizing. Each label describes a trigger effect group. The 24 names offered in the application are manual choices.

## Limitations

These examples are too few to estimate live accuracy. The heavy group lacks an independent check example. A useful next dataset would include independent recordings at different HUD scales, negative examples from menus and cutscenes, and more examples for each effect. The training command and file format are documented in the [training guide](../README.md).
