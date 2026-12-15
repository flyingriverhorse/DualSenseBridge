# 5. Train and export

[Guide](README.md) · [Previous · Split the data](04-split-and-rebuild.md) · [Next · Test the model](06-evaluate.md)

Training adjusts numbers called **weights** so that the network assigns better scores to the human labels. The training code saves the best version it sees on the validation set. It then exports that version for OpenCV.

Use the practice folder from [step 4](04-split-and-rebuild.md). It should have 435 PGM files and a verified `cnn/csv/samples.csv`. The examples below use your practice copy of [train.py](../../../training/games/007_first_light/cnn/train.py).

## Choose one device

Both choices train the same network. The CPU route reproduces the selected release run. The GPU route uses an NVIDIA device through CUDA. The app can read either export with OpenCV on a CPU.

### Option A. CPU

For a fresh Python environment from step 1, install [the CPU build of PyTorch](../../../training/games/007_first_light/cnn/requirements.txt) once. Skip this installation if the environment already has it.

```powershell
& $python -m pip install -r training/games/007_first_light/cnn/requirements.txt
```

Select the CPU and the directory that will receive its model.

```powershell
$runner = $python
$device = "cpu"
$run = "$lab/cnn"
```

### Option B. NVIDIA GPU

Use a separate environment for [the CUDA build of PyTorch](../../../training/games/007_first_light/cnn/requirements-cuda.txt). The recorded run used PyTorch 2.10.0+cu130 on an RTX 5070 Ti. A compatible NVIDIA GPU and driver are needed. Skip the installation block when `build/cnn-cuda` is already set up.

```powershell
nvidia-smi
py -3.12 -m venv build/cnn-cuda
$gpu = (Resolve-Path "build/cnn-cuda/Scripts/python.exe").Path
& $gpu -m pip install -r training/requirements.txt pytest
& $gpu -m pip install -r training/games/007_first_light/cnn/requirements-cuda.txt
```

Select CUDA and verify that PyTorch can see the GPU.

```powershell
$runner = (Resolve-Path "build/cnn-cuda/Scripts/python.exe").Path
$device = "cuda"
$run = "$lab/experiments/cuda"
& $runner -c "import torch; print(torch.__version__, torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CUDA unavailable')"
```

Look for `True` and the GPU's name. If the version ends in `+cpu`, check the selected interpreter. The trainer stops if you explicitly request CUDA and it is unavailable. The default device without a flag is CPU, even inside a CUDA environment.

## Train the model

Use the same block for either device. Run it from the repository root in the PowerShell window that has `$lab`, `$runner`, `$device` and `$run`. It enters the practice directory, runs training, then returns to the repository root. Repeating the block replaces that device's practice model and history.

```powershell
Push-Location $lab
try {
    & $runner -m cnn.train --device $device
    if ($LASTEXITCODE) { throw "Training failed" }
} finally {
    Pop-Location
}
$history = Get-Content "$run/history.json" -Raw | ConvertFrom-Json
$history | Format-List torch, best_epoch, parameters, training_count, validation_count
$history.epochs | Where-Object epoch -eq $history.best_epoch | Format-List
(Get-FileHash "$run/model.onnx").Hash -eq $history.model_sha256
```

The last line should print `True`. It checks that the model file matches the checksum written into its training history.

| Practice run | Output directory | Files written |
| --- | --- | --- |
| CPU | `$lab/cnn/` | `model.onnx` and `history.json` |
| CUDA | `$lab/experiments/cuda/` | `model.onnx` and `history.json` |

To try both, select the other device and repeat the training block. The variables now point to the second run. Restore the first device selection when you want to inspect its results.

## What happens inside the network?

### 1. Load and scale the pixels

The trainer reads `samples.csv`, takes the 257 training rows and the 90 validation rows, then reads their PGM pixels. It leaves the 88 test grids alone.

Each image has one grayscale channel, 20 rows and 40 columns. A batch of 32 images has shape `[32, 1, 20, 40]`. `tensors` divides each pixel by 255, so the input range is 0 to 1. In our example, a pixel of 88 becomes about 0.3451. The target for `gun_auto` is index 1 in the ordered class list.

### 2. Learn useful patterns

A **convolution** moves a small filter across the image. Each filter learns which local patterns produce a strong response. **ReLU** replaces negative values with zero. **Max pooling** keeps the largest value in each 2 × 2 area. Later layers combine information from larger parts of the shape.

| Operation | Shape for one example | Trainable values |
| --- | --- | ---: |
| Input | 1 × 20 × 40 | 0 |
| First 3 × 3 convolution, ReLU and pooling | 8 × 10 × 20 | 80 |
| Second block | 16 × 5 × 10 | 1,168 |
| Third block | 24 × 2 × 5 | 3,480 |
| Flatten the maps into one list | 240 | 0 |
| Linear layer | 4 scores | 964 |
| **Total** | | **5,692** |

For example, the first layer has eight filters. Each has nine weights and one bias. That gives 8 × (9 + 1) = 80 adjustable values. The last layer reads 240 values and returns four raw scores, called **logits**.

### 3. Run one epoch

An **epoch** is one training round. Here is what [fit](../../../training/games/007_first_light/cnn/train.py) does each round.

1. **Sample 257 times.** Each example has weight `1 / number of training images in its class`. One of the seven Heavy examples is more likely to be drawn than one of the 129 Pistol examples. Each class gets the same total sampling weight. Sampling allows repeats.
2. **Form batches of up to 32.** The 257 draws give eight full batches and one last example. A batch produces one weight update.
3. **Vary the training input.** `jitter` moves a shape by up to one pixel in either direction and scales its brightness by a factor between 0.85 and 1.00. The saved files stay unchanged. Validation and test always use the original grids.
4. **Measure the error.** Cross-entropy loss becomes larger when the model gives the correct class a low score. A lower loss means the model gave more weight to the expected answers.
5. **Update the weights.** Backpropagation estimates how changing each weight affects the error. AdamW adjusts the weights using a learning rate of 0.002 and weight decay of 0.01.
6. **Check validation.** With weight updates disabled, the trainer applies the app's decision rule to the 90 validation images. It records macro F1, accuracy and loss.

The seeds are 704 for initialization, 705 for sampling and 706 for the image changes. The random choices affect training. They do not generate the original images or their labels. On CUDA, sample selection and image changes still happen on the CPU. The model, training updates and validation run on the GPU.

### 4. Choose the best epoch

After each round, the trainer keeps a copy of the network if its validation macro F1 improves. A lower validation loss breaks a tie. Macro F1 gives each label equal importance, including labels with few examples.

| CPU reference | Epoch 1 | Selected epoch 24 |
| --- | ---: | ---: |
| Training loss | 1.377358 | 0.016766 |
| Validation loss | 1.235834 | 0.420027 |
| Validation accuracy | 30.0% | 95.56% |
| Validation macro F1 | 0.115385 | 0.962521 |

The trainer ran all 60 epochs. The exported weights came from epoch 24. [history.json](../../../training/games/007_first_light/cnn/history.json) stores the settings and measurements for each round. The weights live in `model.onnx`. There is no separate PyTorch checkpoint to resume from.

A [control experiment](../../../training/games/007_first_light/experiments/README.md#compare-training-with-and-without-augmentation) disabled the input changes. Both versions got 86/90 original validation examples right. The augmented model got 343/360 shifted views right, compared with 317/360 for the control. Those views came from the same 90 images.

## How export works

[export.py](../../../training/games/007_first_light/cnn/export.py) converts the selected layers and weights to ONNX. The exported model accepts one float32 input with shape `[1, 1, 20, 40]` and returns four raw scores with shape `[1, 4]`.

Before replacing the output file, the exporter checks the graph, writes a temporary ONNX file and opens it through [the app's OpenCV loader](../../../src/detection/hud_cnn.py). For all 90 validation images it requires both of the following.

- Each OpenCV score is within 0.0001 of the corresponding PyTorch score.
- Both runtimes choose the same preset or both reject the input.

The selected reference ONNX file is 23,737 bytes. The recorded CPU and CUDA exports have different file hashes. Results can vary with hardware and package versions. Use the paired history and evaluation report to understand a run.

**Checkpoint.** You should have `$run/model.onnx` and `$run/history.json`. Training has left the test images for the next step. It has not changed the copy under `profiles/`.

[Next · Test the model →](06-evaluate.md)
