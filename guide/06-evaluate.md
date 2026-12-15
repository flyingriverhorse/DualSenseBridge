# 6. Evaluate the exported model

[Guide](README.md) · [Previous · Train](05-train-and-export.md) · [Next · Use the model](07-use-the-model.md)

The training history tells you how PyTorch learned. Now check the actual ONNX file in OpenCV. This uses the same class order, image format and acceptance rule as the desktop app.

## Write the report

Run this in your project after [choosing a run](05-train-and-export.md#choose-a-device). If you reopened PowerShell, restore `$repo`, `$python`, `$project` and `$game` in [step 1](01-setup.md#resume-later), then set `$run` and `$model` for the export you want. You can evaluate a GPU export with the CPU environment.

```powershell
& $python -m cnn.evaluate --model $model --write
if ($LASTEXITCODE) { throw "Evaluation failed. Check this run and the prepared grids." }
$report = Get-Content (Join-Path $run "metrics.json") -Raw | ConvertFrom-Json
$report.labels
$report.splits.test | Select-Object correct, count, accuracy, macro_f1, known_rejected, unknown_activated
$report.splits.test.classes | ConvertTo-Json -Depth 4
$report.splits.test.errors | Format-Table file, expected, predicted -AutoSize
```

The evaluator reads all three splits. The `--write` flag saves `metrics.json` beside the chosen model. Without this flag it only prints the results. Keep the report with `history.json` and `model.onnx` so you can identify the exact weights, samples and settings.

## Understand a decision

The classifier converts the raw scores to fractions that add up to one using **softmax**. It finds the highest score among known presets. A score of **0.80 or higher** selects that preset. Anything lower returns no match, recorded as `unknown`. This also covers a winning `unknown` output. A score is the network's confidence for one grid. It does not measure overall accuracy.

Run this example to inspect the first test grid in your project. The code displays the original filename, its human label, the model's decision and the best known preset score.

```powershell
@'
import sys
from pathlib import Path
from cnn import data
from src.detection.hud_cnn import CnnModel

settings, labels = data.configuration(data.ROOT)
row = next(r for r in data.read_records(data.ROOT) if r.split == "test")
model = CnnModel(Path(sys.argv[1]), settings["classes"])
item, score = model.classify(data.read_grid(data.ROOT, row))
decision = item["preset"] if item else data.UNKNOWN
print("Outputs in order", labels)
print(row.file, "expected", row.label, "predicted", decision, "best known score", round(score, 4))
'@ | & $python - $model
```

## Read the numbers

The **confusion matrix** is a table of counts. Rows are the expected labels and columns are the model's decisions. Both use the order printed by `$report.labels`. Below is a small **invented example for the calculation**. Your report contains your own labels and counts.

| Expected ↓ / Predicted → | Inspect | Charge | Unknown |
| --- | ---: | ---: | ---: |
| Inspect | 8 | 1 | 1 |
| Charge | 0 | 5 | 1 |
| Unknown | 1 | 0 | 3 |

| Measure | How to read it in this example |
| --- | --- |
| `count` and `correct` | The table has 20 examples. Its diagonal has 8 + 5 + 3 = 16 correct decisions. |
| `accuracy` | 16 / 20 = 80% overall. A common class can conceal poor results on a rare one. |
| `support` | There are ten real Inspect examples, the total of its row. |
| `precision` | The model chose Inspect nine times. Eight were correct, giving 8 / 9. |
| `recall` | The model found eight of the ten actual Inspect examples, giving 8 / 10. |
| `f1` | F1 combines precision and recall. For Inspect it is 2 × 8 / (10 + 9), about 0.842. |
| `macro_f1` | The mean of the per-label F1 values, including Unknown. Every label gets the same weight. |
| `known_rejected` | Two known actions were missed. Look down the last column, excluding the corner. |
| `unknown_activated` | One irrelevant shape triggered an effect. Look across the bottom row, excluding the corner. |

Check the support as well as the score. A class with zero true examples has no evidence for recall in that split. This evaluator reports zero for an undefined ratio.

## Trace a wrong prediction back to the screenshot

```powershell
$mistakes = $report.splits.test.errors
Import-Csv cnn/csv/samples.csv |
    Where-Object { $_.name -in $mistakes.file } |
    Select-Object name, file, session, label, x, y, width, height, threshold
```

Open the listed `file` in `screenshots/`. Compare the original with its `name` in `cnn/images/` using the [grid preview](03-prepare-images.md#see-exactly-what-the-network-will-receive). Was the expected label right? Was the icon cropped correctly? Can a person tell the classes apart from these two masks alone?

- **Training scores high and validation low.** Check whether training examples cover enough different sessions. Collect more views of the weak classes.
- **Unexpected effects on irrelevant icons.** Review `unknown_activated` and gather more varied `unknown` examples from new training sessions.
- **Different actions collapse into the same mask.** Revisit the region and class definitions. If the distinction depends on color, these masks may lack the information you need.

**What this test covers.** These scores count prepared grids. Keep a separate count of frames where extraction failed or picked the wrong shape. A model can score well on accepted inputs and still miss most live frames. For a useful field check, record intended actions, successful crops, correct switches, missed switches and unwanted activations during a new play session.

**Checkpoint.** Review the mistakes before deciding to use the export. For another iteration, keep your current run and collect independent test material if the test results informed your changes.

[Next · Package and try the model →](07-use-the-model.md)
