# 5. Train and export

[Guide](README.md) · [Previous · Split the data](04-split-and-rebuild.md) · [Next · Evaluate](06-evaluate.md)

Training teaches a network how to score each possible label. PyTorch changes numbers called **weights** using the training examples. The trainer keeps the version that performs best on validation and exports it as `model.onnx`. OpenCV can read that file in DualSenseBridge.

Start inside your project, with `$repo` and `$python` from [step 1](01-setup.md). Finish the [dataset audit](04-split-and-rebuild.md) before running this chapter.

## Choose a device

Both options train the same network. A CPU is enough to get started. CUDA needs a compatible NVIDIA GPU and driver. Training on a GPU does not require the player to have one.

### Option A. CPU

Install the CPU build of PyTorch once in the shared environment. The starter copied its dependency list to your project. Skip the installation if you have already used this environment for training.

```powershell
& $python -m pip install -r cnn/requirements.txt
```

Select this run. The last line should print the PyTorch version.

```powershell
$runner = $python
$device = "cpu"
$run = "cnn"
$model = Join-Path $run "model.onnx"
& $runner -c "import torch; print(torch.__version__)"
```

### Option B. NVIDIA GPU

Use a second Python environment so the CUDA and CPU packages stay separate. Run this installation once. If `nvidia-smi` cannot see a compatible GPU, resolve that first or use option A.

```powershell
nvidia-smi
py -3.12 -m venv "$repo/build/cnn-cuda"
$gpu = (Resolve-Path "$repo/build/cnn-cuda/Scripts/python.exe").Path
& $gpu -m pip install -r "$repo/training/requirements.txt"
& $gpu -m pip install -r cnn/requirements-cuda.txt
```

Select the GPU and check that PyTorch can use it.

```powershell
$runner = (Resolve-Path "$repo/build/cnn-cuda/Scripts/python.exe").Path
$device = "cuda"
$run = "experiments/cuda"
$model = Join-Path $run "model.onnx"
& $runner -c "import torch; print(torch.__version__, torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CUDA unavailable')"
```

Look for `True` and a GPU name. If the version ends in `+cpu`, check which Python environment you selected. The trainer stops if you request CUDA and it is unavailable. The default without an explicit device is CPU.

## Run training

Use this same block for either device. It runs from your project folder. Running it again replaces that device's model and history. Save any run you want to keep before repeating it.

```powershell
& $runner -m cnn.train --device $device
if ($LASTEXITCODE) { throw "Training or export failed. Read the error above." }
$history = Get-Content (Join-Path $run "history.json") -Raw | ConvertFrom-Json
$history | Select-Object training_count, validation_count, parameters, best_epoch
$history.epochs[$history.best_epoch - 1]
(Get-FileHash -LiteralPath $model -Algorithm SHA256).Hash -eq $history.model_sha256
```

The last line should print `True`. It checks that your model matches the weights recorded in the history. You can compare CPU and CUDA training by selecting the other device and running the block again. Each has its own output directory.

| Option | Folder containing `model.onnx` and `history.json` |
| --- | --- |
| CPU | `cnn/` |
| CUDA | `experiments/cuda/` |
| CPU with the optional `--control` flag | `experiments/no_augmentation/` |
| CUDA with the optional `--control` flag | `experiments/cuda_no_augmentation/` |

The control turns off the small image changes described below. If you use it, set `$run` to the matching directory and set `$model = Join-Path $run "model.onnx"` before reading the results. Compare alternatives with validation results. Choose the run you want to keep before looking at test results.

## What PyTorch learns

### From pixels to scores

A grid has one grayscale channel, 20 rows and 40 columns. The trainer reads the training and validation grids, divides pixel values by 255 and maps labels to positions in the ordered class list. With the example settings, `investigate` is 0, `charge_hold` is 1 and `unknown` is 2. Your list can be longer.

A **convolution** slides a small filter across the image to look for local patterns. **ReLU** replaces negative values with zero. **Max pooling** keeps the highest value in each 2 × 2 area. Each block combines the patterns from the previous block.

| Operation | Shape for one example | Trainable values |
| --- | --- | ---: |
| Input | 1 × 20 × 40 | 0 |
| First 3 × 3 convolution, ReLU and pooling | 8 × 10 × 20 | 80 |
| Second block | 16 × 5 × 10 | 1,168 |
| Third block | 24 × 2 × 5 | 3,480 |
| Flatten the maps into a list | 240 | 0 |
| Linear layer | One score per preset plus one for `unknown` | 241 per output |

The first layer has eight filters. Each has nine weights and one bias. The last layer reads 240 numbers and adds a bias for each output. With two presets plus `unknown` there are 4,728 + 241 × 3 = **5,451** adjustable values. The last layer returns raw scores called **logits**.

### What happens in one epoch?

An **epoch** is one training round. The trainer runs 60 rounds.

1. **Sample examples.** For a training set of N rows, draw N times with replacement. A row's weight is one divided by the number of examples in its class. This gives rare and common classes equal total sampling weight. Some rows repeat and some are skipped each round.
2. **Form batches.** Each group of up to 32 examples produces one weight update. A full input batch has shape `[32, 1, 20, 40]`.
3. **Vary the training grids.** Move a shape by up to one pixel in either direction and multiply brightness by a factor between 0.85 and 1.00. This is called **augmentation**. The saved files, validation grids and test grids stay unchanged.
4. **Measure the error.** Cross-entropy loss penalizes low scores for the human label. Backpropagation estimates how changing each weight affects that loss.
5. **Adjust weights.** The AdamW optimizer uses a learning rate of 0.002 and weight decay of 0.01.
6. **Check validation.** Stop updating weights, apply the app's decision rule and record validation accuracy, macro F1 and loss.

The code uses fixed random seeds for initialization (704), sampling (705) and augmentation (706). The randomness changes the training process. Every original image still comes from your worksheet. On CUDA, the device handles the network calculations while sampling and augmentation stay on the CPU.

### Choosing and exporting the model

The trainer selects the highest validation macro F1, a score that gives every label equal importance. Lower validation loss breaks a tie. The best round can occur well before the last one. `history.json` records all rounds and the selected epoch. Each new training run starts from scratch.

The exporter builds an ONNX graph with one float32 input of shape `[1, 1, 20, 40]` and one output row of scores. It checks the graph, opens a temporary model with the app's [OpenCV loader](../../src/detection/hud_cnn.py) and compares the scores on **every validation image**. Each score must agree with PyTorch within 0.0001 and both must make the same decision. Only then does the export replace the destination model.

**Checkpoint.** You have a matching `history.json` and `model.onnx`. Training left the test grids for [evaluation](06-evaluate.md). Your application and installed profiles have not changed.

[Next · Evaluate the exported model →](06-evaluate.md)
