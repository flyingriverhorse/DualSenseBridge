# 007 First Light · HUD icons and chase camera

The [HUD classifier](hud/README.md) reads a small icon and scores three feedback presets plus an **unknown** option. The [chase classifier](chase/README.md) reads the center of the game window to decide when to switch to driving feedback. Each model has its own training data and ONNX export.

| I want to… | Start here |
| --- | --- |
| Play with the built-in profile | [Set up the controller](#use-the-model-in-the-game) |
| See what the model saw | [Open the offline gallery](hud/gallery/index.html) or [view a screenshot of the gallery](hud/gallery/preview.png) |
| Follow one image through the process | [Walk through a real example](#follow-one-screenshot) |
| Check the data or find a source | [Read the CSV guide](hud/csv/README.md) |
| Run a test, train on CPU or NVIDIA GPU, or install a model | [Follow the CNN guide](hud/README.md) |
| Understand a chase score or a brief interruption | [Driving walkthrough](../../../guide/examples/007_first_light/chase.md) · [Chase gallery](hud/gallery/index.html#chase) |
| Find the driving frames, annotations and selected model | [Chase training](chase/README.md) |
| Inspect the archived contact clips | [Contact experiment](experiments/video/README.md) |
| See why this version was chosen | [Explore the experiments](experiments/README.md) |

## Use the model in the game

The Windows app already contains the [007 profile](../../../profiles/007_first_light/README.md) and its model. You can skip Python, training and manual capture.

1. Connect a DualSense and open DualSenseBridge and the game. Xbox mode and HUD detection start automatically with the defaults.
2. To inspect your settings, open **Manage Game Profiles → 007firstlight.exe**.
3. Check the per-game switch and **Automatic feedback → HUD icons**. For an isolated icon test, turn off the other visual sources and leave **Button rules → Controller input** off.
4. Bring the game window to the front. Wait until the active item icon is visible in the lower right. Change items and watch the icon change.

Two consecutive matches with a score of at least **0.80** select a preset. After about one second without a renewed match, the temporary effect expires. Two items in the same group can feel the same. The 24 names in the manual list are suggestions for saving personal matches. The CNN makes a much smaller choice between feedback groups.

**If nothing changes**, first check that the game is in front, Xbox mode is on and the icon is visible. Personal templates take priority. A custom capture area uses your saved templates and bypasses the built-in CNN. **Capture in 5 s** and **Save item** are for personal corrections. They do not train the network. The [CNN guide](hud/README.md#troubleshooting) covers common problems.

Driving uses the [007 chase classifier](../../../profiles/007_first_light/README.md#driving-model) and can work without pedal input. The optional Square / Xbox X button rule uses press duration for melee feedback. During a tutorial with no active item icon, there may be no HUD match at all.

## Follow one screenshot

Open `hud/gallery/index.html` from your local copy in a browser. The page works offline. On GitHub, the HTML file opens as source code. The preview below shows what to expect in a browser.

[![Gallery showing the original frame, highlighted region, grayscale input and prediction](hud/gallery/preview.png)](hud/gallery/index.html#qd03-106)

The gallery opens on [qd03-106](hud/gallery/index.html#qd03-106). This [1024 × 576 screenshot](hud/screenshots/qd03-106.jpg) came from [QuestDuo’s chapter 3 walkthrough](https://questduo.com/007-first-light/chapter-3-all-the-time-in-the-world-walkthrough/).

1. **Find the icon.** The app searches a rectangle starting 70% across and 76% down the window. It covers 28% of the width and 23% of the height.
2. **Separate the shape.** In this frame, pixels with red, green and blue values of at least 190 form a suitable shape. Its top left is at (858, 502). It is 113 pixels wide and 37 high. The yellow box marks it. Dimmer frames can use lower thresholds of 130 and 100.
3. **Make the input.** The code keeps the shape's proportions, shrinks it and centers it on a black background. [qd03-106.pgm](hud/images/qd03-106.pgm) stores all 40 × 20 pixels. Black is 0, white is 255 and resized edges can be gray.
4. **Give it a label.** A reviewer assigned `gun_auto` to this image. [samples.csv](hud/csv/samples.csv) pairs the label with the file, the publisher, the crop and the training split.
5. **Learn from the example.** PyTorch divides the 800 pixel values by 255. The network produces four scores. When it assigns too little weight to the human label, the training error grows. Backpropagation estimates how each weight contributed. The AdamW optimizer makes small updates to reduce the error.
6. **Run it in the app.** The training script exports the selected weights to ONNX, a file format that OpenCV can read. The app prepares each new icon the same way and asks the saved network for a prediction.

The screenshots came from published gameplay guides. People reviewed the labels. Randomness was used to initialize the network, sample training images and make small changes to those images in memory. The training code records a seed so the run can be repeated.

## How the data was split

![How 2,015 screenshots became 435 examples and a tested ONNX model](diagrams/pipeline.svg)

[Full-size diagram](diagrams/pipeline.svg) · [Editable draw.io file](diagrams/pipeline.drawio)

The selected extractor found 465 possible icons across 2,015 screenshots. Review excluded 3 unclear cases and 27 near duplicates. The remaining 435 pairs of screenshots and grayscale images are in this repository. Each publisher appears in only one split.

| Human label | Training | Validation | Test | What the app should do |
| --- | ---: | ---: | ---: | --- |
| `gun_semi` | 129 | 53 | 31 | Select the Pistol preset |
| `gun_auto` | 48 | 9 | 6 | Select the Automatic preset |
| `gun_heavy` | 7 | 1 | 1 | Select the Heavy preset |
| `unknown` | 73 | 27 | 50 | Leave the preset unselected |
| **Total** | **257** | **90** | **88** | **435 separate inputs** |

Only the training split updates the weights. The validation split helps pick the best training round and compare experiments. The test split measures the selected model on different publishers.

## What the result means

The model matched **84 of 88 test labels (95.45%)**. In the gallery, select **Test** and check **Errors only**. Use the arrow keys to step through two false activations, one wrong preset and one missed preset. A high score can still lead to an incorrect prediction.

Only one test example belongs to the Heavy group. This test begins with selected icon crops. It cannot tell us how often the app finds an icon in a live window, how quickly an effect changes or how well driving works. See the [full results](hud/metrics.json) and the [test table](hud/README.md#read-the-results).

## Where the files live

| Location | Contents |
| --- | --- |
| [chase/](chase/README.md) | Driving intervals, video preparation and the selected chase classifier |
| [hud/](hud/README.md) | The selected HUD model, training and evaluation scripts, reports and tests |
| [hud/screenshots/](hud/screenshots/) and [hud/images/](hud/images/) | 435 original frames and their 435 model inputs |
| [hud/csv/](hud/csv/README.md) | All 2,015 source records, page totals, exclusions and accepted examples |
| [hud/review/](hud/review/) | 30 excluded screenshots kept for review |
| `hud/raw/` | Optional local cache of 1,550 frames without a candidate. Git ignores it. Training works without it. |
| [hud/gallery/](hud/gallery/index.html) | The local viewer and saved predictions. [Build a static copy](hud/README.md#prepare-the-gallery-for-github-pages) for hosting. |
| [experiments/](experiments/README.md) | Collection tools, comparison sheets, the control run and the CUDA run |
| [diagrams/](diagrams/) | The SVG above and its editable source |
| [profiles/007_first_light/](../../../profiles/007_first_light/) | The profile and both models that the desktop app loads |

## Where the older 6 × 4 images came from

The [earlier kernel ridge experiment](../../experiments/kernel_ridge/README.md) converted six sets of numeric measurements from the first profile to PGM files. The original filenames were missing. The CNN data now records a source and crop for every accepted image.

Running the old extractor over 2,015 sources produced 153 candidates. We compared the 24 cell values and aspect ratio rounded to two decimal places. Three measurements could be reproduced exactly.

| Earlier input | Frame that reproduced its values and ratio |
| --- | --- |
| [semi_02.pgm](../../experiments/kernel_ridge/007_first_light/images/semi_02.pgm) | [qd10-078.jpg](hud/screenshots/qd10-078.jpg) |
| [auto_01.pgm](../../experiments/kernel_ridge/007_first_light/images/auto_01.pgm) | [qd10-008.jpg](hud/screenshots/qd10-008.jpg) |
| [heavy_01.pgm](../../experiments/kernel_ridge/007_first_light/images/heavy_01.pgm) | [iface-002.png](hud/screenshots/iface-002.png) |

Different frames can show the same shape, so the exact original screenshots remain uncertain. Two more grids had matching cell values with different ratios. [pp-089.jpg](hud/screenshots/pp-089.jpg) measured 2.42 against 2.48 for `semi_03.pgm`. [qd10-040.jpg](hud/screenshots/qd10-040.jpg) measured 1.21 against 1.25 for `semi_01.pgm`. No complete match was found for `auto_02.pgm`.

All five old control measurements could be reproduced. The CNN test set was kept separate from CNN training. There was no independent head-to-head accuracy test of the two methods.
