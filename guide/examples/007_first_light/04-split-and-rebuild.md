# 4. Split and rebuild the data

[Guide](README.md) · [Previous · Prepare images](03-prepare-images.md) · [Next · Train and export](05-train-and-export.md)

The network needs examples to learn from and a separate way to check whether it learned a useful pattern. We give each input one job before training starts.

## Decide which examples belong together

Imagine a recording with ten consecutive frames of the same icon. If nine go into training and one goes into the test set, the network can score well on a near copy of an image it has already seen. This is **data leakage**. The test stops representing a genuinely new source.

This project keeps each publisher in one split. With your own recordings, keep a session and its neighboring frames together. If the same clip appears on several pages, keep that shared source together as well.

| Split | Who contributes | Count | What the program can use it for |
| --- | --- | ---: | --- |
| `train` | QuestDuo | 257 | Adjust model weights |
| `validation` | Gamer Social Club, Raider King, The Review Geek | 90 | Pick an epoch, compare approaches and check the exported model |
| `test` | PowerPyx, Into Indie Games, All Things How, Interface In Game | 88 | Estimate how the fixed choice performs on other sources |

The trainer takes each row's saved `split` value. Changing the training seed will change the sampling order within training. It will leave validation and test membership alone.

## Make the split yourself

This exercise recreates the recorded split. Read only the page address and publisher from [sources.csv](../../../training/games/007_first_light/cnn/csv/sources.csv). Assign a role once per publisher, then apply it to every page in that group. The resulting `page-plan.csv` has one row for each of the 49 pages.

```powershell
$assignments = @{
    "questduo.com"       = "train"
    "gamersocialclub.ca" = "validation"
    "raiderking.com"     = "validation"
    "thereviewgeek.com"  = "validation"
    "powerpyx.com"       = "test"
    "intoindiegames.com" = "test"
    "allthings.how"      = "test"
    "interfaceingame.com" = "test"
}
$plan = foreach ($page in (Import-Csv "$cnn/csv/sources.csv")) {
    if (-not $assignments.ContainsKey($page.group)) { throw "Unassigned publisher" }
    [pscustomobject]@{
        page = $page.page
        group = $page.group
        split = $assignments[$page.group]
    }
}
$plan | Export-Csv "$lab/page-plan.csv" -NoTypeInformation -Encoding UTF8
$plan | Select-Object group, split -Unique | Sort-Object split, group | Format-Table -AutoSize
```

Expect eight publishers, each listed once. For example, `questduo.com` is always in `train`. That explains why `qd03-106` is a training example. Changing an entry in the mapping moves every page from that publisher. Keep these eight assignments for the reference exercise. A deliberate change will fail the reference comparison later in this chapter.

### How to choose a split for new data

1. List your independent publishers or sessions, then count the examples per label in each group.
2. Reserve groups for the test set before comparing models. Pick different groups for validation. Assign the remainder to training.
3. Check that training contains every output class, including `unknown`. Collect more sources if a rare class appears in only one session. Aim for enough examples in validation and test to judge each class.
4. Remove duplicate originals and near-identical prepared grids across all three sets. Keep the removed IDs and reasons. A repeated icon can survive publisher grouping alone.
5. Freeze the assignment in the source table. Apply random shifts or brightness changes only to training images, after splitting.

The 007 data has just **one Heavy example in validation and one in test**. This weak point is visible before training. More independent examples would make those results easier to interpret.

## Build the training table from three inputs

| Input | What it supplies |
| --- | --- |
| `$lab/labels.csv` from [step 2](02-gather-and-label.md) | Human label and intended PGM filename |
| [inventory.csv](../../../training/games/007_first_light/cnn/csv/inventory.csv) | Original filename, source links, checksum and review decision |
| `$lab/page-plan.csv` | Publisher and the split you assigned to each guide page |

For `qd03-106.pgm`, remove the extension to get `qd03-106`. Look up the matching [original frame](../../../training/games/007_first_light/cnn/screenshots/qd03-106.jpg). Then look up its article in the source table. The image processing code calculates the crop and PGM values again.

```mermaid
flowchart TD
    A["labels.csv · name and human label"] --> D["Match by frame ID"]
    B["inventory.csv · accepted originals"] --> D
    D --> E["Find the publisher and split"]
    C["page-plan.csv · publisher and split"] --> E
    D --> F["Check the screenshot and extract one shape"]
    F --> G["Save the 40 × 20 PGM"]
    G --> H["Write one row in samples.csv"]
    E --> H
    H --> I["Audit 435 original and PGM pairs"]
```

### Rebuild all 435 inputs

Run this block once in a **fresh practice folder** after the label worksheet exists. Copy the whole block, including the first and last PowerShell lines. It reads the original images in place and writes only to `$lab/cnn/images/` and `$lab/cnn/csv/`. It refuses to overwrite an existing PGM or sample table.

The code uses `import_module` because `007_first_light` starts with digits. The final comparison reads the original training table only after the new rows have been generated.

```powershell
@'
import csv
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import sys
from PIL import Image

data = import_module("training.games.007_first_light.cnn.data")
prepare = import_module("training.games.007_first_light.cnn.prepare")
source = data.ROOT
lab = Path(sys.argv[1])
out = lab / "cnn"
hud, classes = data.configuration(out)

def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

pages = {r["page"]: r for r in rows(lab / "page-plan.csv")}
frames = {Path(r["file"]).stem: r for r in rows(source / "csv/inventory.csv")
          if r["decision"] == "kept"}
fields = "name label split group page url source_sha256 pgm_sha256 x y width height threshold".split()
with (out / "csv/samples.csv").open("x", encoding="utf-8", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for review in rows(lab / "labels.csv"):
        name = review["name"]
        frame = frames[Path(name).stem]
        page = pages[frame["page"]]
        path = source / "screenshots" / frame["file"]
        if name != path.stem + ".pgm" or review["label"] not in classes:
            raise ValueError(name)
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != frame["sha256"]:
            raise ValueError(f"Changed original: {path.name}")
        with Image.open(path) as image:
            item = prepare.extract(image, hud["region"])
        if item is None:
            raise ValueError(f"Review this frame again: {path.name}")
        grid = prepare.icon_grid(item.mask)
        pgm = prepare.encode(grid)
        with (out / "images" / name).open("xb") as target:
            target.write(pgm)
        height, width = item.mask.shape
        writer.writerow(dict(
            name=name, label=review["label"], split=page["split"], group=page["group"],
            page=frame["page"], url=frame["url"], source_sha256=digest,
            pgm_sha256=sha256(pgm).hexdigest(), x=item.x, y=item.y,
            width=width, height=height, threshold=item.threshold
        ))

rebuilt = data.read_records(out)
if rebuilt != data.read_records(source):
    raise ValueError("The rebuilt records differ from the reference")
print(len(rebuilt), "records match the reference")
'@ | & $python - $lab
if ($LASTEXITCODE) { throw "Stop and check the first failed record." }
```

Expected output is `435 records match the reference`. The loop gives you one PGM and one CSV row per accepted screenshot. It reconstructs the recorded dataset using the existing human labels and source assignments. It does not infer a label from the model's answer.

### Read a row

| Fields in `samples.csv` | Meaning |
| --- | --- |
| `name`, `label` | Local PGM filename and the correct answer |
| `group`, `split` | Publisher and the role of this example |
| `page`, `url` | Page showing the image and the direct source file |
| `source_sha256`, `pgm_sha256` | Checksums of the original bytes and the newly encoded PGM |
| `x`, `y`, `width`, `height` | Top-left position and size of the selected shape in the original screenshot |
| `threshold` | The minimum brightness level that produced one suitable shape |

The [CSV reference](../../../training/games/007_first_light/cnn/csv/README.md) describes the inventory and exclusion fields too. In the network, only the prepared image pixels become the input. The label is the expected answer. The source URL, split, publisher and coordinates help us prepare and check the data.

## Audit before training

[read_records](../../../training/games/007_first_light/cnn/data.py) checks valid labels, local filenames, checksums, unique inputs and the separation between groups. [prepare.audit](../../../training/games/007_first_light/cnn/prepare.py) repeats the extraction and compares full-frame coordinates, threshold, pixels and encoded bytes.

The following command reads the new practice table with the original screenshots as its source directory.

```powershell
Push-Location $lab
try {
    & $python -m cnn.prepare "$cnn/screenshots" --audit
    if ($LASTEXITCODE) { throw "Input audit failed" }
} finally {
    Pop-Location
}
Import-Csv "$lab/cnn/csv/samples.csv" | Group-Object split, label | Format-Table Name, Count -AutoSize
```

Look for `Verified 435 sources and inputs.` Compare the printed groups with this table.

| Label | Training | Validation | Test | Total |
| --- | ---: | ---: | ---: | ---: |
| `gun_semi` | 129 | 53 | 31 | 213 |
| `gun_auto` | 48 | 9 | 6 | 63 |
| `gun_heavy` | 7 | 1 | 1 | 9 |
| `unknown` | 73 | 27 | 50 | 150 |
| **Total** | **257** | **90** | **88** | **435** |

### If the audit stops

- **Duplicate frame or grid** means a filename, source URL, original hash or PGM hash already appeared. Review the pair before accepting either copy.
- **Group crosses splits** means the same publisher or page received two different roles. Fix the source assignment as a group.
- **Missing training class** means the trainer cannot learn one of the outputs. Check the labels and source coverage before training.
- **Changed original or component** means the source bytes or extraction result differ. Inspect the first named frame and its recorded crop.
- **File already exists** usually means you repeated the rebuild. For another attempt, create a fresh practice folder with step 1 and repeat the worksheet in step 2.

For the original review, [curate.py](../../../training/games/007_first_light/experiments/extraction/curate.py) compared each grid with earlier accepted grids. It averaged the absolute pixel differences and divided by 255. A value of 0.006 or less marked a near duplicate. That review removed 27 inputs. The rebuild starts with the accepted list, so it leaves those decisions intact.

**Checkpoint.** The practice folder now holds its own `cnn/csv/samples.csv` and 435 files in `cnn/images/`. Training can use these files directly, without opening the full screenshots.

[Next · Train and export →](05-train-and-export.md)
