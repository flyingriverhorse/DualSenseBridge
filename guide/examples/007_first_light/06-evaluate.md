# 6. Test the model

[Guide](README.md) · [Previous · Train and export](05-train-and-export.md) · [Next · Use the model](07-use-the-model.md)

The exporter already checked that PyTorch and OpenCV agree. This chapter asks a different question. **Does the exported model agree with the human labels on new sources?**

Use validation to compare ideas. Measure the held-out test set after deciding which approach to keep. If you repeatedly adjust settings to improve these 88 answers, they lose their value as an independent test.

## Score your own export

Keep the same PowerShell window from [step 5](05-train-and-export.md). The following block uses the Python interpreter with OpenCV, including when CUDA trained the model. The `--model` flag chooses the weights. The `cnn.evaluate` module inside the practice directory reads the rebuilt examples.

```powershell
Push-Location $lab
try {
    & $python -m cnn.evaluate --model "$run/model.onnx" --write
    if ($LASTEXITCODE) { throw "Evaluation failed" }
} finally {
    Pop-Location
}
$report = Get-Content "$run/metrics.json" -Raw | ConvertFrom-Json
$report.splits.test | Format-List count, correct, accuracy, macro_f1
$report.splits.test.errors | Format-Table -AutoSize
```

The evaluator prints the results for each split. `--write` saves `metrics.json` beside `$run/model.onnx`. Omit `--write` for a read-only check. The report includes checksums for the model, configuration and sample table so you can tell which files produced the numbers.

| Set | Correct | Accuracy | What it tells you |
| --- | ---: | ---: | --- |
| Training | 257 / 257 | 100% | The network fits the images it learned from. |
| Validation | 86 / 90 | 95.56% | This set helped choose epoch 24. |
| Test | 84 / 88 | 95.45% | This is the result on selected shapes from separate publishers. |

These are the [recorded reference results](../../../training/games/007_first_light/hud/metrics.json). The command prints accuracy rounded to one decimal place. A different environment or changed dataset may give different answers.

## Make a single prediction

A prediction starts with one PGM and the matching class order from [config.json](../../../training/games/007_first_light/hud/config.json). The model returns four raw scores. [decode](../../../src/detection/hud_cnn.py) applies softmax so the values add up to one. It looks at the three known presets. If the best of these scores is below 0.80, the decision is `unknown`.

This example uses the [same OpenCV class](../../../src/detection/hud_cnn.py) as the app. It prints the filename, human label, model decision and highest known preset score.

```powershell
@'
import sys
from importlib import import_module
from pathlib import Path
from src.detection.hud_cnn import CnnModel

data = import_module("training.games.007_first_light.hud.data")
folder = Path(sys.argv[1])
settings, _ = data.configuration(folder)
model = CnnModel(Path(sys.argv[2]), settings["classes"])
records = {row.name: row for row in data.read_records(folder)}
for name in ("qd03-106.pgm", "pp-085.pgm", "pp-102.pgm"):
    row = records[name]
    preset, score = model.classify(data.read_grid(folder, row))
    decision = preset["preset"] if preset else "unknown"
    print(name, row.label, decision, round(score, 5))
'@ | & $python - "$lab/cnn" "$run/model.onnx"
```

The CPU reference prints these values, rounded to five decimal places.

```text
qd03-106.pgm gun_auto gun_auto 0.99984
pp-085.pgm gun_auto gun_semi 0.91072
pp-102.pgm gun_auto unknown 0.00788
```

- [qd03-106](../../../training/games/007_first_light/hud/gallery/index.html#qd03-106) is the original training example. Its expected label and prediction agree.
- [pp-085](../../../training/games/007_first_light/hud/gallery/index.html#pp-085) shows why a high score can be wrong. The winning preset scored 0.91072, but the human label was different.
- [pp-102](../../../training/games/007_first_light/hud/gallery/index.html#pp-102) is a rejected known input. The number 0.00788 is the strongest **known** preset score. The rejection output itself scored about 0.99145.

In the recorded CUDA run, the same three decisions had scores of 0.99985, 0.91134 and 0.00815. The small differences did not change which presets crossed the threshold.

These links open the gallery for the selected release model in a local checkout. If your practice results differ, use your own `metrics.json` as the record of that run.

## Read the confusion matrix

A confusion matrix counts every pair of expected and predicted labels. Each row is a human label. Each column is a model decision. Correct answers lie on the diagonal.

| Expected ↓ / predicted → | Pistol | Automatic | Heavy | Unknown | Examples |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pistol | **31** | 0 | 0 | 0 | 31 |
| Automatic | 1 | **4** | 0 | 1 | 6 |
| Heavy | 0 | 0 | **1** | 0 | 1 |
| Unknown | 1 | 0 | 1 | **48** | 50 |
| **Predictions** | **33** | **4** | **2** | **49** | **88** |

Read across the Automatic row. Of six examples, four were correct, one chose another preset and one produced no match. The Unknown row shows two false activations. Review [extraigx04-055](../../../training/games/007_first_light/hud/gallery/index.html#extraigx04-055) and [extraigx09-009](../../../training/games/007_first_light/hud/gallery/index.html#extraigx09-009) to see the inputs.

### What the numbers mean

| Field | How to calculate it | Example from this run |
| --- | --- | --- |
| Accuracy | All correct decisions divided by all examples | (31 + 4 + 1 + 48) / 88 = 95.45% |
| Support | Number of human labels in one row | 6 Automatic examples |
| Precision | Correct predictions of a label divided by all predictions of that label | The model chose Automatic 4 times and all 4 were right, giving 100%. |
| Recall | Correct predictions of a label divided by all real examples of that label | It found 4 of 6 Automatic inputs, giving 66.67%. |
| F1 | A score combining precision and recall using their harmonic mean | Automatic F1 = 0.80 |
| Macro F1 | The mean of the four label F1 scores, with equal weight | 0.851278 |
| `known_rejected` | Known inputs that received no preset | 1 |
| `unknown_activated` | Inputs labeled Unknown that activated a preset | 2 |

The Heavy row contains only one test example. A single correct decision gives 100% recall, yet a false activation reduces precision to 50%. The class has too little independent evidence for a reliable estimate.

## What this test leaves out

The evaluation starts after a single candidate has been extracted. It does not measure the 1,550 frames without a candidate, finding the game window, the rate of missed icons or the delay before a physical trigger effect. To assess those, collect separate gameplay sessions and compare changes over time.

When planning the next dataset, inspect the errors, collect genuinely different examples and keep a fresh set aside for the next independent test. Keep this report paired with the current model.

**Checkpoint.** You can now distinguish an incorrect preset, a rejected known input and a false activation. Keep `model.onnx`, `history.json` and `metrics.json` together for your records. The app needs the model and its game profile.

[Next · Use the model in DualSenseBridge →](07-use-the-model.md)
