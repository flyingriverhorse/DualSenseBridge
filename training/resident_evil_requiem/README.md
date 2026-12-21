# Resident Evil Requiem recognition

The [game profile](../../profiles/resident_evil_requiem/profile.json) combines two visual sources. Each uses a different crop of the game client. The desktop app needs only the game profile folder.

## Inspect a weapon swap

Open the [offline gallery](gallery/index.html) or select **Weapon swap** on the [gallery home page](../../index.html). Compare **Both**, **Shortcut only** and **HUD only** without moving the timeline. At 30.50 s the shortcut selects MSBG 500 while the equipped HUD still shows Alligator Snapper. At 31.08 s the shortcut switches to Gal. Choose **HUD hidden** to see the retained effect.

The [42 reviewed frames](screenshots/) come from [the shortcut tutorial](https://www.youtube.com/watch?v=A5zCQ2NYb1w&t=30s), frames 1800 through 2005 at a stride of five in the 60 FPS recording. The [gallery builder](make_gallery.py) processes the saved WebP frames through three independent desktop sessions. The highlighted regions come from the profile. The two individual readings remain visible for comparison even when an input is disabled or temporarily ignored. The [weapon library](gallery/index.html#weapons) also shows the training input nearest each class mean and the profile's shortcut examples.

Run `python -m training.resident_evil_requiem.make_gallery --pages build/requiem-gallery` with a fresh destination to review a standalone export. After reviewing changes, omit `--pages` to refresh the local `gallery/records.js`. The [combined exporter](../make_site.py) rebuilds the viewer under `re9/`. Raw video, model weights and the full training dataset stay out of Pages.

## Equipped weapon CNN

[review.npz](hud/review.npz) contains 5,199 prepared 40 × 20 edge maps, numeric labels and the ordered class names. The last label is the rejection class. It includes frames with hidden icons, scenery, displaced glyphs and other items. The input count includes resampling and augmentation. Nearby video frames are correlated.

The primary source was [All Weapons](https://www.youtube.com/watch?v=4fc1LDbG4Mg), with additional labeled examples from [Best Weapons](https://www.youtube.com/watch?v=VGBEDTHnN3k), [Grace's weapons](https://www.youtube.com/watch?v=9SjTGuZOQ50) and [the Insanity weapon comparison](https://www.youtube.com/watch?v=YGSVvJoqWus). Background patches also came from [combat gameplay](https://www.youtube.com/watch?v=0rE2RSRQXGE), [Raccoon City](https://www.youtube.com/watch?v=Aum_pvkOL28) and [reload animations](https://www.youtube.com/watch?v=XI90HrSe3pc). Weapon names follow the in-video titles and the [weapon reference](https://gamefaqs.gamespot.com/ps5/473093-resident-evil-requiem/faqs/82432/items).

At 1920 × 1080 the equipped crop begins at (1640, 852) and measures 248 × 200. The [game extractor](../../src/games/resident_evil_requiem.py) checks for strokes in the ammo area, then extracts edges from a smaller rectangle that accommodates both Leon and Grace. The number itself stays outside the model input. The CPU CNN has 18 weapon outputs and one rejection output. The live profile accepts a weapon at 0.99 or higher.

Use the [training environment](../../.github/CI.md) from the repository root and choose a fresh output directory.

```powershell
python -m training.resident_evil_requiem.hud.train build/requiem-practice
python -m pytest -q training/resident_evil_requiem tests/test_shortcuts.py
```

The first command trains from the prepared data and writes a practice ONNX file. The tests check the installed profile and its class order. Verify new recordings before replacing the packaged model.

## Shortcut icons

The [source manifest](shortcuts.csv) records the timestamp, frame and observed slot for each reference image. The slot is useful for finding the example in a recording. The runtime never reads this manifest.

The shortcut crop begins at (1096, 424) and measures 768 × 432 at 1080p. The reader checks the central direction indicator, then the four edges of both candidate boxes. It compares the selected 128 × 58 tile against all [examples](../../profiles/resident_evil_requiem/visuals/) with normalized edge correlation. The ammunition area is masked. A score below 0.85 or a margin below 0.035 gives no weapon.

Samples came from [the shortcut tutorial](https://www.youtube.com/watch?v=A5zCQ2NYb1w&t=29s), [the spider fight](https://www.youtube.com/watch?v=UudfxfcZVe0), [the elite guards fight](https://www.youtube.com/watch?v=NslDpLbzmjc), [the launcher demonstration](https://www.youtube.com/watch?v=w_DE3NU1DhE) and the two weapon comparisons above. The Stiri has two examples. To add an example, use the tile returned by `locate`, obscure the ammunition count and add a name, preset and PNG path under `detection.shortcuts.samples`. The library has no direction labels.

### Checking Matilda IMP and Ghost Grudge

The [Matilda IMP reference](https://www.youtube.com/watch?v=_bOLOYFeTPY&t=241s) comes from Right 1. The [Ghost Grudge reference](https://www.youtube.com/watch?v=desoHovkLGU&t=71s) comes from Left 1. Both equipped icons agreed with the labels. These examples extend the shortcut library without changing the CNN.

The [regression crops](shortcuts/checks/) come from two other recordings at 1920 × 1072. Both weapons appear in Down 1. The [handgun comparison](https://www.youtube.com/watch?v=8bLBUfkk47M&t=653s) supplies frames 39174 and 39179 for Matilda IMP. The [magnum comparison](https://www.youtube.com/watch?v=7U9s2yOqXP0&t=29s) supplies frames 1751 and 1756 for Ghost Grudge. Tests replay each pair with only the shortcut reader enabled.

## Offline replay

Run the [video checker](replay.py) on a local recording from the repository root. It prints source and weapon changes without opening the desktop app or touching controller settings.

```powershell
python -m training.resident_evil_requiem.replay training/resident_evil_requiem/raw/videos/A5zCQ2NYb1w.mp4
```

The tutorial supplied shortcut templates and [equipped HUD checks](hud/checks/). It was excluded from CNN fitting. At approximately 12 observations per second, the combined reader switched to MSBG 500 at 30.25 s and Gal at 31.08 s. The last effect survived the HUD fade. This sequence repeated at five resampled 16:9 heights from 720 to 2160 pixels. These are resizes of one recording. [Additional gameplay](https://www.youtube.com/watch?v=NBvOtCh7os4) exercised weapon changes with the lower HUD hidden.

[Application tests](../../tests/test_shortcuts.py) cover reassignment across all eight positions, conflicting icons, focus loss and fallback. The Grace checks use frames from a recording also used for training. These checks are regression examples and do not estimate accuracy across all game sessions.
