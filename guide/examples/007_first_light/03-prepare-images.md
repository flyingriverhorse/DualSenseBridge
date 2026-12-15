# 3. Turn a screenshot into a PGM

[Guide](README.md) · [Previous · Gather and label](02-gather-and-label.md) · [Next · Split and rebuild](04-split-and-rebuild.md)

The game frame contains scenery, text and many interface elements. Our model reads one small shape. This step turns a full screenshot into the same 800 numbers the desktop app will give to its classifier.

## Make the first input

Use the PowerShell window from [step 1](01-setup.md). This command writes a single practice image outside the training set.

```powershell
& $python -m training.games.007_first_light.cnn.prepare "$cnn/screenshots/qd03-106.jpg" --output "$lab/qd03-106.pgm"
Get-Content "$lab/qd03-106.pgm" -TotalCount 3
(Get-FileHash "$lab/qd03-106.pgm").Hash -eq (Get-FileHash "$cnn/images/qd03-106.pgm").Hash
```

The command prints two checksums and the coordinates of the selected shape. The final comparison should print `True`. You can compare the [original screenshot](../../../training/games/007_first_light/cnn/screenshots/qd03-106.jpg), [saved PGM](../../../training/games/007_first_light/cnn/images/qd03-106.pgm) and [gallery view](../../../training/games/007_first_light/cnn/gallery/index.html#qd03-106).

```text
x=858, y=502, width=113, height=37, threshold=190
```

`prepare` creates a new file only. If `qd03-106.pgm` already exists, choose another name ending in `.pgm`. A single conversion leaves the label and split tables unchanged.

## Follow the pixels

### A. Locate the search area

The four numbers in [config.json](../../../training/games/007_first_light/cnn/config.json) are fractions of the game window. The origin is at the top left. X increases to the right and Y increases downward.

| Region value | Calculation for a 1024 × 576 frame | Rounded pixels |
| --- | --- | ---: |
| Left | 0.70 × 1024 | 717 |
| Top | 0.76 × 576 | 438 |
| Width | 0.28 × 1024 | 287 |
| Height | 0.23 × 576 | 132 |

[prepare.extract](../../../training/games/007_first_light/cnn/prepare.py) crops that rectangle, then asks the shared [candidate function](../../../src/detection/hud_cnn.py) for a single connected shape. In this example the shape starts 141 pixels across and 64 pixels down inside the search area. Adding the crop origin gives (858, 502) in the full frame. The CSV stores the full-frame coordinates.

### B. Find a connected shape

For each pixel, the extractor takes the lowest value of its red, green and blue channels. It tries a minimum value of 190 first.

| Sample pixel (R, G, B) | Lowest channel | Passes 190? |
| --- | ---: | --- |
| (242, 240, 222) | 222 | Yes |
| (250, 81, 57) | 57 | No |
| (159, 155, 147) | 147 | No. It could pass a later threshold of 130. |

OpenCV groups touching pixels into connected components. The project filters them by width, height, aspect ratio, position and how much of their bounding rectangle they fill.

- **One suitable component** gives the model a shape.
- **No suitable component** makes the extractor try 130 and then 100. If all three levels fail, the frame is skipped.
- **Several suitable components** at one level make the result ambiguous. The extractor stops without choosing one.

For `qd03-106`, the first threshold finds one suitable 113 × 37 shape. Its mask has white foreground pixels and a black background.

### C. Scale and center it

[icon_grid](../../../src/detection/hud_cnn.py) leaves at least one black pixel on each side of a 40 × 20 canvas. The usable area is 38 × 18. The shape keeps its proportions.

```text
scale = min(38 / 113, 18 / 37) = 0.33628…
new width  = round(113 × scale) = 38
new height = round(37 × scale)  = 12
left padding = (40 - 38) / 2 = 1
top padding  = (20 - 12) / 2 = 4
```

The result occupies columns 1–38 and rows 4–15, counting from zero. Resizing averages areas of the mask. That is why the output has gray edge pixels, even though the original mask used only black and white.

### D. Read the file as numbers

PGM stands for **Portable Graymap**. [prepare.encode](../../../training/games/007_first_light/cnn/prepare.py) writes the text variant. Its first three lines are always the same for this model.

```text
P2
40 20
255
```

`P2` identifies the text format. The next line is width followed by height. The third line is the maximum pixel value. Then come 20 rows of 40 numbers. Zero means black and 255 means white.

Run this block as a whole in PowerShell. It sends a short, read-only Python program to the interpreter.

```powershell
@'
import sys
import numpy as np
from PIL import Image

with Image.open(sys.argv[1]) as image:
    pixels = np.array(image)
y, x = np.nonzero(pixels)
print("rows and columns", pixels.shape)
print("nonzero pixels", len(x))
print("column range", x.min(), x.max(), "row range", y.min(), y.max())
print("pixel [4, 4]", pixels[4, 4], "normalized", round(int(pixels[4, 4]) / 255, 4))
'@ | & $python - "$lab/qd03-106.pgm"
```

| Check | Expected value |
| --- | --- |
| Array shape | `(20, 40)` because NumPy lists rows first |
| Nonzero pixels | 199 out of 800 |
| Nonzero bounds | Columns 1–38, rows 4–15 |
| Pixel at row 4, column 4 | 88 |
| Value fed to the CNN | 88 ÷ 255 ≈ 0.3451 |

The file checksum covers the header, spaces, pixel values and line endings. Opening and saving the file in an editor can change its hash without changing the visible image.

## Try a screenshot of your own

For a separate trial, replace the source below with a full-size local image. Keep the same HUD layout and choose a new output name.

```powershell
& $python -m training.games.007_first_light.cnn.prepare "C:/captures/session03-014.png" --output "$lab/session03-014.pgm"
```

If the script reports `No single HUD component in this frame.`, check whether you supplied the full game area and whether one clear icon appears in the lower right. A tightly cropped input changes the coordinate system. Renaming a JPG to `.pgm` also skips all the processing above.

**Checkpoint.** You have a verified PGM in `$lab`. In the next step you will rebuild the training directory from the original screenshots, including this example, so the single-file exercise can stay separate.

[Next · Split and rebuild the data →](04-split-and-rebuild.md)
