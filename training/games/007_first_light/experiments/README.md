# 007 First Light · Experiment guide

[007 overview](../README.md) · [Selected CNN and installation](../cnn/README.md) · [Dataset records](../cnn/csv/README.md) · [Sample gallery](../cnn/gallery/index.html)

Use this folder to see **why the current model was chosen** and to repeat the checks. The desktop app gets its model from the [game profile](../../../../profiles/007_first_light/README.md). Nothing in this folder is loaded while you play.

See the [chase and contact replay](video-replay.md) for the video sources, intervals and 007 results. The [contact trainer](../../../experiments/impacts/README.md) works with recordings from any game.

## What was tried?

| Question | What we found | Where to inspect it |
| --- | --- | --- |
| Where did the images come from? | 49 pages from eight publishers yielded 2,015 unique frames for screening. | [Collection](#collect-and-check-the-sources) |
| Could the extractor find more usable shapes? | On the same frames, v1 found 153 candidates and v2 found 465. Review kept 435. | [Extraction and review](#compare-the-two-extractors) |
| Do small changes to training images help? | Both models got 86/90 on validation. The model trained with small shifts and brightness changes handled more shifted inputs correctly. | [Augmentation experiment](#compare-training-with-and-without-augmentation) |
| Can this train on an NVIDIA GPU? | Yes. A separate RTX 5070 Ti run produced an export that works with OpenCV on CPU. | [CPU and CUDA results](#cpu-and-cuda-results) |

A **candidate** is a shape found in a screenshot. A **label** is a human decision about that shape. A **prediction** is what the trained model decides. Finding more candidates can give reviewers more material. It says little about how accurate a model will be.

## Start with the saved results

No training or downloads are needed to open the existing files.

1. Open the [first contact sheet](extraction/v1/cnn-candidates.png). Each tile shows a shape and its frame ID. Compare it with a [second-pass sheet](extraction/v2/v2-pp-0.png).
2. Open the [color review sheet](extraction/v2/cnn-review-rois.png). The surrounding game interface helps a reviewer decide whether a shape is useful.
3. Find an ID in [samples.csv](../cnn/csv/samples.csv) or [excluded.csv](../cnn/csv/excluded.csv). An accepted example has a full [screenshot](../cnn/screenshots/) and a matching [PGM input](../cnn/images/).
4. Open [the gallery](../cnn/gallery/index.html) locally to compare human labels with the saved predictions. Use **Test** and **Errors only** for the four mistakes.
5. Read [comparison.json](comparison.json) to see the validation scores for the two training approaches.

## Set up the commands

Run the PowerShell examples from the **repository root**. Use Python 3.12. If you already followed the [CNN setup](../cnn/README.md#check-the-data-and-model), reuse that environment and just set `$python`.

```powershell
py -3.12 -m venv build/cnn
$python = "build/cnn/Scripts/python.exe"
& $python -m pip install -r training/requirements.txt pytest
```

The commands below read the saved data and reports. They work with a clean checkout and shared dependencies. Only retraining needs PyTorch.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.games.007_first_light.experiments.collection.cnn_collect
& $python -m training.games.007_first_light.experiments.extraction.curate
& $python -m training.games.007_first_light.experiments.compare
```

Expect **465 verified originals**, **435 distinct grids**, **27 near duplicates** and the two comparison rows below. The three ambiguous candidates were set aside before duplicate checking.

```text
augmentation 86 343
no_augmentation 86 317
```

The first number is the count of correct predictions on 90 original validation images. The second is the count on 360 shifted views of those same images.

## File map

| Location | Role |
| --- | --- |
| [`__init__.py`](__init__.py) | Gives the experiment modules access to the selected CNN's data, preparation and evaluation functions. |
| [collection/](collection/) | Checks local source frames and finds candidate URLs in previously saved guide pages. |
| [extraction/](extraction/) | Contains both extraction passes, the review sheets, counts and tools for replaying the selection. |
| [compare.py](compare.py) | Loads two frozen ONNX files, verifies their hashes against their histories and scores the validation images. |
| [comparison.json](comparison.json) | Saved scores, selected epochs, model hashes and original validation errors for both approaches. |
| [no_augmentation/](no_augmentation/) | [Control model](no_augmentation/model.onnx) and [training log](no_augmentation/history.json) from a run without changes to the training images. |
| [cuda/](cuda/) | [GPU-trained model](cuda/model.onnx), [device and training log](cuda/history.json) and [OpenCV evaluation](cuda/metrics.json). |
| `cuda_no_augmentation/` | Optional output of `train --device cuda --control`. Created only when that combination is run. |
| [../cnn/](../cnn/README.md) | The shared dataset, selected model and ordinary training commands. |
| [Earlier kernel ridge archive](../../../experiments/kernel_ridge/README.md) | The older experiment with 6 × 4 inputs. It has its own code, data and export. |

## Collect and check the sources

The first step was to inspect gameplay walkthroughs and interface galleries for screenshots. The collection excluded small previews, repeated covers and unsuitable aspect ratios. The original discovery pass found 2,129 distinct image links in saved guide pages. All 2,015 inventory URLs appeared in that set. Those temporary HTML files are no longer part of the project. Current web pages can change, so the [inventory](../cnn/csv/inventory.csv) and the [per-page counts](../cnn/csv/sources.csv) are the record of what was actually used.

### What the collection scripts do

The `cnn_` prefix comes from the original collection work. Most of these files are helper modules. The two commands to run directly are `cnn_collect` and `cnn_plus`.

| File in [collection/](collection/) | Purpose |
| --- | --- |
| [`__init__.py`](collection/__init__.py) | Marks the source collection package. |
| [cnn_collect.py](collection/cnn_collect.py) | Reads the fixed inventory, finds the right local folder and checks each file's SHA-256. Can restore missing raw files when explicitly requested. |
| [cnn_plus.py](collection/cnn_plus.py) | Runs all the site-specific filters on one local HTML file and prints unique candidate URLs. |
| [cnn_more.py](collection/cnn_more.py) | Reads HTTPS links from `src`, `href` and `data-src` attributes, including images that load when a reader scrolls. |
| [cnn_more_frames.py](collection/cnn_more_frames.py) | Selects links for QuestDuo, PowerPyx and Interface In Game. |
| [cnn_ah.py](collection/cnn_ah.py) | Selects All Things How and Raider King guide images. |
| [cnn_extras.py](collection/cnn_extras.py) | Picks screenshots from The Review Geek walkthroughs. |
| [cnn_gsc.py](collection/cnn_gsc.py) | Filters Gamer Social Club image links. |
| [cnn_alternates.py](collection/cnn_alternates.py) | Recovers the original Into Indie Games image address from a WordPress resizing URL. |

To inspect a guide you saved yourself, replace the example path with the path to your HTML file. The command prints possible links. It leaves the dataset and labels unchanged.

```powershell
& $python -m training.games.007_first_light.experiments.collection.cnn_plus "path/to/saved-guide.html"
```

### What is available offline?

| Folder | Count | When it is needed |
| --- | ---: | --- |
| [../cnn/screenshots/](../cnn/screenshots/) | 435 | Accepted originals for the gallery and input audit |
| [../cnn/review/](../cnn/review/) | 30 | Three ambiguous and 27 near-duplicate candidates for review |
| `../cnn/raw/` | 1,550 | Optional local cache for full screening replays. Ignored by Git. |
| [extraction/v1/other/](extraction/v1/other/) | 4 | Additional historical frames from the first pass, outside the final 2,015-frame inventory |

By default `cnn_collect` checks the first two folders. If the optional cache is present, include it with the following command.

```powershell
& $python -m training.games.007_first_light.experiments.collection.cnn_collect --all
```

**Optional network step.** Only use this command if you need the full screening replay and are allowed to retrieve the source images. It can download up to 1,550 missing raw images. Normal training, evaluation and gallery export work without this cache.

```powershell
& $python -m training.games.007_first_light.experiments.collection.cnn_collect --restore-raw
```

The restore command uses the recorded HTTPS URLs, rejects redirects and checks each file against the original hash. An unavailable or changed source can stop the replay. Keep the original inventory intact so that a different image cannot silently take the place of the old one.

## Compare the two extractors

An extractor turns part of a screenshot into a mask for a reviewer. The contact sheets are a way to look at many masks at once. The trainer reads individual 40 × 20 PGM files from [../cnn/images/](../cnn/images/).

### Why there are two different v1 counts

| Run | Frames examined | Candidates | What was held constant |
| --- | ---: | ---: | --- |
| Original v1 collection | 1,480 | 142 | The [historical frame list](extraction/csv/scan_v1.csv) and original OpenCV decoding |
| v1 on the final inventory | 2,015 | 153 | The same frames and image decoder as the v2 comparison |
| v2 on the final inventory | 2,015 | 465 | The same frames and image decoder as the v1 comparison |

The [original 007 extractor](../../../../src/games/first_light_007.py) is shared by the historical replay and legacy desktop profiles. The first run used one brightness threshold of 190 and narrow limits for size, shape and location. Reviewers inspected the 142 candidates and the lower-right areas of the other 1,338 images. A frame without a candidate might have no visible icon at all.

The second pass tried 190, then 130 and 100. It also changed the allowable proportions, position and filled area. Both extractors found candidates in **151** of the same frames. On the full comparison, v2 found 169 candidates at 190, 183 at 130 and 113 at 100. Several rules changed together, so this experiment cannot isolate the effect of brightness alone. [counts.json](extraction/counts.json) contains the raw counts.

### Read the saved sheets

| Folder or file | What you will see |
| --- | --- |
| [csv/scan_v1.csv](extraction/csv/scan_v1.csv) | The 1,480 original filenames and whether the v1 pass extracted a shape. |
| [v1/cnn-candidates.png](extraction/v1/cnn-candidates.png) | All 142 original candidates on one sheet. |
| [v1/sheet-*.png](extraction/v1/) | Smaller sheets grouped by guide. [other/](extraction/v1/other/) holds four original images needed to replay this list. |
| [missed/miss-*.png](extraction/missed/) | Small grayscale views of the lower-right areas that v1 passed over. |
| [missed/hit-check.png](extraction/missed/hit-check.png) | The same style of review for frames where v1 found a shape. |
| [v2/v2-*.png](extraction/v2/) | Sheets of v2 candidate masks grouped by source prefix and page number. The identical [iface sheet](extraction/v1/sheet-iface.png) is stored once in v1. |
| [v2/cnn-review-rois.png](extraction/v2/cnn-review-rois.png) | Color close-ups for checking uncertain labels in context. ROI means region of interest. |

### What each extraction script does

| File in [extraction/](extraction/) | Input and output |
| --- | --- |
| [`__init__.py`](extraction/__init__.py) | Marks the package for the extraction and review commands. |
| [cnn_scan.py](extraction/cnn_scan.py) | Reads the historical CSV and original frames, checks the fixed-threshold decisions, then writes the original overview and group sheets. |
| [cnn_hud_review.py](extraction/cnn_hud_review.py) | Reads the original list and builds both the missed-frame pages and the hit check. |
| [cnn_scanv2.py](extraction/cnn_scanv2.py) | Runs both rules on identical decoded frames. Prints counts and optionally writes `v2-*.png` and `counts.json`. |
| [cnn_check_labels.py](extraction/cnn_check_labels.py) | Takes frame IDs and makes a color contact sheet for human review. With no IDs it uses the saved review list. |
| [curate.py](extraction/curate.py) | Replays the manual decisions and duplicate check. Verifies that every retained grid matches the recorded PGM. |
| [export_frames.py](extraction/export_frames.py) | Reads a flat local cache, checks filenames and hashes, then copies originals into their appropriate folders. It refuses to overwrite different bytes. |

### Replay the review with the files in Git

Choose a fresh output directory under `build/` so the archived sheets remain unchanged.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.games.007_first_light.experiments.extraction.cnn_check_labels --output build/review/labels.png
& $python -m training.games.007_first_light.experiments.extraction.cnn_check_labels qd03-106 pp-085 --output build/review/pair.png
& $python -m training.games.007_first_light.experiments.extraction.cnn_scanv2 --output build/review/subset
& $python -m training.games.007_first_light.experiments.extraction.curate
```

Open `build/review/pair.png` to see two examples side by side. The default v2 command examines the 465 saved candidates only. On that subset, v1 finds 151 candidates and v2 finds 465. The subset is already filtered by v2, so use the full inventory for a fair comparison.

To repeat the full runs, first verify the optional `raw/` cache with `cnn_collect --all`. Then run the following commands.

```powershell
& $python -m training.games.007_first_light.experiments.extraction.cnn_scanv2 --all --output build/review/v2
& $python -m training.games.007_first_light.experiments.extraction.cnn_scan --output build/review/v1
& $python -m training.games.007_first_light.experiments.extraction.cnn_hud_review --output build/review/missed
```

Compare `build/review/v2/counts.json` with [the full recorded result](extraction/counts.json). The original v1 command should report 142 candidates. The HUD review should report 142 hits and 1,338 misses.

### Restore the folder layout from a flat cache

This optional helper is for an existing directory of original images using the filenames in the inventory. It reads from one folder and copies verified files to another. Replace the first path with your local cache.

```powershell
& $python -m training.games.007_first_light.experiments.extraction.export_frames "path/to/flat-cache" build/review/restored
```

The default writes 435 files to `restored/screenshots/` and 30 to `restored/review/`. Add `--all` if your cache contains all 2,015 files and you also want `restored/raw/`. The other scripts still read from the standard `../cnn/` folders.

### How 465 candidates became 435 usable examples

Three labels were unclear. For the remaining shapes, the script works through training, validation and test in order. It centers each shape on a 40 × 20 canvas, compares it with previous accepted grids and computes the average absolute pixel difference divided by 255. A result of **0.006 or less** marks a near duplicate. This excluded 27 images. The [exclusion list](../cnn/csv/excluded.csv) records the reason and the matching file where available.

The split is by publisher. A single publisher never supplies two different splits. Similar artwork can still appear in different guides. This is one reason to treat the measurements as estimates for this particular set of inputs.

## Compare training with and without augmentation

**Augmentation** means making small temporary changes to training images. The question was whether those changes help when a real icon lands a pixel away from its usual position.

Both runs used the same 257 training examples, network, initial weights, sampling order and 60 epochs. The control kept the input pixels unchanged. The other run shifted the shape by up to one pixel in each direction and multiplied brightness by a factor between 0.85 and 1.00. The shifts and brightness changes were varied together.

[compare.py](compare.py) loads the saved models in OpenCV. It first scores the original 90 validation images. Then it moves each one a single pixel left, right, up and down. This gives 360 views. The black border keeps the shifts from wrapping any visible pixels around the opposite edge.

| Validation measure | [Unchanged images](no_augmentation/history.json) | [Augmented images](../cnn/history.json) |
| --- | ---: | ---: |
| Selected epoch | 15 | 24 |
| Correct on original inputs | 86/90 | 86/90 |
| Macro F1 on original inputs | 0.962521 | 0.962521 |
| Correct on shifted views | 317/360 | 343/360 |

Both runs missed the same four original validation examples. The augmented run made **26 more correct decisions** on the shifted views. That is why the augmented model was selected. The 360 views still represent the same 90 examples. They do not add 360 independent screenshots or measure the effect of brightness alone.

### Repeat the comparison

To read the two existing exports, just run `experiments.compare`. To rebuild the control first, use the CPU environment from the [CNN guide](../cnn/README.md#train-on-cpu). Skip the install line if CPU PyTorch is already available.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m pip install -r training/games/007_first_light/cnn/requirements.txt
& $python -m training.games.007_first_light.cnn.train --device cpu --control
& $python -m training.games.007_first_light.experiments.compare
```

The training command replaces `no_augmentation/model.onnx` and `no_augmentation/history.json`. The comparison prints results without changing the saved report. After reviewing them, you can refresh the tracked report explicitly.

```powershell
& $python -m training.games.007_first_light.experiments.compare --write
```

The comparison checks the model hashes in both histories and reads only validation grids. It does not choose between runs by looking at test scores. If a history is stale, restore the matching pair of files or repeat that run before comparing again.

## CPU and CUDA results

The second question was whether the same training approach would work on an NVIDIA GPU and still produce a file that the desktop app could load.

| Recorded result | [CPU reference](../cnn/history.json) | [CUDA experiment](cuda/history.json) |
| --- | ---: | ---: |
| PyTorch | 2.15.0+cpu | 2.10.0+cu130 |
| Device | CPU | NVIDIA GeForce RTX 5070 Ti |
| Epochs completed | 60 | 60 |
| Selected epoch | 24 | 24 |
| Validation decisions matching labels | 86/90 | 86/90 |
| PyTorch and OpenCV decisions in agreement | 90/90 | 90/90 |
| Largest raw score difference during export | 0.00000572 | 0.00000954 |
| Correct on the test set | 84/88 | 84/88 |
| Test macro F1 | 0.851278 | 0.851278 |

The two files have different SHA-256 checksums. Both made the same four test mistakes. Compare the [CPU report](../cnn/metrics.json) with the [CUDA report](cuda/metrics.json). This checks that the exported model works across the two environments. The runs used different PyTorch versions, and no controlled speed comparison was made.

The original CPU run remains the selected release model. The GPU experiment used the already selected approach. It did not change the test split, class order or confidence threshold. OpenCV can run the GPU-trained ONNX file on a CPU without installing PyTorch.

### Check the existing GPU export on any machine

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.games.007_first_light.cnn.evaluate --model training/games/007_first_light/experiments/cuda/model.onnx
```

### Repeat the training on an NVIDIA GPU

First follow [the separate CUDA setup](../cnn/README.md#train-on-an-nvidia-gpu). Then run the following in PowerShell.

```powershell
$gpu = "build/cnn-cuda/Scripts/python.exe"
& $gpu -m training.games.007_first_light.cnn.train --device cuda
& $gpu -m training.games.007_first_light.cnn.evaluate --model training/games/007_first_light/experiments/cuda/model.onnx --write
```

The training command replaces the weights and history under `cuda/`. The evaluation command refreshes `cuda/metrics.json`. The GPU model stays separate from the selected reference and the profile. For an optional GPU control run, combine `--device cuda` with `--control`. That writes to `cuda_no_augmentation/`. The saved `compare.py` comparison always reads the selected model and the CPU control.

## Which files will change?

| Action | Files written |
| --- | --- |
| `cnn_collect`, `cnn_collect --all`, `cnn_plus`, `curate`, `compare`, `evaluate` | None by default |
| `cnn_collect --restore-raw` | Only missing raw files from the recorded inventory |
| Review and extraction commands with `--output` | The requested file or folder. Use a fresh location in `build/`. |
| `export_frames` | Copies original images into the destination you specify |
| `cnn.train --device cpu` | The selected model and training history under `../cnn/` |
| `cnn.train --device cpu --control` | Model and history under `no_augmentation/` |
| `cnn.train --device cuda` | Model and history under `cuda/` |
| `experiments.compare --write` | [comparison.json](comparison.json) |
| `cnn.evaluate --model .../model.onnx --write` | `metrics.json` next to the named model |

If you want to test new weights in the desktop app, follow [Install a model](../cnn/README.md#install-a-model). Keep the profile configuration and the ONNX file together. None of the collection, training or comparison commands switch the live profile on their own.

## Check the records after a change

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m pytest -q training/games/007_first_light/cnn/test_data.py training/games/007_first_light/cnn/test_artifacts.py training/games/007_first_light/cnn/test_training.py
```

If a check fails, start with the first filename in the message. A source checksum points to changed original bytes. A PGM mismatch points to the extraction step or a changed grid. A stale training history points to weights and a log from different runs. Keep the saved evidence until you know which step changed.
