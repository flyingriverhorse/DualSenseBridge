# DualSenseBridge model training

DualSenseBridge loads packaged ONNX models from [game profile folders](../profiles/README.md). Training tools, Python dependencies, source screenshots and experiments stay outside the desktop executable.

## Browse the model galleries

Open the [published galleries](https://flyingriverhorse.github.io/DualSenseBridge/) or [index.html](../index.html) in a local checkout. Choose **HUD icons** or **Chase camera** for 007 First Light, or **Wheel replay** for Red Dead Redemption 2.

To rebuild the complete site, run `build/cnn/Scripts/python.exe -m training.make_site dist/galleries` from the repository root with a fresh destination. The export contains the landing page, both galleries and their reviewed assets. Publish the contents of the output directory at the root of the `gh-pages` branch. The command itself runs offline and leaves the branch unchanged.

## Game training projects

| Game | What the model reads | Training data and code |
| --- | --- | --- |
| [007 First Light](games/007_first_light/README.md) | Active HUD icon | [CNN guide](games/007_first_light/hud/README.md) · [Screenshots](games/007_first_light/hud/screenshots/) |
| [007 First Light](games/007_first_light/README.md) | Chase camera | [Driving guide](../guide/examples/007_first_light/chase.md) · [Training and recordings](games/007_first_light/chase/README.md) |
| [Red Dead Redemption 2](games/red_dead_redemption_2/README.md) | Wheel visibility, marker direction and icon feedback | [CNN guide](games/red_dead_redemption_2/cnn/README.md) · [Wheel replay](games/red_dead_redemption_2/cnn/gallery/index.html) · [Screenshots](games/red_dead_redemption_2/cnn/screenshots/) |

## Train a model for your own game

For games without a stable HUD icon, follow the [first-person RGB guide](../guide/first-person/README.md). Its [trainer and file reference](experiments/first_person/README.md) use the same session labels as the HUD project and keep color and texture. Both trainers use the [shared ONNX graph builder](onnx_graph.py).

Follow the [step-by-step HUD guide](../guide/hud/README.md) to create a separate project, label local screenshots, split by session, prepare grayscale inputs and export a profile for your game. [Preview the extracted shapes](../guide/hud/03-prepare-images.md) before collecting a large dataset.

The [starter tests](test_guide.py) use simple geometric shapes and a different HUD region to check the workflow independently of the bundled game's data. With the CPU training environment and pytest installed, run `python -m pytest -q training/test_guide.py` from the repository root.

## Offline experiments

See the [experiment index](experiments/README.md) for screen detection checks that do not require a running game or a connected controller.

## 007 First Light

| Task | Guide |
| --- | --- |
| Rebuild the recorded dataset and train a practice copy | [Worked example](../guide/examples/007_first_light/README.md) |
| Use the built-in model, follow one image or view the diagram | [007 First Light overview](games/007_first_light/README.md) |
| Inspect the reviewed examples and errors | [Offline gallery](games/007_first_light/hud/gallery/index.html) · [Preview](games/007_first_light/hud/gallery/preview.png) |
| Look up labels, crop coordinates, checksums and sources | [CSV guide](games/007_first_light/hud/csv/README.md) |
| Train with PyTorch, evaluate in OpenCV or install the export | [CNN user guide](games/007_first_light/hud/README.md) |
| Compare extraction passes, augmentation and GPU training | [007 experiments](games/007_first_light/experiments/README.md) |
| Revisit the original 6 × 4 input experiment | [Kernel ridge archive](experiments/kernel_ridge/README.md) |

The HUD CNN uses 435 reviewed screenshots and the matching 40 × 20 grayscale inputs. The [007 driving classifier](../profiles/007_first_light/README.md#driving-model) uses separate weights trained on [gameplay views](games/007_first_light/chase/README.md). Melee feedback follows controller input.

## Check the saved models

Run these PowerShell commands from the repository root in a fresh checkout. For an existing environment, set `$python` to its Python executable and skip the setup lines.

```powershell
py -3.12 -m venv build/cnn
$python = "build/cnn/Scripts/python.exe"
& $python -m pip install -r training/requirements.txt pytest
& $python -m training.games.007_first_light.hud.prepare --audit
& $python -m training.games.007_first_light.hud.evaluate
& $python -m training.games.red_dead_redemption_2.cnn.replay
& $python -m training.experiments.kernel_ridge.train 007_first_light --check
& $python -m pytest -q training
```

On Linux use `python3.12 -m venv build/cnn` and `build/cnn/bin/python`. The saved ONNX models can run without PyTorch. The PyTorch-specific tests skip when it is missing.

## Choose a training device

- [CPU setup](games/007_first_light/hud/README.md#train-on-cpu) reproduces the selected model and enables the training tests. The automated checks use this environment.
- [NVIDIA CUDA setup](games/007_first_light/hud/README.md#train-on-an-nvidia-gpu) uses a separate environment and saves its own model in `games/007_first_light/experiments/cuda/`.

Training leaves the game profile alone. Follow the [installation guide](games/007_first_light/hud/README.md#install-a-model) to try a candidate or prepare a release. To share the annotated images separately, [build a static gallery](games/007_first_light/hud/README.md#prepare-the-gallery-for-github-pages).

## Data handling

Keep new, unreviewed full screenshots in an ignored `raw/` folder. Record origins and hashes before accepting a source. Separate related frames by publisher or recording session. Preserve negative examples, validation and test images. Count augmented views separately from independent images.
