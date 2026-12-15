# 4. Split by session and build the dataset

[Guide](README.md) · [Previous · Prepare an image](03-prepare-images.md) · [Next · Train and export](05-train-and-export.md)

You now have full screenshots, a label for each useful frame and a region that produces clear masks. Decide which examples can teach the network and which will measure its performance.

## Give every session one job

| Split | Who uses it | What it answers |
| --- | --- | --- |
| `train` | PyTorch updates the network weights from these examples. | Can the network learn the patterns? |
| `validation` | The trainer compares epochs and checks the exported model against PyTorch. | Which version should we keep? |
| `test` | You evaluate the final choice on held-out sessions. | Does the choice work on new examples? |

Two frames a second apart can have almost identical pixels. If you train on the first and test on the second, your score may look excellent even if the model fails in a new recording. This is called **data leakage**. Keep the whole recording in one split. Group related uploads or edited copies under the same session ID. A checksum catches an exact copy, but it does not recognize two similar moments in a video.

Open `splits.csv`. Use the same session IDs as in `labels.csv`. The following lines match the small format example in [step 2](02-gather-and-label.md).

```csv
session,split
session_a,train
session_b,validation
session_c,test
```

For a larger dataset, assign several independent sessions to each split. With ten similar sessions you might start with six for training, two for validation and two for testing. Check the actual number of frames **per label**. Sessions can vary in length and some actions can be rare. There is no required percentage.

- Every session used by the labels needs one assignment. Use the exact spelling `validation`.
- All three splits must have examples. The training split must include every configured preset and `unknown`.
- Try to cover each label in validation and test as well. If a class has no examples in a split, you cannot tell how often that split misses the class.
- Settle the split before comparing models. If you repeatedly use test failures to tune the model, collect a fresh test session for the final measurement.

## Prepare and audit all images

Run from the training project, with `$python` from [step 1](01-setup.md). The first command uses your two CSV files and `cnn/config.json`. The second command independently repeats the extraction and checks the saved files.

```powershell
& $python -m cnn.local prepare
if ($LASTEXITCODE) { throw "Fix the indicated input before training." }
& $python -m cnn.prepare screenshots --audit
if ($LASTEXITCODE) { throw "Review the original screenshots and prepared files." }
```

The local command joins each filename to its session, split and human label. It processes only the listed images. Extra screenshots are left alone. It writes to a temporary directory, rejects duplicate sources and identical PGM grids, and verifies the results before moving the dataset into `cnn/`.

| New file | What it records |
| --- | --- |
| `cnn/images/a01.pgm` | The 40 × 20 grid for one example. The stem comes from its original filename. |
| `cnn/csv/samples.csv` | One row per grid with its original file, label, session, split, location and checksums |
| `cnn/csv/config.sha256` | A fingerprint of the exact settings used to build the dataset |

A **SHA-256 checksum** is a short way to identify the contents of a file. If any byte changes, you should expect a different checksum. The audit opens the original again, repeats the crop, checks its position and threshold and compares the rebuilt PGM with the stored one. It cannot verify that a person chose the correct label.

## Check the result

```powershell
$samples = Import-Csv cnn/csv/samples.csv
$samples | Group-Object split, label | Format-Table Name, Count -AutoSize
$samples | Select-Object -First 1 | Format-List
$samples | Group-Object session |
    Where-Object { ($_.Group.split | Sort-Object -Unique).Count -gt 1 }
```

Check that the counts fit your plan. The last command should return no sessions. Inspect a few PGMs from every class with the [text preview](03-prepare-images.md#see-exactly-what-the-network-will-receive) by assigning a path such as `cnn/images/a01.pgm` to `$preview` first. Include hard examples in this review.

## Fix a preparation error

| Message or symptom | What to do |
| --- | --- |
| No single component | Preview that frame. Adjust the common region if it missed the icon, or set the frame aside and omit its row. Record how often extraction fails. |
| Duplicate image ID | Rename one original so the two filename stems differ, then update the worksheet. |
| Duplicate original or grid | Keep one representative. If two actions produced the same grid, check if shape alone can distinguish them. |
| Missing label or session | Check the case of the IDs against `cnn/config.json` and `splits.csv`. |
| Settings or selection changed | Keep the old run for comparison. Prepare a [fresh revision](07-use-the-model.md#train-another-version-or-another-game) with the corrected inputs. |

A failed first preparation lets you correct the worksheet and retry. After preparation succeeds, the starter protects `cnn/images/` and `cnn/csv/` from replacement. To verify an existing dataset, run just the audit command. Keep the original frames alongside the prepared inputs.

**Checkpoint.** You have a verified grid for each selected row and independent sessions for training, validation and testing. Save a copy of the input tables with the project so you can explain any future score.

[Next · Train on CPU or GPU →](05-train-and-export.md)
