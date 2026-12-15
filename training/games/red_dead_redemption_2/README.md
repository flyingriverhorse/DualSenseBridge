# Red Dead Redemption 2

This folder contains the training data, model and offline checks for the [RDR2 profile](../../../profiles/red_dead_redemption_2/README.md). The desktop app uses its own [copy of the ONNX model](../../../profiles/red_dead_redemption_2/menu.onnx). Moving or running the training project does not change player settings.

| What you want to do | Where to start |
| --- | --- |
| Follow an example from menu text to controller output | [RDR2 walkthrough](../../../guide/examples/red_dead_redemption_2/README.md) |
| Step through a wheel selection and see both trigger effects | [Offline gallery](cnn/gallery/index.html) · [Preview](cnn/gallery/preview.png) |
| Reproduce training or run the checks | [CNN guide](cnn/README.md) |
| Browse the 541 original game frames | [Screenshots](cnn/screenshots/) |
| Check sources, checksums and data splits | [Frame manifest](cnn/csv/frames.csv) |
| Compare the 50 open wheels with reviewed directions | [Wheel labels](cnn/csv/wheel_tabs.csv) |
| Inspect the training run | [Settings and validation](cnn/models/training.json) · [Loss per epoch](cnn/csv/menu.csv) |
| Locate the exported weights | [Training copy](cnn/models/menu.onnx) · [Desktop copy](../../../profiles/red_dead_redemption_2/menu.onnx) |

## What the model does

The CNN decides whether the wheel is open. When it is, the app checks the active tab and the position of the red arc. A separate [icon matcher](../../../src/detection/wheel_marker.py) compares the selected graphic with known trigger groups. It cannot confirm which item the character equipped.

```mermaid
flowchart TD
    A["One game capture"] --> B["Crop the CNN input"]
    B --> C{"Wheel visible?"}
    C -->|Yes| D["Check the tab, outer arc and highlighted icon"]
    D --> E{"Two matches for direction and preset?"}
    E -->|Yes| F["Keep a pending effect"]
    E -->|No| G["Wait for a stable highlight"]
    C -->|No| H{"Two closed frames and a pending effect?"}
    H -->|Yes| I["Apply the preset and display the position"]
    H -->|No| J["No new preset"]
```

## Quick check

From the repository root, use the [training environment](../../README.md#check-the-saved-models) and run the saved model without starting the game.

```powershell
build/cnn/Scripts/python.exe -m training.games.red_dead_redemption_2.cnn.replay
```

The [marker results](cnn/README.md#marker-results) describe the checks on the reviewed screenshots. For another game, start with the [radial menu guide](../../../guide/radial/README.md). Check its menu layout, active tab and highlight before reusing a reader. The shared [geometry stress test](../../experiments/radial_menu/README.md) uses synthetic wheels.
