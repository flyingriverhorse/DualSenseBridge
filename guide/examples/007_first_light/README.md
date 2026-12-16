# Worked example · Reproduce the 007 First Light HUD model

[Train a HUD model for your own game](../../hud/README.md) · [007 chase camera and driving feedback](chase.md)

Start with a game screenshot and finish with an ONNX file that DualSenseBridge can use. The model learns to choose a controller preset from a small icon. It can also return **unknown** when none of the presets fits.

This is a hands-on guide to the 0.4.0 model. You will rebuild all **435** inputs from the original screenshots, train a convolutional neural network (CNN), check its mistakes and find the exact file the app loads. The practice run writes to a new folder under `build/`. Your game profile and the recorded training run stay unchanged.

[![Training pipeline from 2,015 source frames to the OpenCV model](../../../training/games/007_first_light/diagrams/pipeline.svg)](../../../training/games/007_first_light/diagrams/pipeline.svg)

## Pick a path

| Step | What you will do | What you can check |
| --- | --- | --- |
| [1. Set up a practice run](01-setup.md) | Choose Python, create a workspace and find the training code | Your own `build/guide-…/` folder |
| [2. Gather and label images](02-gather-and-label.md) | Trace a source, decide what belongs in the dataset and save the human labels | 435 rows in `labels.csv` |
| [3. Turn a screenshot into a PGM](03-prepare-images.md) | Locate one shape, resize it and read the actual pixel values | A 40 × 20 file with a matching checksum |
| [4. Split and rebuild the data](04-split-and-rebuild.md) | Keep publishers separate, regenerate the inputs and verify every row | 257 training, 90 validation and 88 test examples |
| [5. Train and export](05-train-and-export.md) | Fit the CNN on CPU or NVIDIA CUDA and compare PyTorch with OpenCV | `history.json` and `model.onnx` |
| [6. Test the model](06-evaluate.md) | Read the scores, reproduce a mistake and explain a rejected input | `metrics.json` and four test mistakes for the reference run |
| [7. Use the model in the app](07-use-the-model.md) | Match the model to its profile, check a portable build and try a candidate safely | A verified profile and model pair |
| [File reference](files.md) | Find the role, inputs and outputs of each file in `hud/` | A direct link to each source file or data index |

**First time training a model?** Start with step 1 and keep the same PowerShell window open. The examples share a few path variables. You can finish steps 1–4 with the shared image tools alone. Only step 5 needs PyTorch.

**Only looking for the result?** Open the [gallery](../../../training/games/007_first_light/hud/gallery/index.html) in a browser from your local checkout. On GitHub, use the [gallery preview](../../../training/games/007_first_light/hud/gallery/preview.png). For the Windows app, go straight to [step 7](07-use-the-model.md).

## One example connects all seven steps

[![One full screenshot, the selected shape, its 800 input pixels and the model decision](../../../training/games/007_first_light/hud/gallery/preview.png)](../../../training/games/007_first_light/hud/gallery/index.html#qd03-106)

| Question | Answer for `qd03-106` |
| --- | --- |
| Where did it come from? | A [1024 × 576 frame](../../../training/games/007_first_light/hud/screenshots/qd03-106.jpg) from QuestDuo |
| What does the model see? | A [40 × 20 grayscale image](../../../training/games/007_first_light/hud/images/qd03-106.pgm) made from a 113 × 37 shape |
| Who decided what it means? | A reviewer assigned `gun_auto`, the Automatic feedback preset. |
| Which set uses it? | Training. Other screenshots from this publisher stay in the same set. |
| What does the selected model predict? | `gun_auto`, with a highest known preset score of about 0.99984. |
| Does that prove it works on new images? | This example was in training. Step 6 uses other publishers to answer that question. |

The diagram traces the two rectangles in the screenshot. The first is relative to the game window. The second is relative to the HUD crop. Adding their origins gives the position of the bright shape in the original frame.

[![Trace qd03-106 from a 1024 by 576 screenshot to the Automatic preset](../../diagrams/007-hud-example.svg)](../../diagrams/007-hud-example.svg)

[Edit the 007 example in draw.io](../../diagrams/007-hud-example.drawio) · [See how the app combines consecutive frames](../../hud/README.md#how-the-app-recognizes-a-hud-icon)

The CNN covers the active icon in the heads-up display (HUD). The [separate game profile](../../../profiles/007_first_light/README.md) explains the controller features outside this model.

[Start the practice run →](01-setup.md)
