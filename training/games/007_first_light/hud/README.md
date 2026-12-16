# 007 First Light · HUD CNN user guide

[007 overview and diagram](../README.md) · [Browse example images](../gallery/index.html) · [Data and sources](csv/README.md) · [Experiments](../experiments/README.md)

This folder contains the model used by DualSenseBridge 0.4.0, the 435 images it was built and checked with, and the code to repeat the work. The CNN reads the shape of the active icon in the game's heads-up display (HUD). It chooses a controller preset or returns **unknown**.

## Choose a starting point

To repeat this run, follow the [007 worked example](../../../../guide/examples/007_first_light/README.md). It rebuilds all 435 inputs and trains a separate copy under `build/`. The [file reference](../../../../guide/examples/007_first_light/files.md) connects each module to its inputs and outputs. To use your own screenshots and presets, follow the [general training guide](../../../../guide/README.md).

| Your goal | What you need | Where to go |
| --- | --- | --- |
| Play the game | DualSenseBridge and a DualSense | [Use the built-in model](#use-the-built-in-model) |
| Look at the images and mistakes | A browser and a local copy of the [007 game folder](../README.md) | [Explore the gallery](#explore-the-gallery) |
| Check the saved model | Python 3.12 and the shared packages | [Check the data and model](#check-the-data-and-model) |
| Learn how it works | One example and the model diagram | [From pixels to a decision](#from-pixels-to-a-decision) |
| Repeat training | PyTorch for [CPU](#train-on-cpu) or [NVIDIA CUDA](#train-on-an-nvidia-gpu) | [Training settings](#what-happens-during-training) |
| Try a different export in the app | A compatible ONNX file and the matching profile | [Install a model](#install-a-model) |
| Share a static copy | A checked model, data and local space for the gallery | [Prepare the gallery for GitHub Pages](#prepare-the-gallery-for-github-pages) |
| Look up a file or fix a problem | This guide | [File map](#file-map) · [Troubleshooting](#troubleshooting) |

## Use the built-in model

**A regular player can skip every installation and training command on this page.** The app includes the [game settings](../../../../profiles/007_first_light/profile.json) and the [tested ONNX model](../../../../profiles/007_first_light/model.onnx).

1. Connect the DualSense and open DualSenseBridge and the game. Xbox mode and HUD detection start automatically by default.
2. To review saved choices, open **Manage Game Profiles → 007firstlight.exe**.
3. Check the per-game switch and **Automatic feedback → HUD icons**.
4. Switch back to the game. Keep the lower-right icon visible. Change to an item with a different preset and give the detector two consecutive frames.

**HUD icons → Capture in 5 s** is optional. Use it when you want to teach the app a personal match. A saved template takes priority over a prediction. A custom region uses personal matching only. Saving a template changes local settings and leaves the trained weights alone.

The [live detector](../../../../src/detection/dynamic.py) requires a known preset score of at least **0.80** on two consecutive matches. If it loses the match for about a second, it releases the temporary effect. The manual list has 24 suggestions. The model has only three feedback groups and one rejection class. [Driving and melee](../../../../profiles/007_first_light/README.md) follow separate rules.

## Explore the gallery

Open [gallery/index.html](../gallery/index.html) from a local checkout. The gallery runs offline with JavaScript enabled. The GitHub file viewer shows the HTML source. Download the folder structure or use the [static export](#prepare-the-gallery-for-github-pages) to browse it.

Choose [Chase camera](../gallery/index.html#chase) for the driving model. The six steps use the shipped classifier on a sequence of reviewed stills. Steps 1 and 4 show how the same score can leave the effect off or keep it active. Below the replay, select one of nine driving sections to compare the 007 CNN with NanoDet on a separate validation video.

[![Screenshot of the interactive gallery with a highlighted icon, its grayscale mask and the prediction](../gallery/preview.png)](../gallery/index.html#qd03-106)

1. Start with [qd03-106](../gallery/index.html#qd03-106). The yellow outline marks the selected shape in the full screenshot. Click the frame to open it at its original size.
2. Compare the color crop with the 40 × 20 grayscale input. The **PGM** link downloads the actual input file.
3. Compare **Human label** with **CNN prediction**. The meter shows the highest score among the three known presets. **Unknown** can mean that none of them reached the threshold.
4. Select **Test** and check **Errors only**. The four remaining frames show each kind of mistake. Use the left and right arrow keys to browse. The URL ends with the selected frame ID so you can reopen that example.
5. The publisher link under the screenshot opens the original guide online. **Samples CSV** and **Results JSON** open local data.

The gallery displays saved decisions. It does not run the network or connect to a game. The score for a frame and the two-frame rule for live switching answer different questions.

## Check the data and model

Run all commands from the **repository root**, the folder containing `src`, `profiles` and `training`. The examples use Windows PowerShell. The `-m` form lets the scripts import the app's own image processing code. Use the module names exactly as shown, including `007_first_light`.

### Set up a new environment

For a fresh checkout, use 64-bit Python 3.12. If `build/cnn/Scripts/python.exe` already works with the training packages, skip creation and installation. Set `$python` again in each new PowerShell window.

```powershell
py -3.12 -m venv build/cnn
$python = "build/cnn/Scripts/python.exe"
& $python -m pip install -r training/requirements.txt pytest
```

On Linux, use `python3.12 -m venv build/cnn` and `build/cnn/bin/python` in place of the Windows executable. The [shared requirements](../../../requirements.txt) install NumPy for arrays, Pillow for image loading, OpenCV for image processing and prediction, and ONNX for model files. Pytest runs the checks. PyTorch is optional until you train.

**Already have an environment created with `uv`?** It may have no `pip` command. Use `uv pip check --python build/cnn/Scripts/python.exe` to check installed dependencies. For the CUDA environment, use `uv pip check --python build/cnn-cuda/Scripts/python.exe`. A working environment can go straight to the checks or training commands. Keep the CPU and CUDA versions of PyTorch in separate environments.

### Run the read-only checks

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.games.007_first_light.hud.prepare --audit
& $python -m training.games.007_first_light.hud.evaluate
& $python -m pytest -q training/games/007_first_light/hud
```

- The audit should print `Verified 435 sources and inputs.` It checks the SHA-256 checksum of every original, the selected shape, its coordinates, the threshold and every PGM pixel.
- Evaluation loads [model.onnx](model.onnx) through OpenCV and prints the counts, confusion matrices and test errors. Expect **257/257**, **86/90** and **84/88** for the selected export.
- Tests check the data, gallery, saved metrics, experiment records and the copy in the app profile. Tests that require PyTorch can skip when it is absent. The recorded CUDA export can be checked on a CPU.

### Make one PGM

The Portable Graymap (PGM) format stores a grayscale image as plain numbers. Try the same frame the gallery uses. Pick a fresh output filename if you have run this before.

```powershell
& $python -m training.games.007_first_light.hud.prepare training/games/007_first_light/hud/screenshots/qd03-106.jpg --output build/qd03-106.pgm
Get-Content build/qd03-106.pgm -TotalCount 3
Get-FileHash build/qd03-106.pgm, training/games/007_first_light/hud/images/qd03-106.pgm
```

The hashes should match. The script prints `x=858, y=502, width=113, height=37, threshold=190`. The file starts with the following three lines.

```text
P2
40 20
255
```

`P2` means a text grayscale image. Next come width and height, then the largest possible pixel value. Each of the next 20 rows holds 40 values. Zero is black, 255 is white. This file has no label inside it. The [samples table](csv/samples.csv) pairs the filename with a label. Preparing a single file leaves that table unchanged.

## From pixels to a decision

[![Screenshot selection, data splits, training and live prediction](../diagrams/pipeline.svg)](../diagrams/pipeline.svg)

### 1. Find a single shape

[config.json](config.json) defines the search region as fractions of the game window. Start at 70% of the width and 76% of the height. Search a rectangle 28% wide and 23% high. The same [image processing functions](../../../../src/detection/hud_cnn.py) are used when preparing the data and when playing.

The extractor takes the lowest of the three color channels at each pixel. This favors light neutral shapes over bright colored effects. It tries a threshold of 190 first, then 130 and 100 if necessary. At each level it groups touching pixels into shapes and checks their size, position, proportions and how much of the bounding box they fill.

- Exactly one suitable shape gives a candidate.
- Several suitable shapes at the same level make the frame ambiguous. The extractor stops.
- With no suitable shape at any level, there is nothing to classify.

The accepted shape becomes a white mask on black. `icon_grid` scales it to fit inside 38 × 18 pixels, keeps its proportions and centers it on a 40 × 20 canvas. A margin of at least one pixel stays clear. The CNN sees these 800 grayscale values. The rest of the screenshot is left out.

### 2. Teach the network what the shape means

The [dataset guide](csv/README.md) traces the original 2,015 frames from 49 pages. The reviewed data has 435 inputs from eight publishers. Each publisher stays in one split to reduce overlap.

| Split | Images | How the code uses them |
| --- | ---: | --- |
| Training | 257 | Adjust weights during training |
| Validation | 90 | Choose an epoch, compare approaches and check the exported model |
| Test | 88 | Measure performance once a candidate has been selected |

The output order must match the profile. It is `gun_semi`, `gun_auto`, `gun_heavy`, then `unknown`. The last class teaches the network to reject shapes such as background patterns or text. The first three are trigger preset IDs. See the [counts for each label](../README.md#how-the-data-was-split).

### 3. Understand the layers

A convolution moves a small filter across the image. Each filter learns which local patterns matter. ReLU replaces negative values with zero. Max pooling keeps the largest value in each 2 × 2 area. The next block can combine these simpler patterns into larger shapes.

| Step | Output for one example | Trainable values |
| --- | --- | ---: |
| Divide pixels by 255 | 1 channel × 20 rows × 40 columns | 0 |
| 3 × 3 convolution, ReLU, max pooling | 8 × 10 × 20 | 80 |
| 3 × 3 convolution, ReLU, max pooling | 16 × 5 × 10 | 1,168 |
| 3 × 3 convolution, ReLU, max pooling | 24 × 2 × 5 | 3,480 |
| Flatten the maps into a row | 240 | 0 |
| Linear layer | 4 raw scores, called logits | 964 |
| **Total** | | **5,692** |

The app applies **softmax** to turn the four raw scores into values that add up to one. It looks at the highest known preset score. Below 0.80 it returns no match. A high score is a model estimate, so a wrong answer can still have a high score.

## Train on CPU

For the reference run, install the CPU package in the shared environment created above. Skip the install line if the CPU build is already present. This is the default used by the automated checks. The network is small and the same setup works on machines without a dedicated graphics card.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m pip install -r training/games/007_first_light/hud/requirements.txt
& $python -m training.games.007_first_light.hud.train --device cpu
```

Leaving out `--device cpu` selects the same CPU run. It replaces [model.onnx](model.onnx) and [history.json](history.json) in this folder. Run it in a clean working copy if you want to compare changes. The model under `profiles/` stays unchanged. Evaluation, refreshing the gallery and copying a selected model are separate steps.

The recorded Windows x64 environment used Python 3.12.12, PyTorch 2.15.0+cpu, NumPy 2.5.5, OpenCV Headless 5.1.0.95, Pillow 13.0.0 and ONNX 1.23.2. The shared requirements allow version ranges. Use the recorded versions when you need to compare file hashes.

## Train on an NVIDIA GPU

The trainer also supports **CUDA**. Use a second environment so the CUDA version of PyTorch and the CPU reference can coexist. This example uses the [PyTorch 2.10.0 CUDA 13.0 build](https://pytorch.org/get-started/previous-versions/) that was verified on an RTX 5070 Ti. Check `nvidia-smi` and use an NVIDIA driver compatible with the selected build.

### Set up CUDA once

```powershell
nvidia-smi
py -3.12 -m venv build/cnn-cuda
$gpu = "build/cnn-cuda/Scripts/python.exe"
& $gpu -m pip install -r training/requirements.txt pytest
& $gpu -m pip install -r training/games/007_first_light/hud/requirements-cuda.txt
```

### Verify the device and train

If the GPU environment is already installed, start here.

```powershell
$gpu = "build/cnn-cuda/Scripts/python.exe"
& $gpu -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CUDA unavailable')"
& $gpu -m training.games.007_first_light.hud.train --device cuda
& $gpu -m training.games.007_first_light.hud.evaluate --model training/games/007_first_light/experiments/cuda/model.onnx
```

Look for `True` and the name of the GPU. If CUDA is unavailable, the training command stops with an explanation. The selected device is explicit. Omitting `--device cuda` selects the CPU path, even inside a CUDA environment.

The trainer prepares the images and samples on the CPU. The model, training batches, loss calculation, weight updates and validation run on the GPU. After export, the evaluator reads the ONNX file with the same OpenCV code as the app. A CUDA run writes to [experiments/cuda/](../experiments/cuda/). Its [history](../experiments/cuda/history.json) records the GPU name and versions. Use `--write` on the evaluation command to refresh its own `metrics.json` after reviewing the printed results.

**Does this move the game to CUDA?** The command controls offline PyTorch training. DualSenseBridge 0.4.0 uses OpenCV on the CPU for live prediction. An ONNX model trained on the GPU can still run there. This keeps the desktop package independent of PyTorch, CUDA and the player's graphics card. [Compare the saved runs](../experiments/README.md#cpu-and-cuda-results).

## What happens during training

1. [data.py](data.py) reads `csv/samples.csv`, validates the names, labels, splits and hashes, then loads the PGM images. Each pixel becomes a number from 0 to 1.
2. The network starts with seeded weights. The seed is 704 for initialization, 705 for sample selection and 706 for the image changes. Fixing them helps repeat the experiment.
3. Each training round, or **epoch**, draws 257 examples with replacement. A sample's weight is the inverse of the number of examples in its class. This gives rare labels more chances to appear. Some inputs repeat within a round.
4. A **batch** contains up to 32 examples. The trainer moves each shape by up to one pixel horizontally and vertically, pads empty space with black, and multiplies brightness by a factor between 0.85 and 1.00. These changes happen in memory on training examples only.
5. The cross-entropy loss measures how much the predictions disagree with the labels. Backpropagation computes how a change in each weight would affect that loss. AdamW updates the weights with a learning rate of 0.002 and weight decay of 0.01.
6. After each of 60 epochs, the trainer runs the 90 validation images without image changes. It keeps the highest macro F1 and uses lower validation loss to break a tie. The selected CPU model came from epoch 24. [history.json](history.json) records the numbers for every epoch.

### How the export is checked

[export.py](export.py) creates an ONNX graph with opset 13 and IR version 8. The input is one float32 array shaped `[1, 1, 20, 40]`. The output is `[1, 4]`. The input dimensions are batch size, channels, height and width. The reference file is 23,737 bytes.

The exporter checks the graph, writes a temporary file and loads it with OpenCV. On all 90 validation inputs, the raw scores must stay within **0.0001** of PyTorch and every decoded decision must agree. Only a passing export replaces the target file. The largest observed difference was about 0.00000572 on the CPU run and 0.00000954 on the CUDA run.

## Read the results

Use [metrics.json](metrics.json) for exact values, per-class scores, error IDs and checksums. The test set contains **88 selected crops**. The saved model got **84 right (95.45%)**. Macro F1 was **0.851**. F1 combines precision and recall. Macro F1 gives each class equal weight, even if a class has very few examples.

In the table below, each row is the human label. Each column is the app's decision. Read across a row to see where that label went.

| Human label | Pistol | Automatic | Heavy | Unknown |
| --- | ---: | ---: | ---: | ---: |
| Pistol | 31 | 0 | 0 | 0 |
| Automatic | 1 | 4 | 0 | 1 |
| Heavy | 0 | 0 | 1 | 0 |
| Unknown | 1 | 0 | 1 | 48 |

The Automatic row shows why the overall percentage needs context. Only four of six were right. The Heavy row has one example, too little to establish reliability. The test also starts after the extractor has found a shape. It leaves out missed icons, game capture, consecutive-frame timing and driving.

| Inspect the error | Human label | Model decision | Meaning |
| --- | --- | --- | --- |
| [extraigx04-055](../gallery/index.html#extraigx04-055) | Unknown | Heavy | A background shape activated a preset |
| [extraigx09-009](../gallery/index.html#extraigx09-009) | Unknown | Pistol | A second false activation |
| [pp-085](../gallery/index.html#pp-085) | Automatic | Pistol | The wrong preset won |
| [pp-102](../gallery/index.html#pp-102) | Automatic | Unknown | A known input was rejected |

To evaluate a model from a different folder, pass `--model`. The dataset, class order and threshold stay the same. Without `--write`, the command only prints the report.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.games.007_first_light.hud.evaluate --model profiles/007_first_light/model.onnx
& $python -m training.games.007_first_light.hud.evaluate --model training/games/007_first_light/experiments/cuda/model.onnx --write
```

With `--write`, an export named `model.onnx` gets a sibling `metrics.json`. A custom filename such as `trial.onnx` gets `trial.metrics.json`. Avoid writing a report into the app profile. Use the validation split to make design choices and reserve the test split for reporting a selected candidate.

## Install a model

The **training folder** stores the reproducible run. The **game profile** supplies the model used by the app. Copying an ONNX file into the training folder alone has no effect on a running game.

| Location | Purpose |
| --- | --- |
| `training/games/007_first_light/hud/model.onnx` | Selected training export used by evaluation and the gallery |
| `training/games/007_first_light/experiments/cuda/model.onnx` | Separate GPU-trained candidate |
| `profiles/007_first_light/profile.json` and `model.onnx` | Files loaded from source and included in a new app build |
| `profiles/007_first_light/` beside `DualSenseBridge.exe` | External game folder that takes priority over the bundled 007 folder |
| `%APPDATA%\DualSenseBridge\profiles\007firstlight.exe\` | Personal settings and templates, accessible through **Open folder** in the app |

### Try a candidate with a portable copy

Use a separate copy of the portable app in a writable folder. Quit the app from the tray first. Keep a backup of any existing external 007 folder. Match the filename, image size, class order and region in [profile.json](../../../../profiles/007_first_light/profile.json). Its `hud.classifier` must be `cnn`. A standalone `config.json` cannot replace the game profile.

```text
DualSenseBridge.exe
profiles/
  007_first_light/
    profile.json
    model.onnx
```

For example, put the portable copy under `build/portable-test`. Run the following from the repository root. The example creates a **new** override and stops if that folder already exists.

```powershell
$app = "build/portable-test"
$target = Join-Path $app "profiles/007_first_light"
if (-not (Test-Path "$app/DualSenseBridge.exe")) { throw "Choose your portable app folder first." }
if (Test-Path $target) { throw "Back up the existing 007 folder and choose a fresh target." }
New-Item -ItemType Directory -Path $target -Force | Out-Null
Copy-Item -LiteralPath profiles/007_first_light/profile.json -Destination $target
Copy-Item -LiteralPath training/games/007_first_light/experiments/cuda/model.onnx -Destination $target
Get-FileHash "$target/model.onnx"
```

If the portable package already has a 007 folder, move that folder to a backup **outside** its `profiles` tree before running the example. Compare the hash with `model_sha256` in the [candidate report](../experiments/cuda/metrics.json). Restart the test copy and follow [Use the built-in model](#use-the-built-in-model). To roll back, quit it, move the test override out of the profiles tree and restore the previous folder if you had one. With no override, the packaged default loads again.

### Update the version shipped from source

This is a maintainer step. Use it after reviewing a new [training history](history.json), validation decisions and test report. The commands below assume the selected `hud/model.onnx` and `hud/history.json` belong to the same run. If you select a candidate from another folder, bring its matching history with it and record how it was trained. Keep the archived experiment and the previous release available for comparison.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.games.007_first_light.hud.prepare --audit
& $python -m training.games.007_first_light.hud.evaluate
& $python -m training.games.007_first_light.experiments.compare
```

Review those results before changing the profile. The following commands refresh tracked reports, the local gallery and the model in the source profile.

```powershell
& $python -m training.games.007_first_light.hud.evaluate --write
& $python -m training.games.007_first_light.experiments.compare --write
& $python -m training.games.007_first_light.make_gallery
Copy-Item -LiteralPath training/games/007_first_light/hud/model.onnx -Destination profiles/007_first_light/model.onnx
& $python -m pytest -q training tests
```

The tests compare the game model with the training export byte for byte. They also check the region and ordered classes. Update the documented results and preview if they changed. Follow the [desktop build instructions](../../../../README.md) to create a new executable with [scripts/build.bat](../../../../scripts/build.bat). The desktop build uses the app environment. The training environments, screenshots and review sheets stay outside the package.

## Prepare the gallery for GitHub Pages

For a standalone copy, run this from the repository root using the shared Python environment. No PyTorch installation is needed for this step. Choose a directory that does not exist yet.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.games.007_first_light.make_gallery --pages dist/007-gallery
```

This command checks the saved report, verifies the source images and rebuilds the predictions. It places `index.html` and `.nojekyll` at the site root. The output also contains `gallery/` with the scripts and styles, 435 screenshots, 435 PGM files, `csv/samples.csv`, `csv/driving.csv` and `metrics.json`. It leaves out the raw cache, excluded frames, Python code, profiles and model weights. For both games and a shared home page, use the [combined export](../../../README.md#browse-the-model-galleries).

Open `dist/007-gallery/index.html` directly, or preview it with a local server.

```powershell
& $python -m http.server 8000 --bind 127.0.0.1 --directory dist/007-gallery
```

Visit [the local preview](http://127.0.0.1:8000/#pp-085) and press **Ctrl+C** in PowerShell to stop the server. Try **Test → Errors only** and open the PGM and CSV links. To export again, choose a new directory or move your previous export aside.

**Publishing is a separate action.** Check that you can redistribute the third-party screenshots before sharing them publicly. To use GitHub Pages, place the **contents** of this folder in the chosen publishing source or upload the folder as a Pages artifact. Keep `index.html` at the top level and preserve the relative folders. A project site can then link directly to an example with `#pp-085`. See [GitHub's site setup](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site) and [publishing source options](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Generating a local folder does not publish or upload files.

## File map

Use the links below when you want to inspect or change a specific step.

### Data and training

| File or folder | What it does |
| --- | --- |
| [`__init__.py`](__init__.py) | Marks this directory as a Python package for the `python -m` commands. |
| [config.json](config.json) | Defines the search rectangle and the three ordered preset names and IDs. The rejection output is added in code. |
| [csv/](csv/README.md) | `samples.csv` connects labels to images. `inventory.csv` covers every screened source. `sources.csv` holds page totals. `excluded.csv` explains review decisions. |
| [screenshots/](screenshots/) | The 435 accepted, full-size source frames. Look up a frame by its sample ID. |
| [images/](images/) | The 435 text PGM grids read by the trainer and evaluator. |
| [review/](review/) | The 30 originals excluded as near duplicates or unclear cases. They stay out of training. |
| `raw/` | Optional local cache of 1,550 frames without a candidate. Only full collection and extraction replays need these files. |
| [data.py](data.py) | Reads the configuration and sample table. Checks filenames, checksums, dimensions, duplicate records and separation of publishers. |
| [prepare.py](prepare.py) | Finds one shape, writes a new PGM or checks every original against its saved input. |
| [train.py](train.py) | Defines the CNN, prepares batches, trains on the chosen device and keeps the best validation epoch. |
| [export.py](export.py) | Converts supported layers to ONNX and compares scores and decisions with OpenCV before saving. Called by the trainer. |
| [Shared graph builder](../../../onnx_graph.py) | Defines the ONNX layers used by the icon trainer and preserves the input name and shape expected by the app. |
| [requirements.txt](requirements.txt) | CPU build of PyTorch for the reference run. |
| [requirements-cuda.txt](requirements-cuda.txt) | Alternative PyTorch build for NVIDIA CUDA training in a separate environment. |

### Outputs, evaluation and browser files

| File | What it does |
| --- | --- |
| [model.onnx](model.onnx) | The selected CPU-trained graph and weights. The app loads its own copy under `profiles/`. |
| [history.json](history.json) | Records training settings, epoch losses, validation scores, selected epoch, export error and model hash. |
| [evaluate.py](evaluate.py) | Classifies the saved grids through OpenCV and summarizes each split. Use `--model` for another file. |
| [metrics.json](metrics.json) | Stores the results and hashes of the model, sample CSV and configuration. |
| [make_gallery.py](../make_gallery.py) | Refreshes stored predictions or builds the separate static site. |
| [gallery/index.html](../gallery/index.html) | The page to open in a browser. |
| [gallery/style.css](../gallery/style.css) | Layout, colors and responsive styles for desktop and mobile screens. |
| [gallery/gallery.js](../gallery/gallery.js) | Filters frames, draws the PGM pixels, shows the crop and handles navigation. |
| [gallery/records.js](../gallery/records.js) | Generated sample data, exact grayscale pixels and saved model decisions. Regenerate it with `make_gallery`. |
| [gallery/preview.png](../gallery/preview.png) | A browser screenshot for these guides. Refresh it separately when the layout or featured example changes. |

### Checks and related code

| File | What it checks or controls |
| --- | --- |
| [test_data.py](test_data.py) | Checks source integrity, split separation, paths, input reproduction and difficult crops. |
| [test_training.py](test_training.py) | Tests training, device selection, export agreement, evaluation and the model in the game profile. |
| [test_artifacts.py](test_artifacts.py) | Checks the experimental records and offline source parsing. |
| [test_gallery.py](../test_gallery.py) | Checks the HUD inputs, chase decisions and static site contents. |
| [src/detection/hud_cnn.py](../../../../src/detection/hud_cnn.py) | Shared crop selection, scaling, OpenCV inference and the 0.80 decision rule. |
| [src/detection/dynamic.py](../../../../src/detection/dynamic.py) | Applies saved templates, chooses the detector and tracks matches across frames. |
| [src/games/bridge_profiles.py](../../../../src/games/bridge_profiles.py) | Finds installed game profiles and overrides next to the executable. |
| [experiments/](../experiments/README.md) | Keeps the data collection tools, review sheets and alternative models outside this folder. |

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `No module named training` | Open PowerShell in the repository root and use `-m` with the full module name. |
| `No module named torch` | Install the selected PyTorch requirements with the same executable you use for training. You can run the gallery and OpenCV evaluation without it. |
| `CUDA is unavailable` | Verify `nvidia-smi`, the Python path, `torch.version.cuda` and `torch.cuda.is_available()`. A version ending in `+cpu` is the CPU package. |
| `No single HUD component in this frame` | Use a full, uncropped game screenshot with a clear lower-right icon. A missing or ambiguous shape is rejected before classification. |
| `FileExistsError` while preparing an image or a site | Choose a new output file or directory. Existing data is protected. |
| A checksum, export or comparison check fails | Keep the image, manifest, model, history and reports from the same run. Inspect the first mismatch before regenerating anything. |
| The gallery shows a blank frame | Keep the relative folders together, extract the ZIP first and allow local JavaScript. Rebuild the static export if it is incomplete. |
| No change while playing | Confirm the game executable, Xbox mode, automatic switching and a visible icon. Two items can map to the same preset. A personal region bypasses the CNN. |
| A new model seems to have no effect | Check the profile location, close the tray process and restart. A saved personal template can still win the match. |
