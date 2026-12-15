# Automatic feedback for each game

DualSenseBridge discovers `profiles/<game>/profile.json` on startup. [007 First Light](007_first_light/README.md) is the only game included in 0.4.0. Other games can have their own visual settings, examples and optional models. You can set them up in the app without writing JSON.

## Automatic feedback for any game

1. Open **Dynamic triggers**. Select the game process with **Browse…** or **Last game**. You can also use **Profile editor → Game .exe → Automatic feedback…**.
2. In **Automatic feedback**, pick the visual sources that fit this game. Set up a source first if its checkbox is grey. The **Button rules** page is optional.
3. For calibration, choose **Open screenshot…** with an image of the whole game window or **Capture in 5 s** and switch to the running game. Leave out desktop borders and unrelated windows. Use **Test screenshot…** to check a different frame. Only **Save** commits the dialog's settings.
4. Connect a DualSense, turn on **Xbox mode** and enable **Switch triggers automatically for this game in Xbox mode**. Bring the game to the foreground. The app watches the chosen areas and applies effects as you play. You can check the last match by returning to the app.

| What changes on screen | Choose | What the app reads |
| --- | --- | --- |
| An active icon moves between corners | [HUD icons](#hud-icons) | Up to eight named rectangles |
| A wheel highlights a slot and disappears | [Radial menu](#radial-menu) | One rectangle around the entire wheel |
| An item is visible in the first-person view | [First-person view](#first-person-view) | One rectangle around the visible item |
| A chase camera follows a vehicle | [Driving detection](#driving-detection) | A centered square of the game window |

Each executable has its own personal settings. A shared game profile may suggest several sources. The master switch always needs local consent. If you only need one detector, leave the others off.

## HUD icons

For a game with a built-in model, start with its existing area. Otherwise open **Teach icons…**, load a screenshot, drag around the active icon, choose a name and preset, then press **Save item**. Repeat for other icons. Keep changing numbers and text outside the crop.

For an icon that moves, open **Areas**. Name a new location, load a screenshot showing that layout and drag around the icon. Add the other possible locations the same way. **Make first** changes the area used for teaching. **Remove** forgets a location. Test both layouts before saving.

![Two HUD locations for the same icon library](../docs/screenshot-feedback-areas.png)

All areas share one icon library. They contribute **one observation per capture cycle**. When different areas suggest different presets, that observation is ambiguous. A second rectangle cannot turn a single frame into two consecutive matches. This works with a known set of positions. An icon moving continuously across the screen needs another approach.

- `detection.hud.enabled` turns icon recognition on or off. `detection.hud.regions` contains names and rectangles. A game model may also supply default `hud.regions` or the original single `hud.region`.
- `hud.classifier` selects the input format. Use `cnn` for a centered 40 × 20 mask and a final unknown output. Omitting the field preserves the kernel ridge format.
- `hud.classes` lists the ordered names and preset IDs for `model.onnx` beside the game profile. [Train a HUD model](../guide/README.md) with your own screenshots. Personal templates are checked first. Older `shapes` entries still work.
- `hud.idle` supplies a fallback when the icon detector is active and there is no recognized item. Use `off` for normal trigger travel. Without a configured fallback, the base profile applies.

## Radial menu

Use this for a wheel with a stable location, evenly spaced slots and a distinct highlight. The detector watches the image. It works whether a keyboard, mouse or gamepad opened the menu.

1. Open **Set up selection wheel…** and choose a full screenshot with the menu open and one slot highlighted. Drag tightly around the whole circle, including the rim.
2. Choose 2 to 24 slots. The first number starts at the top. Set **Slot 1 angle** in clockwise degrees to align the numbers with the middle of the slots. For eight slots with a boundary at the top, try 22.5°.
3. Click inside the solid highlight. **Check reference** shows which slot the detector sees. The color tolerance is the allowed difference per RGB channel. Reduce it if two wedges match. Increase it if shades of the same highlight are missed.
4. Select each row and choose its preset below the list. Use **Ignore** for slots that should keep the previous selection. At least one slot needs an effect.
5. Test a screenshot of a different highlighted slot and a screenshot with the wheel closed. Choose whether to require confirmation, then save.

![An example eight-slot wheel with the sixth slot highlighted](../docs/screenshot-feedback-wheel.png)

While browsing, the existing effect stays in place. Two matching highlights followed by two closed frames apply the final choice. An ambiguous, unassigned or unstable last highlight cannot select an effect. A committed choice persists until a new selection, a different confirmed visual preset, driving or a reset such as focus loss.

**When cancelling and selecting look identical**, the last highlight alone can be misleading. Turn on **Wait for the same preset from HUD icons or first-person view**. This mode needs another visual source. It waits up to two seconds after closure for fresh evidence of the same preset. A different match or timeout discards the proposed slot. The comparison is by preset, so two items sharing a preset are equivalent.

For advanced calibration, `inner_radius` and `outer_radius` select the part of the wheel used for color counting as fractions of its radius. Defaults are 0.46 and 0.96. `min_fill` defaults to 0.045 of a sector. `open_threshold` defaults to 0.48 for the outline similarity check. Adjust against several held-out frames. Nested wheels, changing slot contents, moving menus or menus without a distinct color can give unreliable results.

## First-person view

Use **Teach a view…** when an identifiable part of the item is visible in play. This method has no dependency on a HUD icon.

1. Open a full screenshot. Drag around an area with distinctive texture and enough space for normal motion. Avoid common background features. Each side must be at least 40 pixels.
2. Enter a name, choose the preset and press **Add example**. Later screenshots reuse the same rectangle.
3. Add a few examples of each item in different locations, lighting and poses. You can save up to 32 examples for this game.
4. **Test screenshot…** reports one frame's match without applying anything. Try a different item and an empty view as well. Choose **Save**. To select a new rectangle for a custom library, remove all examples in the dialog before opening the next screenshot.

![A first-person example created with a demonstration scanner](../docs/screenshot-feedback-view.png)

The app compares distinctive image points and checks whether their positions agree. A close tie between different presets gives no decision. If no example qualifies, a profile can also use a separate [RGB CNN](../guide/first-person.md). The app runs `equipment.onnx` locally with OpenCV. The included 007 HUD model expects a different input. No universal first-person model comes with the app.

For a trained model, supply `model`, the ordered `classes`, `input_size` as width and height, and `confidence` under `detection.equipment`. The last output is always unknown. Keep the model beside the profile that defines it. Only install models you trust.

## Driving detection

Choose a driving preset such as `racing`. By default the [NanoDet model](./_models/README.md) checks the camera without pedal input. Two consecutive matching views of a large car near the lower center activate driving. The app keeps checking while coasting and exits after roughly a second without evidence.

Enable **Start checking only when L2 or R2 is pressed** to restrict when checks begin. The JSON key is `detection.driving.require_pedal`. A parked vehicle, a cutscene or a similar camera can resemble driving. A cockpit view may hide the vehicle. This feature estimates the camera state from the image and has no access to the game's seat or engine data.

## How sources work together

```mermaid
flowchart TD
    G["Foreground game and personal switch"] --> D{"Driving active?"}
    D -->|Yes| R["Use driving preset"]
    D -->|No| W{"Open wheel?"}
    W -->|Yes| P["Keep the prior effect while browsing"]
    W -->|No| H["Check HUD areas and first-person view"]
    H --> C["Confirm a pending wheel choice if requested"]
    C --> V["Prefer a stable HUD match, then a first-person match"]
    V --> F["If neither matches, use a committed slot or the fallback"]
    F --> O["Apply one preset to the DualSense"]
    R --> O
    P --> O
```

An icon or example needs two consecutive matches. A short gap of up to one second allows transient animation. The worker waits about 150 ms between capture cycles, or 80 ms with a wheel enabled, plus processing time. Switching windows stops recognition and clears temporary selections. Disconnecting or leaving Xbox mode also stops the override.

## A portable game folder

Create `profiles/example_game/profile.json` when sharing settings or installing a model. Choose a unique lowercase folder name with underscores and replace `example.exe` with the foreground game process. `_exe` can list several process names. Each receives its own personal settings. Presets come from [profiles.json](../profiles.json).

This example uses only visual input. Replace the three example PNGs with crops from the target game. The two example views share the same rectangle. The open wheel uses its own crop. The sixth slot applies `investigate` after a matching view confirms the choice.

```text
profiles/example_game/
  profile.json
  visuals/
    wheel.png
    scanner.png
    lantern.png
```

```json
{
  "_exe": ["example.exe"],
  "preset": "off",
  "detection": {
    "controller": {"enabled": false},
    "driving": {"enabled": false, "preset": "racing", "require_pedal": false},
    "hud": {"enabled": false},
    "radial": {
      "enabled": true,
      "region": [0.29, 0.125, 0.42, 0.75],
      "reference": "visuals/wheel.png",
      "highlight": "#ffb532",
      "first_angle": 0,
      "slots": ["charge_hold", null, null, null, null, "investigate", null, null],
      "require_match": true
    },
    "equipment": {
      "enabled": true,
      "region": [0.55, 0.60, 0.40, 0.30],
      "samples": [
        {"name": "Scanner", "preset": "investigate", "image": "visuals/scanner.png"},
        {"name": "Lantern", "preset": "charge_hold", "image": "visuals/lantern.png"}
      ]
    }
  }
}
```

Each rectangle contains `[left, top, width, height]` as fractions of the game window. If a game also has a HUD model or saved icon templates, replace `detection.hud` with this object to search both corners.

```json
{
  "enabled": true,
  "regions": [
    {"name": "Right", "region": [0.70, 0.76, 0.28, 0.23]},
    {"name": "Left", "region": [0.02, 0.76, 0.28, 0.23]}
  ]
}
```

### Add a base profile

A game can have just `_exe` and `preset`. Optional `L2` and `R2` objects override individual sides. For extra manual choices, add an `_variants` object with keys starting with the folder name and an underscore. Give the main entry the automatic mapping. A base profile is optional for personal visual setup.

### Button rules

For an optional input-only game, select **Dynamic triggers → Button rules**. The visual methods above work with **Controller input** off. Use the following example only when the game's actions have predictable button assignments.

![Optional controller button rules](../docs/screenshot-feedback-rules.png)

```json
{
  "_exe": ["example.exe"],
  "preset": "light_all",
  "detection": {
    "controller": {
      "enabled": true,
      "bindings": {
        "X": "melee_hits",
        "X_hold": "melee_swing",
        "LB+X": "investigate",
        "D-pad Left": "light_all",
        "D-pad Right": "charge_hold"
      },
      "keep_after_release": ["D-pad Left", "D-pad Right"],
      "block_lt": false
    },
    "driving": {"enabled": false, "preset": "racing"},
    "hud": {"enabled": false}
  }
}
```

In this example, tapping Square uses the X preset. Holding it for at least 0.38 seconds uses the X hold preset. LB and X together use a different preset. A D-pad selection stays active after release. A temporary X effect returns to that selection when it ends.

- Use the **Xbox input** that the game receives after remapping in **Controls**. By default Square maps to X, Cross to A, L1 to LB and R1 to RB. The other names come from [the Xbox mapping](../src/controller/mapping.py), plus `LT` and `RT` for the mapped triggers.
- **On press** uses the button name. **On hold** adds `_hold` to that exact name. Omit the hold entry to reuse the press preset. Each action also gives a short vibration. Controller reports sent to the game stay unchanged.
- Join two different buttons with `+`. The pair wins over either single button when both are down. For ties, the first declared rule wins. Use only one order for a pair.
- **Keep preset after release** adds the input to `keep_after_release`. Use it for a button that always selects the same slot. A different kept input replaces that selection. Temporary actions return to it. A confirmed visual match, loss of focus, disconnect or disabling the rules clears it. The selected slot exists only during play.
- **Pause other buttons while LT is down** sets `block_lt`. Rules explicitly containing LT can still run. The existing selected slot remains available.

Button rules react to input, including in menus. A button that cycles through unknown inventory contents cannot tell the app which item the game chose. Use a visible icon when available.

## Local settings and compatibility

The personal master switch lives in `%APPDATA%\DualSenseBridge\profiles\<game.exe>\profile.json` as `detection.enabled`. Use **HUD icons → Open folder** after saving to find the profile. The `icons/` folder holds manually saved icons. The `visuals/` folder holds the menu and first-person PNGs. Normal automatic captures stay in memory and are never uploaded.

**Restore game defaults** resets source switches, HUD locations and button assignments. Saved personal icon images, wheel calibration and first-person examples remain available. Deleting a previously saved example and saving the dialog removes the app's own unused crop. Cancelling leaves the profile unchanged.

The app checks game folders beside the executable before its packaged copy. Old single-file catalog entries take precedence for matching keys. Old `hud.melee` and `hud.driving` settings remain supported. Older hand-selected icon regions retain personal template matching. Restart the app after editing JSON or adding external game folders.

For development, [game settings](../src/games/feedback.py) validate each source, the [capture worker](../src/detection/hud_capture.py) collects the foreground regions and the [detection manager](../src/detection/manager.py) returns one decision to the [UI](../src/ui/dynamic_tab.py). Run `python -m pytest -q tests` after changing a detector.
