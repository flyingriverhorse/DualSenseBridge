# Visual detection and model training

## Play a supported game

Connect a DualSense and open the app and game. The bundled profiles for **007 First Light**, **Red Dead Redemption 2** and **Resident Evil Requiem** select Xbox mode and local detection automatically by default. Check **Home** for the last match when the game loses focus. To change the [game profile](../profiles/README.md#automatic-feedback-for-any-game) settings, open **Manage Game Profiles**. Manual selection and the profile editor are under **Advanced Settings**.

| What changes on screen | Guide | Worked example |
| --- | --- | --- |
| A bright icon changes shape in a fixed HUD slot | [HUD icons](hud/README.md) | [007 First Light](examples/007_first_light/README.md) |
| A shortcut flashes and the equipped icon disappears after a swap | [Shortcut HUD](../profiles/README.md#shortcut-hud) | [Resident Evil Requiem](../profiles/resident_evil_requiem/README.md) |
| A selection wheel opens, changes highlight and closes | [Radial menus](radial/README.md) | [Red Dead Redemption 2](examples/red_dead_redemption_2/README.md) |
| An evenly divided wheel highlights one entry in color | [Configure the marker](radial/README.md#track-a-highlighted-direction) | [A working JSON and PNG example](examples/colored_wheel/README.md) |
| The item held by the character changes | [First-person view](first-person/README.md) | [Portable profile with sample images](../profiles/README.md#a-portable-game-folder) |
| The camera follows a car | [Driving detection](../profiles/README.md#driving-detection) | [007 chase camera and trigger feedback](examples/007_first_light/chase.md) |

## How the app loads a game

[![Shared effects, game folders and personal settings feed the active controller profile](diagrams/profile-loading.svg)](diagrams/profile-loading.svg)

[profiles/profiles.json](../profiles/profiles.json) defines shared L2 and R2 presets. To add a game, put its executable names, detector settings and preset references in `profiles/<game>/profile.json`. The app discovers these folders at startup. See [how local and bundled files interact](../profiles/README.md#where-the-settings-come-from).

## Diagram index

Open an SVG to read it at full size. Download the matching source to edit shapes, text and connectors in draw.io.

| Question | View | Edit |
| --- | --- | --- |
| 01 · Which settings reach the controller? | [Profile loading](diagrams/profile-loading.svg) | [draw.io](diagrams/profile-loading.drawio) |
| 02 · How do screenshots become a model? | [Training and export](diagrams/model-training.svg) | [draw.io](diagrams/model-training.drawio) |
| 03 · When does a HUD match change the effect? | [HUD inference](diagrams/hud-inference.svg) | [draw.io](diagrams/hud-inference.drawio) |
| 04 · Which pixels did the 007 model see? | [007 HUD example](diagrams/007-hud-example.svg) | [draw.io](diagrams/007-hud-example.drawio) |
| 05 · What happens when a wheel closes? | [Radial menu decisions](diagrams/radial-menu.svg) | [draw.io](diagrams/radial-menu.drawio) |
| 06 · How do I measure a wheel and label its icons? | [Colored wheel setup](diagrams/wheel-calibration.svg) | [draw.io](diagrams/wheel-calibration.drawio) |
| 07 · Why can a direction have no effect? | [RDR2 wheel example](diagrams/rdr2-wheel-example.svg) | [draw.io](diagrams/rdr2-wheel-example.drawio) |

## Add a game

Start with a few screenshots. Look for an area that changes consistently when the controller effect should change.

- **HUD** works when an isolated icon remains readable after the menu closes. [Measure the crop](hud/03-prepare-images.md) and check the grayscale shape before collecting a large dataset. Color-only changes may disappear.
- **Radial** can pause HUD or held-item recognition while browsing. When only the wheel shows the item, try [a color, sector labels and sample images](examples/colored_wheel/README.md) before writing a custom reader.
- **First-person** uses RGB crops when color and texture matter. [Train from gameplay captures](first-person/README.md#train-a-first-person-model-for-your-game) or supply example images.
- **Driving** checks the center of the game window. Start with the [built-in detector](../profiles/README.md#driving-detection). If it loses your vehicle during turns, [train a classifier](driving/README.md) and add it to your game's folder.

The [project starter](starter/new_project.py) creates a separate workspace for each game. Keep screenshots, labels and training runs there. Only package the files required by the desktop profile.

## Inspect a saved result

Open a local gallery in your browser. The galleries run offline and do not send commands to a controller.

- [007 HUD gallery](../training/007_first_light/gallery/index.html) shows how the game frame becomes a grayscale input and a prediction.
- [007 chase gallery](../training/007_first_light/gallery/index.html#chase) shows why the same frame can start with driving feedback off and keep it on later.
- [RDR2 wheel gallery](../training/red_dead_redemption_2/gallery/index.html) separates menu visibility, highlighted direction and trigger output. Step through the four captures to see when the effect changes.
- [Requiem weapon swap gallery](../training/resident_evil_requiem/gallery/index.html) compares the shortcut and equipped HUD on the same frames. Choose **Old icon** to inspect a disagreement or **HUD hidden** to see how the app remembers the last weapon.
