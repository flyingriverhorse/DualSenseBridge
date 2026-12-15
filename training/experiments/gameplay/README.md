# Test visual detection with saved gameplay

These experiments use two games and the same desktop image readers. Everything runs locally. No game, controller, screen capture or network connection is needed to evaluate the saved frames.

| Game | Screenshots | Training | Validation | Test |
| --- | ---: | ---: | ---: | ---: |
| [Metro Exodus](../metro_exodus/README.md) | 410 | 127 | 71 | 212 |
| [Red Dead Redemption 2](../red_dead_redemption_2/README.md) | 294 | 171 | 51 | 72 |

## How we collected the data

1. Look for actual gameplay in public walkthroughs, interface galleries and video previews. Save the source page, direct image URL and SHA-256 digest of the original. The URL for each image is in the corresponding game's `csv/frames.csv`.
2. Review contact sheets, then zoom into the menu and prompt regions. Exclude page artwork, logos, portraits of article authors, unrelated games and cropped diagrams. A few guides mark points of interest or use publisher watermarks. Keep those markings visible.
3. Label three separate questions for each screenshot. Is a map being held? Is the selection overlay open? Which interaction prompt is visible? A single image can show both the menu and a prompt.
4. Keep each article together. Reserve entire publishers for testing within each game. Check original hashes, visually similar scenes, grayscale correlation and low-frequency image hashes across splits. Discard near copies before training. Two publications can still show the same scripted location or in-game drawing.
5. Keep the whole frame in proportion. Remove only the two explicitly recorded pairs of video preview bars. Downscale to at most 768 pixels wide using Lanczos, then encode an optimized JPEG at quality 88. This is the image used for every experiment. No generated game scenes are included.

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
| `split` | `train` fits weights. `validation` is used for model selection. `test` is held back for evaluation. |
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
