# Test visual detection with saved gameplay

These experiments use two games and the same desktop image readers. Everything runs locally. No game, controller, screen capture or network connection is needed to evaluate the saved frames.

Open [Frame review](gallery/index.html) from your local checkout. The gallery reads the saved results. You can compare the first and revised runs without installing anything. Use the arrow keys to browse. The source link is the only link that needs a network connection.

1. Try [this RDR2 wheel](gallery/index.html#red_dead_redemption_2/menu/rmenu04-001.jpg). The **Menu** result is **Open**. The map check says **No map**. Both observations are correct. A menu pauses changes and the highlighted slot never chooses an effect.
2. Select **Held map** to see its crop on the same frame. The raw `unknown` label means the tested item was absent or the confidence was too low. It tells you nothing about other held items. Try [a positive map example](gallery/index.html#metro_exodus/equipment/mvt04-001.jpg).
3. Use **HUD prompt** in Metro for the separate book or bag prompt. The source preview shows the crop before resizing. The size above the preview is the RGB input passed to the network.
4. Choose **Original errors**, **Revised errors** or **Changed predictions** to inspect mistakes. Only held-out frames have recorded scores. Training and validation frames show reviewed labels. **Frame link** bookmarks the current game, frame and task.

[gallery.py](gallery.py) joins the labels, model settings and both prediction tables. Rebuild the local index with `python -m training.experiments.gameplay.gallery` after changing those files. Append `--check` to verify the index without modifying it.

| Game | Screenshots | Training | Validation | Test |
| --- | ---: | ---: | ---: | ---: |
| [Metro Exodus](../metro_exodus/README.md) | 410 | 127 | 71 | 212 |
| [Red Dead Redemption 2](../red_dead_redemption_2/README.md) | 294 | 171 | 51 | 72 |

After investigating the first test results we reserved **139 more images** for a fresh comparison. These files are listed separately in [Metro's confirmation table](../metro_exodus/csv/confirmation.csv) and [RDR2's confirmation table](../red_dead_redemption_2/csv/confirmation.csv). Neither trainer reads these tables. Together the original and additional sets contain 843 unique JPEGs.

The second set has 64 screenshots from EtalonGame and 75 public in-game video previews from different video pages than the original test. We removed the standard top and bottom padding on those previews. Some scenes include guide markers, small map insets or creator watermarks. Repeated images from the same article or video are correlated. Interpret each test as a small sample of conditions.

The [additional RDR2 wheel study](../red_dead_redemption_2/README.md#more-wheel-examples) has its own table of 178 images. The data audit includes all 1,021 images. The two training commands below continue to use only the original 704-image table for their splits.

## How we collected the data

1. Look for actual gameplay in public walkthroughs, interface galleries and video previews. Save the source page, direct image URL and SHA-256 digest of the original. The URL for each image is in the corresponding game's `csv/frames.csv`.
2. Review contact sheets, then zoom into the menu and prompt regions. Exclude page artwork, logos, portraits of article authors, unrelated games and cropped diagrams. A few guides mark points of interest or use publisher watermarks. Keep those markings visible.
3. Label three separate questions for each screenshot. Is a map being held? Is the selection overlay open? Which interaction prompt is visible? A single image can show both the menu and a prompt.
4. Keep each article together. Reserve entire publishers for testing within each game. Check original hashes, visually similar scenes, grayscale correlation and low-frequency image hashes across splits. Discard near copies before training. Two publications can still show the same scripted location or in-game drawing.
5. Keep the whole frame in proportion. Remove only the explicitly recorded video preview bars. Downscale to at most 768 pixels wide using Lanczos, then encode an optimized JPEG at quality 88. This is the image used for every experiment. No generated game scenes are included.

## Recheck the images

Set up the [training environment](../../README.md#check-the-saved-models), then run these commands from the repository root.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.experiments.gameplay.data
& $python -m pytest -q training/experiments/gameplay/test_data.py
```

[data.py](data.py) reads both manifests. It checks every saved JPEG against its checksum and rejects a repeated source URL, original hash, image hash or near duplicate. The similarity check compares 64 low-frequency DCT coefficients. Images with at most six differing bits need review. The audit also checks split boundaries and label vocabularies. [test_data.py](test_data.py) exercises these checks and verifies that the crop keeps its aspect ratio.

## Read the CSV

| Column | Meaning |
| --- | --- |
| `file` | File in the game's `images/` directory. The prefix refers to the source, the suffix is the image index on that page. |
| `split` | `train` fits weights. `validation` is used for model selection. `test` and the later `confirmation` set are reserved for evaluation. |
| `equipment` | `map` when the character is visibly inspecting the handheld map. Full-screen navigation, other objects, overlays and uncertain states are `unknown`. |
| `hud` | A visible `book` or `bag` prompt in Metro. All other prompts and all RDR2 frames use `unknown`. |
| `menu` | `open` for the specific choice overlay in that game. The rest are `closed`, including unrelated inventory screens. |
| `page` and `image_url` | Original publication and image attribution. A CDN may have a different host. |
| `original_sha256` and `sha256` | SHA-256 for the downloaded file and the actual training JPEG respectively. |
| `trim` | Pixels removed from **each** of the top and bottom before resizing. Zero for regular screenshots. |

## Reproduce the JPEG conversion

The checked-in JPEGs are enough to run training. If you have the original downloads, put them in a local directory with the same base names and a `.bin` extension. For instance, save the bytes from the URL for `ppmv-063.jpg` as `ppmv-063.bin`. The recorded conversion used Pillow 13.0.0. Run the following in a fresh output folder.

```powershell
& $python -m training.experiments.gameplay.data --originals build/originals --output build/rebuilt
```

This optional command checks both hashes and stops if a source changed or a different JPEG encoder produced different bytes. It never writes over the saved dataset.

The images come from third parties. Their rights remain with their respective owners. The project code license does not grant redistribution rights for these images. Review the linked sources before publishing a dataset or gallery.

## Train and select models

Use the CPU or CUDA [PyTorch environment](../../README.md#choose-a-training-device). A normal replay requires only the packages in [training/requirements.txt](../../requirements.txt).

```powershell
# CPU example
build/cnn/Scripts/python.exe -m training.experiments.gameplay.train --device cpu --output build/lab-cpu

# GPU example, with the separate CUDA environment
build/cnn-cuda/Scripts/python.exe -m training.experiments.gameplay.train --device cuda --output build/lab-cuda
```

Choose a new output directory for each run. To limit the run to one game, add `--game metro_exodus` or `--game red_dead_redemption_2`. The recorded run used PyTorch 2.10.0+cu130 on an NVIDIA GeForce RTX 5070 Ti, 60 epochs and seed 704. CPU runs and other library versions can select different weights.

```mermaid
flowchart LR
    A[Reviewed screenshot] --> B[Game-specific RGB crop]
    B --> C[Train on independent task labels]
    C --> D[Compare checkpoints on validation]
    D --> E[Export ONNX and verify in OpenCV]
    E --> F[Evaluate on held-out publishers]
```

1. [tasks.py](tasks.py) defines the region, width, height and label order for each question. All paths use the [desktop RGB conversion](../../../src/detection/scene_cnn.py). Each input has three channels in the range 0 to 1. This keeps the surroundings visible, so a separate PGM conversion is unnecessary.
2. [train.py](train.py) builds three 3 × 3 convolution blocks with ReLU and max pooling. A linear layer uses both appearance and position. Each training epoch samples four times the original training count with replacement. Rare classes get higher sampling probability. The batch limit is 48. Small translations, zoom and brightness changes simulate camera and display differences. No augmented image becomes a new independent screenshot.
3. AdamW uses a learning rate of 0.002. For each candidate, the checkpoint with the lowest average validation loss across classes wins. [onnx_graph.py](../../onnx_graph.py) exports a single-image graph. The trainer checks OpenCV against PyTorch on each original validation crop. It rejects a changed decision or a logit difference greater than 0.0001.
4. [selection.py](selection.py) compares RGB, directional edges and a hybrid of both. The edge filters compare neighboring pixels in four directions. The hybrid also keeps color and varies gamma during training. Map tasks try the hybrid at a second size. All these filters are stored in the ONNX graph.
5. The comparison tries six confidence thresholds. Original validation frames receive half the weight. A darkened copy, brightened copy and half-size JPEG share the other half. Errors are averaged within each class. An error on the fallback class counts twice, to reduce unwanted changes. The first minimum wins a tie. The test split is excluded from fitting, checkpoint choice and threshold selection.

## Read the training output

Each game's `models/` directory contains the selected `equipment.onnx` and `menu.onnx`. Metro also has `hud.onnx` for reading interaction prompts. The file names describe three separate questions. Only a confirmed **held map** can ask for an effect.

- `training.json` records the chosen model settings, output order, validation counts, SHA-256, software versions and maximum difference between runtimes.
- `csv/selection.csv` lists every comparison, including the runs that lost. Lower cost is better.
- `csv/equipment.csv`, `csv/menu.csv` and Metro's `csv/hud.csv` show training and validation losses by epoch for the selected variants.
- [test_train.py](test_train.py) trains a small CPU example and checks that a reserved file can stay unreadable throughout fitting and selection.

For a new game, start with the [first-person training guide](../../../guide/first-person.md). The experiment here focuses on two narrow visual states and is kept out of the bundled game list.

## Replay without opening the game

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.experiments.gameplay.replay --check

# To evaluate your own run and keep a fresh report
& $python -m training.experiments.gameplay.replay --models build/lab-cuda --output build/lab-results
```

[replay.py](replay.py) loads each experimental `models/profile.json` through the [desktop manager](../../../src/detection/manager.py). It uses the placeholder name `offline.exe` and an empty temporary directory for preferences. The files are never installed. The prompt classifier is measured independently and cannot trigger an effect.

- **Single frames.** Score each task separately and compare the menu classifier with the default centered geometry check and a fixed outline from one training frame. The reference rectangles and thresholds were chosen on development images. Each row of `evaluation/csv/predictions.csv` has the label, prediction and score. CNN scores refer to the most likely non-fallback class. A score below the threshold still returns the fallback.
- **Combined decision.** Reset the manager, then supply the same saved frame twice for confirmation. The `runtime` measure counts one decision per independent screenshot. The detector holds back the map while it thinks a menu is open.
- **Timing.** For every real open test menu, run ten observations using an ordinary scene, the menu and a held map. The trace checks entering the menu, waiting for two closed frames, confirming the new item, keeping it during the next menu and returning to the base profile after the grace period. See `evaluation/csv/sequences.csv`. The order and timestamps are constructed. They do not measure capture latency, live frame rate or hardware behavior.

[Replay tests](test_replay.py) check the actual loaders and timing fixtures. The `--check` option verifies the recorded counts, including known failures. A matching report does not mean every prediction was correct.

## Second experiment with shifted overlays

The first evaluation exposed problems with the framing of the Metro prompt, sparse settings screens and a small RDR2 wheel. This motivated a second training run. Keep both versions when comparing results. **The first test set informed this change.** Treat a second pass over that set as a regression check. The additional 139 images give a separate check from previously unused pages.

- `--layout-jitter` keeps the same train and validation files, seed, classes and regions. The two exported map models were byte-identical across the two runs.
- For menu and prompt tasks, the second run varies position by up to 10% horizontally, 12% vertically for menus and 20% vertically for prompts. It varies scale, softens some views through downsampling and includes blank panels and thin lines as synthetic negatives. They are never counted as screenshots.
- Selection also checks four shifted versions of each validation crop. The original still carries half the weight. The other half is divided among the seven variations. `shift_errors` counts errors across the four shifted views.
- For each game, `layout_jitter/models/` contains the revised exports and profile. `layout_jitter/evaluation/` is the first test repeated with those weights. `confirmation/` and `layout_jitter/confirmation/` are the two versions on the 139 fresh frames.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.experiments.gameplay.replay --layout-jitter --check
& $python -m training.experiments.gameplay.replay --confirmation --check
& $python -m training.experiments.gameplay.replay --layout-jitter --confirmation --check

# Optional GPU reproduction in a new folder
build/cnn-cuda/Scripts/python.exe -m training.experiments.gameplay.train --layout-jitter --device cuda --output build/lab-shifts
& $python -m training.experiments.gameplay.replay --models build/lab-shifts --confirmation
```

| Observation on fresh frames | First run | Shifted training | What to look for |
| --- | ---: | ---: | --- |
| Metro held map | 84/85 | 84/85 | 9 true maps, one false activation |
| Metro menu | 78/85 | 85/85 | One open selector and 84 other views |
| Metro HUD | 85/85 | 84/85 | 11 books, no bag prompts, one new false activation |
| RDR2 held map | 53/54 | 53/54 | One true map, one catalogue mistaken for a map |
| RDR2 menu | 53/54 | 53/54 | Two open wheels, one other inventory screen incorrectly paused |

The revised timing fixtures matched all 30 steps on the fresh set. Only three of the new images show an open choice menu. The remaining uncertainty is high. More full-length recordings at different aspect ratios and UI scales are needed before enabling these profiles for players.
