# HUD icon detection

[All guides](../README.md) | [007 First Light example](../examples/007_first_light/README.md) | [Combine with a radial menu](../radial/README.md)

## From a HUD screenshot to a game profile

The HUD image processor looks for one bright, isolated shape in a predictable part of the heads-up display. The seven steps below show how to train a small convolutional neural network (CNN) for those icons and export a game profile.

[![From a HUD mask or RGB crop through validation to a packaged model](../diagrams/model-training.svg)](../diagrams/model-training.svg)

[Edit this diagram in draw.io](../diagrams/model-training.drawio)

| Step | What you will make |
| --- | --- |
| [1. Create a project](01-setup.md) | A new workspace, game process name and ordered preset list |
| [2. Gather and label images](02-gather-and-label.md) | Full screenshots and a `labels.csv` worksheet |
| [3. Prepare one image](03-prepare-images.md) | A 40 × 20 grayscale file and a check that it captures the right shape |
| [4. Split and prepare the dataset](04-split-and-rebuild.md) | A session plan, audited PGM images and a sample table |
| [5. Train and export](05-train-and-export.md) | A PyTorch training history and an ONNX model |
| [6. Evaluate](06-evaluate.md) | A report with the mistakes to investigate |
| [7. Use the model](07-use-the-model.md) | A new game folder containing `profile.json` and `model.onnx` |
| [File reference](files.md) | The purpose, inputs and outputs of each file in the project |

**A quick way to start** is to follow steps 1 to 3 with a few frames. Check whether each action produces a distinct shape before collecting a large dataset.

The examples use the placeholder `my_game` and two illustrative actions, **Inspect** and **Charge**. Replace them with your own game's process, region, labels and existing controller presets. You can use more than two presets. The program adds a final `unknown` output for shapes that should trigger no change.

## How the app recognizes a HUD icon

The desktop checks each enabled HUD region in the foreground game. A single screenshot supplies at most one vote, even when two regions show the same icon. Two consecutive matching votes activate an effect. See the [007 example](../examples/007_first_light/README.md#one-example-connects-all-seven-steps) for the pixel measurements behind one vote.

[![HUD regions, CNN input, confidence, conflicting votes and trigger activation](../diagrams/hud-inference.svg)](../diagrams/hud-inference.svg)

[Edit the HUD diagram in draw.io](../diagrams/hud-inference.drawio)

## What stays on your computer

The [starter](../starter/new_project.py) creates a workspace with empty data tables. The HUD project includes a standalone trainer and a copy of the app's image processor. The [first-person project](../first-person/README.md) uses the trainer in this repository. Screenshots, labels, weights and results stay local. Each game gets a separate folder and its own model.

**If you want to practice before collecting images**, the [optional worked example](../examples/007_first_light/README.md) rebuilds a fixed dataset that ships with the repository. It has its own instructions and source records. You can skip it entirely when training your game.

[Start with your own game →](01-setup.md)
