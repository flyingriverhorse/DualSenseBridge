# First-person RGB training

Use the [step-by-step guide](../../guide/first-person.md) for workspace setup, CSV examples, training and installation. This folder contains reusable code. Put your screenshots in your own training project. The desktop app loads the finished game folder automatically. For a game with a centered selection wheel, the project creator accepts [`--radial-menu`](../../guide/radial-menu.md#for-game-profile-authors). The resulting profile pauses item recognition while the menu is visible.

The [first-person experiments](../experiments/first_person/README.md) compare specific screen areas on saved gameplay. This package supplies the shared training command used by game authors.

## Files

| File | Purpose |
| --- | --- |
| [`__init__.py`](__init__.py) | Marks this directory as a Python package. |
| [`__main__.py`](__main__.py) | Accepts the workspace, a new run directory, epoch count and CPU or CUDA device. Prints a short evaluation summary. |
| [`data.py`](data.py) | Checks paths, file hashes, session splits and duplicate input pixels. Crops full screenshots and prepares RGB arrays in memory. |
| [`train.py`](train.py) | Trains the CNN, selects the best validation epoch, checks the ONNX export and scores the held-out test sessions. |
| [`test_training.py`](test_training.py) | Generates simple, colored shapes in temporary workspaces and loads a trained profile into the app's detector. These are integration tests. They do not measure performance on a real game. |
| [`../onnx_graph.py`](../onnx_graph.py) | Converts the supported convolution, activation, pooling, flatten and linear layers to a static ONNX graph. Shared with the HUD trainer. |
| [Starter](../../guide/starter/new_project.py) and [input tables](../../guide/starter/data.py) | Create the per-game workspace and validate preset IDs and session assignments. |
| [Runtime RGB model](../../src/detection/scene_cnn.py) | Converts the crop to RGB, resizes with area interpolation, scales to 0–1, runs OpenCV DNN and decodes the final unknown class. |
| [First-person matching](../../src/detection/equipment.py) | Tries packaged examples and any older personal images first. If none qualifies, it checks the model. A close tie between different example presets is ambiguous. |

## Model and evaluation

The network expects `[1, 3, height, width]` in RGB order. It uses three convolution layers with 12, 24 and 32 output channels. Each has a 3 × 3 kernel and a ReLU activation. Max pooling follows the first block. Global average pooling and a linear layer produce one score per known preset plus one for `unknown`. The app applies softmax and checks the confidence setting in the game profile.

The default run trains for 40 epochs with AdamW, a learning rate of 0.003, mini-batches of up to 32 and inverse-frequency class weights. Training brightness varies from 90% to 110%. Validation and test pixels stay unchanged. Seed 704 initializes the run. The lowest validation loss chooses the model. On every validation crop OpenCV must choose the same output as PyTorch, with absolute score differences no greater than 0.0001.

## Outputs

| File in the new run directory | Contents |
| --- | --- |
| `samples.csv` | Source filename, recording session, split, label, file SHA-256 and model input SHA-256. |
| `history.csv` | Average training loss and validation loss for every epoch. |
| `metrics.json` | Training device, seed, selected epoch, split counts, ONNX checksum, export error, confusion matrices and individual mistakes. |
| `<game>/profile.json` | Process, base preset, selected rectangle, class order, confidence and model filename. Automatic switching still requires local opt-in. |
| `<game>/equipment.onnx` | OpenCV-compatible weights for the first-person view. |

The trainer refuses to replace an existing run. Review the report before copying the game folder. To run just these tests with the training environment active, use `python -m pytest -q training/first_person` from the repository root.
