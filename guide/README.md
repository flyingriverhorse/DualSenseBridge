# Visual detection and model training

## Play a supported game

Connect a DualSense, turn on **Xbox mode** and choose the game in **Dynamic triggers**. Enable **Switch triggers automatically for this game in Xbox mode**. Bring the game to the foreground. The [game profile](../profiles/README.md#automatic-feedback-for-any-game) supplies the detection settings.

| What changes on screen | Guide | Worked example |
| --- | --- | --- |
| A bright icon changes shape in a fixed HUD slot | [HUD icons](hud/README.md) | [007 First Light](examples/007_first_light/README.md) |
| A selection wheel opens, changes highlight and closes | [Radial menus](radial/README.md) | [Red Dead Redemption 2](examples/red_dead_redemption_2/README.md) |
| The item held by the character changes | [First-person view](first-person/README.md) | [Portable profile with sample images](../profiles/README.md#a-portable-game-folder) |
| The camera follows a car | [Driving detection](../profiles/README.md#driving-detection) | [007 driving settings](../profiles/007_first_light/profile.json) |

## Add a game

Start with a few screenshots. Look for an area that changes consistently when the controller effect should change.

- **HUD** works when an isolated icon remains readable after the menu closes. [Measure the crop](hud/03-prepare-images.md) and check the grayscale shape before collecting a large dataset. Color-only changes may disappear.
- **Radial** can pause HUD or held-item recognition while browsing. Add [a custom marker and icon reader](radial/README.md#track-a-highlighted-direction) if the wheel itself is the only reliable clue.
- **First-person** uses RGB crops when color and texture matter. [Train from gameplay captures](first-person/README.md#train-a-first-person-model-for-your-game) or supply example images.

The [project starter](starter/new_project.py) creates a separate workspace for each game. Keep screenshots, labels and training runs there. Only package the files required by the desktop profile.

## Inspect a saved result

Open a local gallery in your browser. The galleries run offline and do not send commands to a controller.

- [007 HUD gallery](../training/games/007_first_light/cnn/gallery/index.html) shows how the game frame becomes a grayscale input and a prediction.
- [RDR2 wheel gallery](../training/games/red_dead_redemption_2/cnn/gallery/index.html) separates menu visibility, highlighted direction and trigger output. Step through the four captures to see when the effect changes.
