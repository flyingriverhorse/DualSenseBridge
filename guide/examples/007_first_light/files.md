# CNN file reference

[Guide](README.md) · [Practice setup](01-setup.md) · [Model locations](07-use-the-model.md)

The [HUD training folder](../../../training/games/007_first_light/hud/) contains the icon model and data. Its sibling [chase folder](../../../training/games/007_first_light/chase/README.md) contains the driving model and preparation code. Both share the [gallery](../../../training/games/007_first_light/gallery/) and [gallery builder](../../../training/games/007_first_light/make_gallery.py) in the game folder. For a first HUD training run, follow [the numbered chapters](README.md) so you work with a separate copy.

## Which files do I need?

| Task | Reads | Writes |
| --- | --- | --- |
| [Prepare one image](03-prepare-images.md) | A full screenshot and `config.json` | A new PGM at the requested path |
| [Audit inputs](04-split-and-rebuild.md) | `screenshots/`, `images/`, `csv/samples.csv` and `config.json` | A verification count on the console |
| [Train](05-train-and-export.md) | Configuration, sample records, training and validation PGMs | `model.onnx` and `history.json` in the selected run directory |
| [Evaluate](06-evaluate.md) | A specific ONNX file, configuration, sample records and all three sets of PGMs | Printed results, plus a report with `--write` |
| Browse the gallery | HTML, CSS, JavaScript, the original screenshots and download links | Nothing on disk until you choose a download |
| [Use the model while playing](07-use-the-model.md) | The game profile, ONNX model, personal settings and the live HUD | A temporary controller preset |

## The training package

### [`__init__.py`](../../../training/games/007_first_light/hud/__init__.py)

Marks `cnn` as a Python package. It lets the modules use relative imports such as `from .data import ROOT`. Importing the package alone starts no training.

### [`config.json`](../../../training/games/007_first_light/hud/config.json)

Defines the search rectangle and the three ordered feedback classes. `region` contains left, top, width and height as fractions of the game window. Each entry in `classes` has a display name and a preset ID. The code appends `unknown` as the last output. Keep the region and class order synchronized with the game's `hud` settings.

### [`data.py`](../../../training/games/007_first_light/hud/data.py)

Connects a sample row to a verified grid of pixels.

| Name in the code | What it does |
| --- | --- |
| `ROOT`, `SPLITS`, `UNKNOWN` | Define the package's own directory, the three permitted split names and the rejection label. |
| `Record` and `Record.from_row` | Convert one CSV row into typed fields. Check the local PGM filename, HTTPS source addresses, hash format and numeric coordinates. |
| `configuration` | Read `config.json`, create the ordered output list and reject duplicate preset IDs. |
| `read_records` | Check class names, split names, geometry, repeated frames or inputs, publishers crossing splits and missing training classes. |
| `read_grid` | Verify a file's path and SHA-256, then read one 40 × 20 grayscale file into a two-dimensional array. |

A record tells the program where to find the image and the expected answer. The network receives the pixels only.

### [`prepare.py`](../../../training/games/007_first_light/hud/prepare.py)

Converts full screenshots into model inputs. Run `prepare` with a source path and `--output` to create one PGM, or use `--audit` to check every accepted source.

- `extract` computes the search rectangle and calls the same shape selector as the app. It converts the selected coordinates back to full-frame pixels.
- `encode` writes the P2 header and 800 grayscale values with consistent line endings.
- `audit` checks original hashes, crop coordinates, thresholds, regenerated pixels and PGM hashes.
- `main` parses command-line options and refuses to overwrite an existing output.

[Step 3](03-prepare-images.md) shows the values for one frame. [Step 4](04-split-and-rebuild.md) uses the same functions on all 435 frames.

### [`train.py`](../../../training/games/007_first_light/hud/train.py)

Defines the PyTorch network, runs training and selects the weights to export.

| Name in the code | What it does |
| --- | --- |
| `training_device` and `CudaUnavailable` | Select CPU or CUDA. An unavailable requested GPU produces an explicit error. |
| `destination_for` | Choose the output folder from the device and the `--control` option. |
| `network` | Build three convolution blocks and the final four-score layer. |
| `tensors` | Load verified PGMs as floating-point inputs and turn class names into numbered targets. |
| `jitter` | Change position and brightness slightly in memory for training only. |
| `fit` | Sample batches, calculate loss, update weights and save the best validation result in memory. |
| `build` | Read the records, select training and validation rows, call `fit`, verify the exported model and write `history.json`. |
| `main` | Parse `--device cpu`, `--device cuda` and `--control`, then launch the chosen run. |

The table shows output folders inside the practice directory. In the repository, the CPU run uses `training/games/007_first_light/hud/` and the other runs use `training/games/007_first_light/experiments/`.

| Options | Output folder |
| --- | --- |
| Default or `--device cpu` | `cnn/` |
| `--device cpu --control` | `experiments/no_augmentation/` |
| `--device cuda` | `experiments/cuda/` |
| `--device cuda --control` | `experiments/cuda_no_augmentation/` |

### [`export.py`](../../../training/games/007_first_light/hud/export.py)

Called by the trainer. `graph` passes the input shape and names to the [shared ONNX graph builder](../../../training/onnx_graph.py). The builder represents the supported PyTorch layers and their weights in ONNX. `export` writes a temporary file, compares validation scores and decisions with OpenCV, and replaces the destination only after the checks pass. The practice setup copies the builder to `$lab/training/onnx_graph.py`.

### [`evaluate.py`](../../../training/games/007_first_light/hud/evaluate.py)

Measures a saved ONNX model without updating weights. `summarize` builds the confusion matrix and calculates precision, recall, F1, accuracy, false activations and rejected known examples. `evaluate` calls OpenCV for each grid, collects errors by filename and records hashes. `main` accepts `--model` to choose another export and `--write` to save a report beside it.

### [`make_gallery.py`](../../../training/games/007_first_light/make_gallery.py)

Connects the saved reference predictions to the browser viewer. `original` determines the screenshot extension from its source URL. `snapshot` turns each verified input and prediction into a browser record. `export_site` verifies the saved report and source images, then copies a standalone site to a new directory. Running the module without options refreshes `gallery/records.js`. The exercise keeps the gallery tied to the reference model.

## Data on disk

| File or directory | Meaning |
| --- | --- |
| [screenshots/](../../../training/games/007_first_light/hud/screenshots/) | The 435 accepted originals. Each source shares its filename stem with a PGM. |
| [images/](../../../training/games/007_first_light/hud/images/) | The 435 text PGM inputs. The filename links the pixel values to a label and split. |
| [review/](../../../training/games/007_first_light/hud/review/) | Thirty original frames set aside after review. See the exclusion table for the reasons. |
| `raw/` | Optional local cache of 1,550 frames without a usable candidate. Git ignores it. The practice run works without it. |
| [csv/README.md](../../../training/games/007_first_light/hud/csv/README.md) | Field definitions, source links, checksums and instructions for tracing an image. |
| [csv/inventory.csv](../../../training/games/007_first_light/hud/csv/inventory.csv) | One row per screened frame, including dimensions, decision and original checksum. |
| [csv/sources.csv](../../../training/games/007_first_light/hud/csv/sources.csv) | One row per guide page. Holds the publisher, reserved split and counts for each review outcome. |
| [csv/excluded.csv](../../../training/games/007_first_light/hud/csv/excluded.csv) | Thirty exclusion records. A `similar_grid` entry points to the matching retained PGM. |
| [csv/samples.csv](../../../training/games/007_first_light/hud/csv/samples.csv) | The 435 accepted examples with labels, source links, split assignments, crop coordinates, thresholds and hashes. |
| `__pycache__/` | Python's temporary bytecode cache, created locally when modules run. It is not a training input. |

**Look up any image.** Search the inventory for the original filename, then search `samples.csv` for the same stem with `.pgm`. An excluded frame has a row in `excluded.csv`. A `no_candidate` frame appears only in the screening records. For accepted examples, open `gallery/index.html#` followed by the stem, for example [#qd03-106](../../../training/games/007_first_light/gallery/index.html#qd03-106).

## Dependencies and run outputs

| File | How to use it |
| --- | --- |
| [README.md](../../../training/games/007_first_light/hud/README.md) | Reference commands for the original package, gallery export, troubleshooting and release preparation. |
| [requirements.txt](../../../training/games/007_first_light/hud/requirements.txt) | CPU PyTorch version used by the selected training run. Install after the [shared image dependencies](../../../training/requirements.txt). |
| [requirements-cuda.txt](../../../training/games/007_first_light/hud/requirements-cuda.txt) | PyTorch build for the separate NVIDIA CUDA environment. |
| [model.onnx](../../../training/games/007_first_light/hud/model.onnx) | The inference graph and trained weights. OpenCV reads this file. |
| [history.json](../../../training/games/007_first_light/hud/history.json) | Training seed, version, settings, per-epoch measurements, chosen epoch, export error and model hash. Read this to understand how the weights were selected. |
| [metrics.json](../../../training/games/007_first_light/hud/metrics.json) | Results measured after export. Read this to see test mistakes, counts, per-class scores, threshold and data hashes. |

## Browser viewer

| File in [gallery/](../../../training/games/007_first_light/gallery/) | What it does |
| --- | --- |
| [index.html](../../../training/games/007_first_light/gallery/index.html) | The page to open locally to inspect examples. |
| [style.css](../../../training/games/007_first_light/gallery/style.css) | Positions and styles the frame, crop, input pixels, scores and controls on different screen sizes. |
| [gallery.js](../../../training/games/007_first_light/gallery/gallery.js) | Filters the saved records, draws the pixels, shows the crop and keeps the selected frame ID in the URL. |
| [chase.js](../../../training/games/007_first_light/gallery/chase.js) | Shows the score for each frame, the racing preset state and the time left after a missed view. |
| [records.js](../../../training/games/007_first_light/gallery/records.js) | Generated values for every sample, including the 800 pixels, predicted label, score and crop. Regenerate it with `make_gallery.py`. |
| [preview.png](../../../training/games/007_first_light/gallery/preview.png) | A static browser screenshot used in Markdown. The training code never reads it. |

## Tests

| File | What a failing test can tell you |
| --- | --- |
| [test_data.py](../../../training/games/007_first_light/hud/test_data.py) | A source, hash, crop or split changed, a path is invalid, or the extractor handles a difficult case differently. |
| [test_training.py](../../../training/games/007_first_light/hud/test_training.py) | A training boundary, device choice, export, report or model copy no longer agrees with the expected behavior. |
| [test_artifacts.py](../../../training/games/007_first_light/hud/test_artifacts.py) | Review records, the control comparison or source parsing changed. |
| [test_gallery.py](../../../training/games/007_first_light/test_gallery.py) | The gallery no longer matches the HUD or chase results, or the exported site has missing files. |

Run these against the original package from the repository root. The command uses the CPU environment from [step 1](01-setup.md). Some training tests skip if PyTorch is unavailable.

```powershell
& $python -m pytest -q training/games/007_first_light/hud
```

## Related files outside the CNN directory

| Location | Role |
| --- | --- |
| [experiments/collection/](../../../training/games/007_first_light/experiments/README.md#what-the-collection-scripts-do) | The source discovery helpers and inventory checks. |
| [experiments/extraction/](../../../training/games/007_first_light/experiments/README.md#what-each-extraction-script-does) | Original and revised extractors, duplicate checks and review sheets. |
| [experiments/compare.py](../../../training/games/007_first_light/experiments/compare.py) | Compares the selected weights with the no-augmentation control on validation images only. |
| [src/detection/hud_cnn.py](../../../src/detection/hud_cnn.py) | `candidate` finds one connected shape. `icon_grid` scales it. `CnnModel` runs OpenCV. `decode` applies the score threshold. |
| [src/detection/dynamic.py](../../../src/detection/dynamic.py) | Resolves the model beside the profile, checks personal templates and tracks repeated decisions. |
| [src/games/bridge_profiles.py](../../../src/games/bridge_profiles.py) | Discovers packaged and external game folders. |
| [profiles/007_first_light/profile.json](../../../profiles/007_first_light/profile.json) | The executable mapping, HUD region, classifier type, class order and preset suggestions for the game. |
| [profiles/007_first_light/model.onnx](../../../profiles/007_first_light/model.onnx) | The selected model that the desktop build includes. |

[Back to the training guide](README.md)
