# Visual detection and model training for your game

**Playing a supported game?** The profile supplies its detectors automatically. Turn on [automatic switching](../profiles/README.md#automatic-feedback-for-any-game) once. You can read about [radial menus](radial-menu.md#during-play) and [held items](first-person.md#during-play) without training or setting up anything else.

**Adding support for a new game?** The following guides are for profile authors. Choose a method based on what appears on screen.

## Choose a detection method

| What you see in the game | Where to start |
| --- | --- |
| A bright icon changes shape in a fixed slot | Follow the seven steps below. |
| The icon is in another corner or the interface has a different scale | Measure your own region and check several frames in [step 3](03-prepare-images.md). |
| States differ only by color, text or animation | Check their grayscale masks first. If two states produce the same pixels, this model cannot separate them. |
| The item in the character’s hand is visible without a useful icon | [Package example images](../profiles/README.md#a-portable-game-folder) or [train an RGB model](first-person.md#train-a-first-person-model-for-your-game). |
| An item wheel appears only during selection | Include the [automatic wheel check](radial-menu.md#for-game-profile-authors). The equipped item determines the effect. |
| You drive in third-person chase view | Try [driving detection](../profiles/README.md#driving-detection). The shared car model works independently of the HUD model. |
| You need to recognize another scene or character animation | The HUD model uses a small icon crop. Whole scenes require a different detector. |

## From a HUD screenshot to a game profile

The HUD image processor looks for one bright, isolated shape in a predictable part of the heads-up display. The seven steps below show how to train a small convolutional neural network (CNN) for those icons and export a game profile.

```mermaid
flowchart TD
    A["Screenshots"] --> D["Prepare and audit PGM grids"]
    B["Labels and sessions"] --> D
    C["Game settings"] --> D
    D -->|Train and validation| E["Train and export"]
    D -->|Test| F["Evaluate in OpenCV"]
    E --> F
    F -->|After review| G["Package the game profile"]
    C --> G
    G --> H["profile.json"]
    G --> I["model.onnx"]
```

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

## What stays on your computer

The [starter](starter/new_project.py) creates a workspace with empty data tables. The HUD project includes a standalone trainer and a copy of the app's image processor. The [first-person project](first-person.md) uses the trainer in this repository. Screenshots, labels, weights and results stay local. Each game gets a separate folder and its own model.

**If you want to practice before collecting images**, the [optional worked example](examples/007_first_light/README.md) rebuilds a fixed dataset that ships with the repository. It has its own instructions and source records. You can skip it entirely when training your game.

[Start with your own game →](01-setup.md)
