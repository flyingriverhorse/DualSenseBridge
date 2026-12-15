# 3. Measure the HUD region and make a PGM

[Guide](README.md) · [Previous · Gather images](02-gather-and-label.md) · [Next · Split and prepare](04-split-and-rebuild.md)

The model sees only the shape of the active icon. Before training, make sure that the same shape can be found on screenshots from your game. A bad crop will follow every example into training.

## Measure your own search rectangle

Open a full game screenshot in an image viewer that shows pixel coordinates. Imagine a rectangle around the active icon slot. Include some space around the icon. Keep unrelated counters and neighboring slots outside if you can.

Record the full frame width and height, the rectangle's top-left position and its size. Measure from the top-left corner of the game area. The region in `cnn/config.json` is expressed as four fractions.

| Value | Formula | Example for a 1920 × 1080 screenshot |
| --- | --- | --- |
| Left | X divided by frame width | 1056 / 1920 = 0.55 |
| Top | Y divided by frame height | 648 / 1080 = 0.60 |
| Width | Rectangle width divided by frame width | 768 / 1920 = 0.40 |
| Height | Rectangle height divided by frame height | 324 / 1080 = 0.30 |

To calculate another rectangle, replace all six numbers below. Run this from your project directory.

```powershell
$frameWidth, $frameHeight = 1920, 1080
$left, $top, $width, $height = 1056, 648, 768, 324
$region = @(($left / $frameWidth), ($top / $frameHeight), ($width / $frameWidth), ($height / $frameHeight))
ConvertTo-Json -InputObject $region -Compress
```

Put the resulting array in the `region` field of `cnn/config.json`. The example gives `[0.55, 0.6, 0.4, 0.3]`. Replace it with your result. The right edge is left plus width. The bottom edge is top plus height. Both must fit inside the frame.

A different corner is fine. For an icon near the upper left, move the search rectangle there by choosing smaller X and Y values. The position of the shape **inside that rectangle** also matters.

## Try one real screenshot

The following example uses the first row in your own worksheet. Choose an image with a visible icon. The preview file is separate from the training directory.

```powershell
$example = Import-Csv labels.csv | Select-Object -First 1
$image = Join-Path "screenshots" $example.file
$preview = "preview-" + [IO.Path]::GetFileNameWithoutExtension($example.file) + ".pgm"
& $python -m cnn.prepare $image --output $preview
if ($LASTEXITCODE) { throw "Check the image and search region before continuing." }
Get-Content -LiteralPath $preview -TotalCount 3
```

The command prints the source checksum, PGM checksum, position, size and threshold. The coordinates refer to the original frame. Repeat with other images by changing `$example`. For a second attempt on the same frame, choose another preview filename. The command protects existing files.

## How the conversion works

1. **Crop the search rectangle.** The helper multiplies the four fractions by the frame dimensions and rounds the results to pixels.
2. **Find bright neutral pixels.** The extractor uses the lowest of the red, green and blue values at each position. A near-white pixel such as (240, 230, 215) passes a threshold of 190. A saturated red pixel such as (240, 60, 55) does not.
3. **Group touching pixels.** OpenCV finds connected shapes and checks their dimensions, position and filled area. If none qualify at 190, the code tries 130, then 100. One suitable shape produces a mask. Multiple competing shapes at the same level cause rejection.
4. **Preserve proportions.** A shape is scaled to fit inside 38 × 18 pixels, then centered on a black 40 × 20 canvas. A black border remains on all sides. For a 100 × 30 shape, the scale is the smaller of 38/100 and 18/30. The result is 38 × 11 pixels after rounding.
5. **Write a PGM.** PGM means Portable Graymap. `P2` identifies the text format. The header gives width, height and maximum intensity. The remaining 20 rows each store 40 pixel values. Zero is black, 255 is white, and resizing produces gray edge pixels.

```text
P2
40 20
255
```

## See exactly what the network will receive

Copy the whole block into PowerShell. It displays the grid using text characters. A brighter pixel produces a denser character. You can compare two icons directly in the terminal.

```powershell
@'
import sys
import numpy as np
from PIL import Image

with Image.open(sys.argv[1]) as image:
    pixels = np.array(image)
print("rows and columns", pixels.shape, "nonzero pixels", np.count_nonzero(pixels))
levels = " .:-=+*#%@"
for row in pixels:
    print("".join(levels[round(int(v) * 9 / 255)] * 2 for v in row))
'@ | & $python - $preview
```

Expect `(20, 40)` because arrays list rows before columns. At training time each number is divided by 255. A pixel with a value of 128 becomes about 0.502. The network gets 800 values, without the scene, filenames or human label.

## If the crop fails

The current [shared extractor](../../src/detection/hud_cnn.py) has specific limits. Measure the shape relative to the **search rectangle**. The app needs the rectangle to be at least eight pixels wide and eight pixels high at your playing resolution.

| Check | Current behavior |
| --- | --- |
| Shape width | 7% to 62% of the rectangle width |
| Shape height | Greater than 8.5% and less than 38% of the rectangle height |
| Aspect ratio | Width divided by height must be greater than 1.05 and less than 6.8 |
| Filled area | More than 10% and less than 82% of the shape's bounding box |
| Position | The shape's right edge must be between 40% and 98% of the rectangle width. The shape must clear the top and bottom edges. |

If the slot was cropped too tightly, expand the search region. If a number or second icon competes with the target, reposition the region. Check the mask against the original. A successful command can still have extracted the wrong shape.

If the icons are dark, multicolored, round, vertical or animated, these rules may reject them. If two actions differ only in color, their grayscale masks can be identical. In either case, check the inputs first. A different extractor must also be implemented in the desktop app. Changing only a training copy would produce different inputs during play. Personal template matching is another option for a fixed slot.

**Checkpoint.** Inspect several frames from each action, including `unknown` examples. Finish adjusting the rectangle before preparing the complete dataset.

[Next · Split by session and build all inputs →](04-split-and-rebuild.md)
