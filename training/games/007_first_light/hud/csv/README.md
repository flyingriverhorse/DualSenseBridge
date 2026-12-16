# 007 First Light · Finding the source of a model input

[Model guide](../README.md) · [Screenshots](../screenshots/) · [PGM images](../images/) · [Gallery](../../gallery/index.html)

Use the part of the filename before the extension as the sample ID. For example, `qd03-106` links [a screenshot](../screenshots/qd03-106.jpg), [its grayscale input](../images/qd03-106.pgm) and [the prediction](../../gallery/index.html#qd03-106). The number comes from the order of images in a local guide collection. It has no connection to game time.

## Which table should I open?

| Table | Data rows | What one row represents |
| --- | ---: | --- |
| [samples.csv](samples.csv) | 435 | A reviewed model input, its label and split, the source and the crop |
| [inventory.csv](inventory.csv) | 2,015 | A unique source frame, including frames that yielded no candidate |
| [sources.csv](sources.csv) | 49 | One guide page, its publisher, assigned split and counts |
| [excluded.csv](excluded.csv) | 30 | A candidate set aside during review, with the reason |

## Follow one row in PowerShell

Run from the repository root. This example only reads files.

```powershell
$csv = "training/games/007_first_light/hud/csv"
$sample = Import-Csv "$csv/samples.csv" | Where-Object name -eq "qd03-106.pgm"
$sample | Format-List
Import-Csv "$csv/inventory.csv" | Where-Object sha256 -eq $sample.source_sha256
Import-Csv "$csv/sources.csv" | Where-Object page -eq $sample.page
```

The row gives the label `gun_auto`, split `train` and publisher `questduo.com`. The crop starts at (858, 502), measures 113 × 37 pixels and uses a threshold of 190. The original frame is 1024 × 576 pixels. If a link changes, the SHA-256 checksum still identifies the exact bytes that were used.

## Field guide

| Column | Meaning |
| --- | --- |
| `name`, `file` | The PGM filename in `samples.csv` and the original frame filename in `inventory.csv` |
| `id` | The guide ID in `sources.csv` or the individual frame ID in `excluded.csv` |
| `label` | Human decision. The three preset IDs and `unknown` are described in the [label table](../../README.md#how-the-data-was-split). |
| `split`, `group` | The role of the example (`train`, `validation` or `test`) and the publisher used to keep related examples together |
| `page`, `url` | The article or gallery page and the direct image URL |
| `source_sha256`, `sha256` | SHA-256 of the original file. The inventory uses the shorter column name. |
| `pgm_sha256` | SHA-256 of the complete text PGM file, including its header and line endings |
| `x`, `y` | Top-left pixel of the selected shape measured from the top left of the original frame, starting at (0, 0) |
| `width`, `height` | Size of the selected shape in `samples.csv` and size of the full frame in `inventory.csv` |
| `threshold` | Minimum value required in each red, green and blue channel to keep a foreground pixel |
| `decision` | One of `no_candidate`, `ambiguous`, `similar_grid` or `kept` |
| `reason`, `match` | Why a candidate was excluded and the retained PGM it resembled, where applicable |
| `screened`, `candidates`, `kept` | Number of frames checked, shapes sent for review and inputs retained per source page |
| `ambiguous`, `repeated_frame`, `similar_grid` | Page totals for unclear labels, repeated original frames and near-identical input grids |

## How 2,015 frames became 435 examples

1. The collection used landscape screenshots at least 500 pixels wide, with aspect ratios between 1.42 and 2.65. Repeated covers were removed. The inventory records 2,015 distinct source hashes.
2. In 1,550 frames, the extractor found no single usable shape. These have the decision `no_candidate`. The optional `../raw/` cache is ignored by Git.
3. Reviewers checked 465 candidates. Three were ambiguous. For the others, the review script processed training, validation and test in order. It compared each 40 × 20 grid with earlier accepted grids. A mean absolute pixel difference divided by 255 of **0.006 or less** marked a near duplicate. This removed 27 more candidates. The [30 excluded screenshots](../review/) are retained for review.
4. Each of the 435 accepted screenshots has one PGM and a row in `samples.csv`. An `unknown` example has a real crop and teaches the model to reject an unsuitable shape. A `no_candidate` frame never enters the CNN.
5. Every publisher stays in a single split. Similar icons can still appear in different guides, even after filtering.

## Source pages

The counts below refer to accepted examples. See [sources.csv](sources.csv) for every page, including those with no accepted images.

| Split | Example guide pages and accepted counts by publisher | Total |
| --- | --- | ---: |
| Training | [QuestDuo](https://questduo.com/007-first-light/chapter-10-for-england-walkthrough/) (257) | 257 |
| Validation | [Gamer Social Club](https://gamersocialclub.ca/2026/06/30/007-first-light-chapter-08-time-to-die-collectibles-guide/) (48), [Raider King](https://raiderking.com/007-first-light-all-for-england-challenges-guide/) (37), [The Review Geek](https://www.thereviewgeek.com/007firstlight-chapter3-walkthrough/) (5) | 90 |
| Test | [PowerPyx](https://www.powerpyx.com/007-first-light-all-collectible-locations-guide/) (37), [Into Indie Games](https://intoindiegames.com/walkthroughs/007-first-light-for-england-walkthrough/) (35), [All Things How](https://allthings.how/007-first-light-wave-of-the-future-all-24-challenges-and-how-to-complete-them/) (15), [Interface In Game](https://interfaceingame.com/games/007-first-light/) (1) | 88 |

The game and guide images belong to their respective owners. This repository grants no additional license to those images. They stay outside the desktop package. Check permission for redistribution before publishing a gallery.

## Add a reviewed example

Start with a local screenshot you can use. Run [prepare](../README.md#make-one-pgm) to create a fresh PGM and print both hashes and crop details. Review the original before assigning the label. Keep related frames from the same publisher or recording together. Check for duplicate images, update the inventory, page totals and the relevant sample or exclusion row, then run the data tests.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.games.007_first_light.hud.prepare --audit
& $python -m pytest -q training/games/007_first_light/hud/test_data.py
```

The recorded reports describe a fixed dataset. A changed dataset needs its own evaluation, matching reports and updated counts. The [experiments guide](../../experiments/README.md) explains how to replay the review.
