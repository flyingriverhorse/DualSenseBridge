# Automatic radial menu detection

[All guides](../README.md) · [HUD icons](../hud/README.md) · [Held item view](../first-person/README.md) · [RDR2 walkthrough](../examples/red_dead_redemption_2/README.md)

## Choose what the wheel should do

| What the game displays | How to build the profile | What changes the effect |
| --- | --- | --- |
| A readable HUD or held item after the wheel closes | Enable a visibility check alongside that source | Fresh gameplay observations |
| Icons only visible inside the wheel | Supply a [marker layout and PNG samples](../examples/colored_wheel/README.md) | A stable highlighted icon followed by closure |
| A position or a mode with several possible items | Report the direction only | No item preset follows from a position alone |

Most games can use the first approach. The [RDR2 example](../examples/red_dead_redemption_2/README.md#2-compare-two-positions) shows why the other two cases matter.

## During play

RDR2 starts automatically by default. For a custom profile, check Xbox mode and the per-game switch under **Manage Game Profiles**. The game profile supplies its detectors. You can leave **Button rules** off. You never have to record the menu, mark a region, pick a highlight color or enter a preset for a wheel position.

![Automatic held item and menu detection in an example profile](../../docs/screenshot-feedback-auto.png)

For a profile with **Switch triggers from highlighted wheel icons**, keep the intended icon highlighted briefly before closing. Two matching open captures and two closed captures confirm the preset. The previous effect remains active while browsing. Cancelling can trigger the same sequence. If you see a position but no effect, check the active tab, icon switch and **Last match**.

For a profile that reads the equipped item after closure, suppose your character is holding a scanner and you open the menu to switch to melee.

| What happens in the game | What happens to the effect |
| --- | --- |
| The wheel opens | Item detection pauses. The scanner effect stays active. |
| You browse several entries | The highlight can move freely. The effect stays the same. |
| You select melee and the game shows the character wearing the recognized gloves | Two fresh matches select the gloves' effect, such as `melee_hits`. |
| You cancel and still hold the scanner | The scanner is recognized again and keeps its effect. |
| A different item occupies the same sector next time | The newly equipped item supplies its own effect. |
| No known item or HUD icon appears | After a short grace period the configured idle effect or base profile takes over. |

Profiles without a wheel icon matcher need a visible HUD icon or recognizable held item after the wheel closes. If **Radial menu** is absent from **Automatic feedback**, the current game profile does not include that method.

## How visibility pauses item recognition

The app looks at the center square of the foreground game window. It checks for a prominent circular rim and several lines that divide the outer ring. This works independently of the wheel's colors and the selected entry. A profile can also provide its own region or outline for a different layout.

[![How the app confirms a wheel icon or checks the equipped item after closure](../diagrams/radial-menu.svg)](../diagrams/radial-menu.svg)

[Edit this diagram in draw.io](../diagrams/radial-menu.drawio)

The second closed frame can supply the first fresh item observation. A previous effect can remain active for up to one more second during the equip animation. With menu detection active, a confirmed held item takes priority if the HUD still shows the previous icon. The HUD can supply the match on its own. Recognition continues during ordinary gameplay, including item changes made outside the menu.

## For game profile authors

### Start with a centered wheel

1. Follow [Python setup](../hud/01-setup.md#set-up-python-once). Choose one of the commands below from the repository root. Each creates a new workspace. Change the example folder name to a unique game ID.
2. Set `exe` in the generated `cnn/config.json` to the process that owns the game window. Set `region` there to the **gameplay item** area. The wheel has its own area.
3. Finish the [HUD workflow](../hud/README.md) or [first-person workflow](../first-person/README.md#train-a-first-person-model-for-your-game) for the item source. Use screenshots taken after the menu disappears to label equipped items.
4. Inspect the exported `profile.json`. Check the radial block below. Place the game folder under `profiles/` beside the executable and restart the app.

```powershell
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
$projects = Join-Path $HOME "DualSenseBridge-training"
# HUD icon plus wheel
& $python guide/starter/new_project.py (Join-Path $projects "my_hud_game") --radial-menu
# Held item plus wheel
& $python guide/starter/new_project.py (Join-Path $projects "my_rgb_game") --first-person --radial-menu
```

The flag adds `"radial_menu": true` to the training configuration. Packaging writes this value under `detection.radial` in the game profile.

```json
{
  "enabled": true
}
```

The default menu check requires no extra model, menu image or labeled sectors. Pair it with `hud` or `detection.equipment`. This visibility check only runs alongside an item source. The [complete folder example](../../profiles/README.md#a-portable-game-folder) uses two packaged item images.

- **Centered wheel with a clear rim and dividers.** Start with the default detector. Check multiple open and closed scenes, including other circular overlays and busy backgrounds.
- **Off-center wheel.** A game profile can specify `region` as `[left, top, width, height]` in fractions of the game window. The wheel should be centered inside that rectangle.
- **Distinctive fixed artwork.** An optional `reference` such as `visuals/wheel.png` and its `region` use outline matching. The optional `open_threshold` defaults to `0.48`. Test the reference against different backgrounds. Earlier references still work. Old slot and highlight settings are ignored.
- **Moving, incomplete or irregular menus.** The geometry check can miss them. Test the game's actual UI before distributing a profile. If the menu is missed, ordinary HUD and held item detection continue to run.

### Use a game-specific menu model

For menus with uneven or missing outlines, a profile author can include a trusted binary RGB classifier beside the game profile. The player needs no extra setup. This example reads a square area near the center of the game.

```json
{
  "enabled": true,
  "region": [0.29, 0.155, 0.42, 0.75],
  "model": "menu.onnx",
  "input_size": [64, 64],
  "open_threshold": 0.85
}
```

Use this block under `detection.radial`. Leave out `reference` when using a model. The default region is a centered square. The model accepts one RGB image divided by 255, in channel-first order. It must output two logits in the order **open, closed**. Use the same input width, height, region and threshold used in evaluation. The model's default threshold is 0.85. It can only pause item recognition. The separate HUD or first-person model still determines the item after the menu closes.

The [RDR2 wheel replay](../../training/games/red_dead_redemption_2/cnn/README.md) includes screenshots, the original training settings and a test for cropped windows. Test the overlay against inventory pages and full-screen maps as well as gameplay.

### Track a highlighted direction

See the [wheel measurement diagram](../diagrams/wheel-calibration.svg) for a profile with equal sectors and the [RDR2 comparison](../diagrams/rdr2-wheel-example.svg) for a game with a mode symbol.

For an evenly divided wheel, start with the [colored wheel example](../examples/colored_wheel/README.md). Set `detection.radial.marker` to an object containing the highlight color and clockwise direction names. The same reader supports 3 to 16 sectors, a rotated first sector and a configurable ring radius. It runs after the ordinary geometry check, a reference match or a menu model.

With just a marker, the app reports the last stable direction. Add `samples` to the radial settings to identify icons and switch effects. The app extracts templates from full game-window screenshots on startup of the detector. No separate application build or icon training run is required. Test unfamiliar icons and menu tabs before enabling automatic switching.

### Recognize a menu with a special tab layout

The [RDR2 profile](../../profiles/red_dead_redemption_2/profile.json) adds three optional settings to `detection.radial`.

- `model_region` is the model input rectangle **inside the capture**, in fractions of its width and height. The desktop captures the centered square once. The smaller region keeps the original CNN framing while the full square retains the tab heading.
- `marker` set to `red_arc` enables the [cursor reader](../../src/games/red_dead_redemption_2.py) for an eight-way wheel with a bright first tab. It uses the brightness of the banner and the red outer arc. The menu model must confirm that the wheel is open first.
- `icons` enables matching against `wheel_icons.npz` beside the menu model. This requires the red arc reader. The switch in **Automatic feedback** lets players keep only direction tracking.

This mode can run without a HUD or held item source. It reports a direction after two matching highlights and two closed frames. A preset also needs two matching icon readings. Changing tabs or losing focus clears a pending choice. Leaving the wheel can mean either selection or cancellation. Only use `red_arc` with that specific layout.

### When a custom reader is needed

Unequal wedges, moving centers or a tab indicator that changes the meaning of the same icon may require a new reader. First check whether HUD recognition after closure can solve the problem.

1. Save examples from separate play sessions. Include a closed view, every tab, mode symbols, two icons sharing one sector and the same icon at different scales. Record visibility, tab, direction and expected preset separately. Leave the preset blank when the UI only selects a mode.
2. Evaluate visibility first. If you need a CNN, label open and closed frames and reserve entire sessions for testing. The starter flag enables geometry only. The [RDR2 trainer](../../training/games/red_dead_redemption_2/cnn/train.py) illustrates a binary model with its own data and crop.
3. In `src/games/<game>.py`, implement a reader with the [existing interface](../../src/games/red_dead_redemption_2.py). Its `read(image)` receives the full menu capture after visibility passes. Validate the tab, locate one unambiguous highlight, then compare the selected graphic. Return `(direction, preset)`, `(direction, None)` for a known position alone, or `(None, None)` when the tab or marker is unclear.
4. Register the reader under a distinct key in [wheel_reader](../../src/games/vision.py). Set `marker` to that key and enable `icons` only when the game supplies the required data. A new Python reader needs a new application build. A profile alone cannot add executable code.
5. Keep visibility and timing in [radial.py](../../src/detection/radial.py), normalized template matching in [wheel_marker.py](../../src/detection/wheel_marker.py) and source priority in [manager.py](../../src/detection/manager.py). A reader should never write controller reports directly.

## Check the finished profile

| Try this | Check this result |
| --- | --- |
| Open the wheel and browse several positions | The active effect stays steady. |
| Hold a supported choice and close | The effect changes only after closure and a confirmed match. |
| Change the final icon at the last instant | An earlier stable icon cannot become the new selection. |
| Switch to an unrelated tab | No new item preset comes from that tab. |
| Switch windows during selection | The pending selection clears. |
| Test maps, circular overlays, a second resolution and a cropped window | Record false openings and missed menus separately from incorrect icons. |

Run these checks from the repository root. The [geometry replay](../../training/experiments/radial_menu/README.md) uses generated wheels on existing backgrounds. The tests cover the documented profile settings, transitions and reviewed RDR2 frames. Repeat the table above in your own game before distributing a profile.

```powershell
build/cnn/Scripts/python.exe -m training.experiments.radial_menu.replay
build/cnn/Scripts/python.exe -m pytest -q tests/test_radial.py tests/test_profile_examples.py tests/test_wheel_marker.py tests/test_profile_wheel.py
```
