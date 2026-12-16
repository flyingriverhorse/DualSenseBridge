# 2. Gather and label images

[Guide](README.md) · [Previous · Setup](01-setup.md) · [Next · Prepare images](03-prepare-images.md)

The training examples come from real gameplay screenshots. A screenshot is the original evidence. A label records a human decision about the feedback the app should select. A small grayscale image will become the model input in the next chapter.

## Trace a real source

The project screened **2,015 unique frames** from 49 pages by eight publishers. The accepted originals include 371 JPGs, 42 WebPs and 22 PNGs. For this exercise, use the copies already in [screenshots/](../../../training/games/007_first_light/hud/screenshots/).

Run this from the repository root after [setup](01-setup.md).

```powershell
$inventory = Import-Csv "$cnn/csv/inventory.csv"
$inventory | Group-Object decision | Format-Table Name, Count -AutoSize
$frame = $inventory | Where-Object file -eq "qd03-106.jpg"
$frame | Format-List
(Get-FileHash "$cnn/screenshots/qd03-106.jpg" -Algorithm SHA256).Hash -eq $frame.sha256
```

The last line should print `True`. A SHA-256 checksum lets us check whether a file has exactly the same bytes as the recorded original. Renaming a file preserves the checksum. Resaving it as another JPEG can change it.

The example belongs to [QuestDuo's chapter 3 guide](https://questduo.com/007-first-light/chapter-3-all-the-time-in-the-world-walkthrough/). The `page` field identifies the article and `url` points to the image. Keep both. A publisher may move a file or change its size.

| Decision in [inventory.csv](../../../training/games/007_first_light/hud/csv/inventory.csv) | Frames | What happened |
| --- | ---: | --- |
| `no_candidate` | 1,550 | The search found no single usable shape. These frames stay in an optional local cache. |
| `ambiguous` | 3 | A shape was available, but a reviewer could not confidently label it. |
| `similar_grid` | 27 | A previously accepted input looked almost identical after resizing. |
| `kept` | 435 | A reviewed frame has a label, a source and a matching input. |

The initial selection produced 465 candidates. The 30 exclusions remain in [review/](../../../training/games/007_first_light/hud/review/). The [exclusion table](../../../training/games/007_first_light/hud/csv/excluded.csv) records the reasons. For example, `qd05-041` closely resembled `qd05-040.pgm`.

## How to gather images for another run

1. **Decide what the app should recognize.** For this model, the unit of interest is the active HUD icon. Work with full game frames where the location of that icon is known.
2. **Choose sources you can use.** Capture gameplay you have permission to use or review images with clear provenance. Keep variations in brightness, resolution, scenes and HUD backgrounds. Collect negative examples too.
3. **Keep the original file.** Give it a stable ID such as `session03-014`. Use lowercase letters, digits, underscores or hyphens. Preserve the extension. Keep full, unreviewed frames separate from the accepted images.
4. **Record where each frame came from.** Save the source ID, width, height, checksum, publisher or recording session, page and image link where available. Group related frames before assigning splits. Adjacent video frames belong together.
5. **Remove repeats.** Start by comparing the original file checksums. After preparing inputs, check for nearly identical grids too. Different backgrounds can contain the very same icon.
6. **Review the source and crop together.** Write down the intended preset before inspecting any model prediction. Set uncertain examples aside for a second review.

The original collection looked for landscape images at least 500 pixels wide, with aspect ratios between 1.42 and 2.65. These were collection choices for this dataset. [prepare.py](../../../training/games/007_first_light/hud/prepare.py) looks for one usable shape in the configured region.

**Private captures.** You can prepare a local screenshot directly in [step 3](03-prepare-images.md). The current [record loader](../../../training/games/007_first_light/hud/data.py) requires a valid HTTPS address for both `page` and `url`. A private file path will fail that check. Keep private captures local. To train on a private collection, use a separate dataset design with recording IDs and local paths, and adjust the loader, source audit and gallery links together. Do not invent source URLs.

### How the included collection tools help

- [cnn_plus.py](../../../training/games/007_first_light/experiments/collection/cnn_plus.py) reads a locally saved HTML guide, applies the site-specific filters and prints possible image links. You still decide which images to keep.
- [cnn_collect.py](../../../training/games/007_first_light/experiments/collection/cnn_collect.py) verifies the files listed in the inventory. The default check is offline. The optional `--restore-raw` flag makes network requests for missing raw frames.
- [curate.py](../../../training/games/007_first_light/experiments/extraction/curate.py) reproduces the duplicate decisions after human review. It processes the selected shapes in split order.

Try link discovery offline. This exercise builds a tiny HTML page with the real image URL you looked up at the start of this chapter. The script should print the QuestDuo URL ending in `The-Airfield5-1024x576.jpg`.

```powershell
$html = '<img src="' + $frame.url + '">'
Set-Content -LiteralPath "$lab/example.html" -Value $html -Encoding UTF8
& $python -m training.games.007_first_light.experiments.collection.cnn_plus "$lab/example.html"
```

With an actual saved guide, pass its local HTML path to the same command. Review the links and keep the original files you are allowed to use. The tool lists candidates without downloading them or assigning labels.

To check the accepted and excluded images included in Git, run the following command. Expect `Verified 465 original frames.`

```powershell
& $python -m training.games.007_first_light.experiments.collection.cnn_collect
```

The [collection and review guide](../../../training/games/007_first_light/experiments/README.md#collect-and-check-the-sources) lists the optional commands for saved HTML, full screening and restoring the cache. None of those optional steps are needed for training on the included examples.

## Give each input one label

The three preset IDs come from [config.json](../../../training/games/007_first_light/hud/config.json). The loader adds a fourth choice for rejection. The label describes which feedback group the app should choose.

| Label | Meaning in the app | Reviewed inputs |
| --- | --- | ---: |
| `gun_semi` | Pistol preset | 213 |
| `gun_auto` | Automatic preset | 63 |
| `gun_heavy` | Heavy preset | 9 |
| `unknown` | No preset should activate | 150 |

**Unknown is a deliberate label.** A clear shape caused by irrelevant text or a background pattern can teach the network to reject it. A missing shape cannot be fed to the network. A reviewer who is unsure should flag the sample as ambiguous for review.

Try the distinction in the local gallery. Compare [qd03-106](../../../training/games/007_first_light/hud/gallery/index.html#qd03-106), an accepted preset example, with [qd00-021](../../../training/games/007_first_light/hud/gallery/index.html#qd00-021), an accepted rejection example. The gallery requires the local HTML file and its neighboring folders.

## Save a two-column worksheet

This tutorial reuses the recorded human decisions. Keep just the filenames and labels. The remaining fields in the training table will be reconstructed independently from the original screenshots, source inventory and publisher assignments.

```powershell
Import-Csv "$cnn/csv/samples.csv" |
    Select-Object name, label |
    Export-Csv "$lab/labels.csv" -NoTypeInformation -Encoding UTF8
Import-Csv "$lab/labels.csv" | Group-Object label | Format-Table Name, Count -AutoSize
```

The worksheet lives at `$lab/labels.csv`. Its two columns are `name` and `label`. The example row reads `qd03-106.pgm,gun_auto`. The filename describes the input we are about to make. Keep the row order if you want to reproduce the original run with the same random seed.

**Checkpoint.** The four label counts add up to 435. None of the 30 rejected candidates appear in the worksheet. The next step uses one full screenshot to explain where the 800 input values come from.

[Next · Turn a screenshot into a PGM →](03-prepare-images.md)
