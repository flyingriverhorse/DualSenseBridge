# 2. Gather and label images

[Guide](README.md) · [Previous · Project setup](01-setup.md) · [Next · Prepare an image](03-prepare-images.md)

Start inside the workspace you created in step 1. This folder contains an empty `screenshots/` directory and two CSV files. The goal is to build a collection of representative game frames with human labels.

## Plan the collection

A **session** is a group of closely related frames. It can be a recording, a run through one area or a guide from one publisher. Keep frames from the same recording together, even if you cut out different parts of the video.

| Capture | Why it matters |
| --- | --- |
| The active icon for every action you want to detect | The model needs examples of each feedback group. |
| The same action in different scenes, lighting conditions and sessions | This helps reveal whether the model relies on a particular background. |
| Clear but irrelevant shapes near the active slot | They teach the `unknown` decision so the app can avoid unwanted feedback. |
| Frames with no icon, overlapping icons or a hidden HUD | Keep these for checking the extractor. A frame without a usable crop cannot become a CNN input. |

Plan at least three independent sessions so you can set aside training, validation and test data. Aim to cover every class in each split. Three sessions are enough to illustrate the mechanics, but the useful sample count depends on the game's variety. Collect different situations before collecting hundreds of adjacent frames.

## Collect full game frames

1. Decide which states have different visible shapes. Map each state to the preset ID you chose in `cnn/config.json`.
2. Keep the HUD layout stable while learning the pipeline. Capture the full game client area, without desktop borders, the taskbar or a second monitor.
3. Save a frame when the icon is visible and clear. Take examples across separate play sessions. If working from a video, select different moments instead of every video frame.
4. Save the original images in `screenshots/`. Use a short filename with lowercase letters, digits, hyphens or underscores and an extension of `.png`, `.jpg`, `.jpeg` or `.webp`.
5. Give every file a unique stem. For example, `a01.png` and `a01.jpg` would both produce `a01.pgm`. Prefer a new ID such as `a02.jpg`.
6. If you have permission to use external images, keep a separate source log with the original page, image address, publisher and date. Use the same session ID for related material. Check the HUD layout against your captures.

Only include images you are allowed to use. Check for player names, chat or account details before sharing a dataset. The local starter uses filenames and session IDs. It never needs a public address for a private screenshot.

To list the images and find exact copies, run the following in PowerShell.

```powershell
$frames = Get-ChildItem -LiteralPath screenshots -File
$frames | Select-Object Name, Length
$frames | Get-FileHash -Algorithm SHA256 |
    Group-Object Hash | Where-Object Count -gt 1 |
    ForEach-Object { $_.Group.Path }
```

If the last command prints a group of paths, those originals are byte-for-byte copies. Keep one representative in your label worksheet. Different original files can still produce identical grids. The preparation step checks those too.

## Make the label worksheet

Open `labels.csv` in a text editor or spreadsheet. Keep the existing header. Each row means one screenshot, one session and one expected feedback decision. Save as UTF-8 comma-separated text.

For a large collection, you can have PowerShell list the filenames in a **separate draft**. Run this from the project directory. It leaves the original worksheet alone and refuses to replace an existing draft.

```powershell
Get-ChildItem -LiteralPath screenshots -File |
    Where-Object { $_.Extension -in ".png", ".jpg", ".jpeg", ".webp" } |
    Sort-Object Name |
    ForEach-Object { [PSCustomObject]@{file = $_.Name; session = ""; label = ""} } |
    Export-Csv -LiteralPath "labels-draft.csv" -NoTypeInformation -Encoding UTF8 -NoClobber
```

Fill the two empty columns for each image you want to use. Copy the completed rows into `labels.csv`, keeping just one header. Omit any image you set aside.

Here is a **format example** using the two preset IDs from step 1. Use your actual filenames and the preset IDs for your game. These nine rows illustrate the layout only.

```csv
file,session,label
a01.png,session_a,investigate
a02.png,session_a,charge_hold
a03.png,session_a,unknown
b01.png,session_b,investigate
b02.png,session_b,charge_hold
b03.png,session_b,unknown
c01.png,session_c,investigate
c02.png,session_c,charge_hold
c03.png,session_c,unknown
```

**What should count as unknown?** Use `unknown` when you can see an extracted shape and are confident that no preset should activate. If there is no shape to extract, leave that frame out of `labels.csv`. If you cannot decide which effect should apply, set the frame aside for another review. The label describes the intended result, independent of the model's current prediction.

A display name such as `Inspect` is for a person reading the profile. A label such as `investigate` is the actual preset ID used by the app. Copy it exactly, including underscores.

## Review the worksheet before processing

```powershell
$labels = Import-Csv labels.csv
$labels | Group-Object session, label | Format-Table Name, Count -AutoSize
$labels | Where-Object { -not (Test-Path -LiteralPath (Join-Path "screenshots" $_.file)) }
$labels | Group-Object file | Where-Object Count -gt 1 | Format-Table Name, Count
```

The first table should show useful examples for each action across the sessions. The last two commands should print no missing files or repeated names. Check several examples visually. Label consistency matters as much as the total number of images.

**Checkpoint.** You have full game frames and a worksheet. There are no trained weights yet. The next step checks whether OpenCV can turn your icons into distinct inputs before you process the whole collection.

[Next · Measure the region and make a PGM →](03-prepare-images.md)
