# Automatic wheel stress test

This is a geometry check. It uses no learned weights and trains no model.

For a replay with real screenshots, see the [RDR2 training and wheel replay](../../games/red_dead_redemption_2/cnn/README.md).

1. [replay.py](replay.py) opens the [435 saved backgrounds](../../games/007_first_light/cnn/screenshots/) in file name order. It sends a centered square from each screenshot to the [desktop detector](../../../src/detection/radial.py).
2. [fixture.py](fixture.py) draws a second, simulated view for each frame. It adds 4 to 12 segments, changes the angle, size, highlight and transparency, then compresses the result as JPEG. Seed `4511` fixes the drawing sequence.
3. The replay scores every image independently. It lists the files where a plain background looked like an open menu or an overlay was missed. The generated images stay in memory.

Use the [training environment](../../README.md#check-the-saved-models) and run this command.

```powershell
build/cnn/Scripts/python.exe -m training.experiments.radial_menu.replay
```

The [initial run](baseline.json) used detector revision `c0d69d2`. It detected 430 of 435 overlays and flagged 0 of 435 plain backgrounds. Pillow and OpenCV versions can slightly change edge pixels. The two sets share backgrounds. This measures sensitivity to the drawing style in the fixture. A real game can shift a wheel, omit some dividers or draw a softer rim. Evaluate those cases separately with actual gameplay images.

[Desktop tests](../../../tests/test_radial.py) also check changing highlights, the two closed frames required to resume detection and circular shapes that should be ignored.
