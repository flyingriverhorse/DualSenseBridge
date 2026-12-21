# Automatic feedback for each game

DualSenseBridge discovers `profiles/<game>/profile.json` on startup. [007 First Light](007_first_light/README.md) includes automatic HUD and driving feedback. [Red Dead Redemption 2](red_dead_redemption_2/README.md) switches effects from highlighted wheel icons and supplies its own Story Mode item suggestions.

The `choices` table pairs game menu names with DualSense presets in the HUD editor. Personal items take priority. Set `_auto_apply` to `false` to list a game without automatically applying its base profile or changing Xbox mode when it opens. The default is `true`. Your own saved game rules still work.

Set `_auto_detect` to `true` for a tested game folder that should start local detection with the built-in profile. The default is off. Automatic detection requires a foreground game, a connected DualSense and active Xbox mode. A saved on/off choice for that executable takes priority. Disabling automatic game switching or using a personal game rule prevents the built-in detection default from being applied. Independently enabled local switches still work in Xbox mode.

Game models and settings live in each profile. Shared detection code in [src/detection](../src/detection/) handles HUD recognition, wheel visibility, template matching and timing. When a layout needs custom code, [src/games/vision.py](../src/games/vision.py) selects a reader by its registered marker. The [RDR2 reader](../src/games/red_dead_redemption_2.py) handles its tab, arc and icon positions. 007 uses the shared CNN reader with its own model. The [original 007 extractor](../src/games/first_light_007.py) supports pre-CNN profiles and historical comparisons.

## Where the settings come from

| File | Purpose |
| --- | --- |
| [profiles.json](profiles.json) | Shared `_presets` define both trigger effects. The desktop app, console bridge and training starter all read this file. |
| `profiles/<game>/profile.json` | `_exe` links the game process to its base preset, detection settings, images and models. Existing preset IDs can be reused across games. |
| `my_profiles.json` | The desktop profile editor saves personal profiles and executable overrides here. |
| Personal per-game detection settings | Each executable remembers its own switch, enabled sources and local examples. |

The packaged app first checks `profiles/profiles.json` under the executable directory. If absent, it accepts a legacy `profiles.json` beside the executable, then falls back to the bundled catalog. When upgrading a customized installation, merge any edits from the legacy file into the new catalog. A game folder beside the executable overrides the bundled folder with the same ID. Keep all required assets together. Legacy entries in the catalog still take priority over a game profile with the same key. [The loader](../src/games/bridge_profiles.py) reads data from game folders and imports no Python code from them.

To support another game with the existing readers, add a folder, restart and enable feedback. See the [complete wheel example](../guide/examples/colored_wheel/README.md) and [profile loading diagram](../guide/diagrams/profile-loading.svg).

## Automatic feedback for any game

1. Open **Manage Game Profiles**. Choose an executable with **Browse…** or **Last game**. You can also use **Advanced Settings → Profile editor → Game .exe → Automatic feedback…**.
2. Connect a DualSense, turn on **Xbox mode** and check **Switch triggers automatically for this game in Xbox mode**. The bundled profiles do this automatically when using the defaults.
3. Bring the game to the foreground. The app loads the game's detection methods automatically. Select items normally and check **Last match** when you return to the app.

The game profile supplies the model, images, regions and preset assignments. Playing with a supported profile needs no screenshots or controller shortcuts. **Automatic feedback** lets you disable individual sources. **Button rules** are optional.

| What changes on screen | Profile source | What the app reads |
| --- | --- | --- |
| An active icon moves between corners | [HUD icons](#hud-icons) | Up to eight named rectangles |
| A menu covers the active item | [Radial menu](#radial-menu) with HUD icons or a held item view | Centered wheel, reference image or menu model |
| The character holds a visible item | [Held item view](#first-person-view) | One rectangle around the visible item |
| A chase camera follows a vehicle | [Driving detection](#driving-detection) | A centered square of the game window |

Each executable has its own personal switch. The **Radial menu** and **Held item view** controls appear when a profile supplies the corresponding source. A game with no item profile cannot identify arbitrary inventory items.

## HUD icons

For a game with a built-in model, start with its existing area. Otherwise open **Teach icons…**, load a screenshot, drag around the active icon, choose a name and preset, then press **Save item**. Repeat for other icons. Keep changing numbers and text outside the crop. The optional icon editor suggests presets from the game’s saved icons, held views and model labels.

For an icon that moves, open **Areas**. Name a new location, load a screenshot showing that layout and drag around the icon. Add the other possible locations the same way. **Make first** changes the area used for teaching. **Remove** forgets a location. Test both layouts before saving.

![Two HUD locations for the same icon library](../docs/screenshot-feedback-areas.png)

All areas share one icon library. They contribute **one observation per capture cycle**. When different areas suggest different presets, that observation is ambiguous. A second rectangle cannot turn a single frame into two consecutive matches. This works with a known set of positions. An icon moving continuously across the screen needs another approach.

- `detection.hud.enabled` turns icon recognition on or off. `detection.hud.regions` contains names and rectangles. A game model may also supply default `hud.regions` or the original single `hud.region`.
- `hud.classifier` selects the input format. Use `cnn` for a centered 40 × 20 mask and a final unknown output. Omitting the field preserves the kernel ridge format.
- `hud.classes` lists the ordered names and preset IDs for `model.onnx` beside the game profile. [Train a HUD model](../guide/hud/README.md) with your own screenshots. Personal templates are checked first. Older `shapes` entries still work.
- `hud.idle` supplies a fallback when the icon detector is active and there is no recognized item. Use `off` for normal trigger travel. Without a configured fallback, the base profile applies.

## Shortcut HUD

Use [Resident Evil Requiem](resident_evil_requiem/README.md) as an example of a shortcut overlay that can change the equipped item several times before closing. In [profile.json](resident_evil_requiem/profile.json), `detection.shortcuts` supplies the capture region, a registered layout, confidence threshold and labeled examples. All slots share the same library. The [shortcut detector](../src/detection/shortcuts.py) confirms a new choice after two matching observations.

For games with a second icon that shows the equipped item, enable **HUD icons** alongside **Shortcut HUD**. Set `hud.keep_last` to `true` for a display that hides between actions. The last confirmed icon remains active until another selection or focus loss. A conflicting equipped icon must stay visible through the swap. Each game's extractor and shortcut geometry belong in [src/games](../src/games/).

For a different shortcut layout, implement `locate(image)` and `glyph(tile)` in the game's own module and register it in [shortcut_reader](../src/games/vision.py). The first function returns a position and the selected tile, or `None` if the overlay is hidden. The second prepares the tile and reference images for comparison. Register a separate `hud_extractor` only if the equipped icon needs special preprocessing. Keep weapon names, presets, thresholds and reference images in the game folder. The [detection manager](../src/detection/manager.py) combines the readings.

## Radial menu

When an item wheel opens, the app holds the current effect and pauses item detection. After two consecutive closed frames it reads the game again. A confirmed held item or HUD icon supplies the effect. Moving the item to a different position in the wheel needs no changes to the profile.

A centered wheel is recognized by its rim and dividing lines. The game profile can also supply a different area, a reference image or a binary ONNX menu model. Older slot presets and highlight settings are ignored.

Ordinary wheels pause an existing item detector. For equal sectors with a colored highlight, a [marker object and PNG samples](../guide/examples/colored_wheel/profile.json) can also identify a preset at closure. [RDR2](red_dead_redemption_2/README.md) uses its own tab check and `wheel_icons.npz`. Two different icons in the same position can produce different effects. See the [automatic menu guide](../guide/radial/README.md).

## First-person view

**Held item view** recognizes the equipped item using the game’s RGB model or example images. It can also work with a third-person camera when the item stays visible in a consistent part of the window. The game profile supplies the area and effects. The player does not need to draw a box, teach an item or run Python.

![An example game profile supplies both held item and menu detection](../docs/screenshot-feedback-auto.png)

For developers, the [first-person guide](../guide/first-person/README.md) explains how to train and export `equipment.onnx`. Keep the model beside its profile. The app uses OpenCV to run it locally. Only install models you trust.

## Driving detection

Choose a driving preset such as `racing`. [007 First Light](007_first_light/README.md#driving-model) uses its own chase camera classifier. Games without a dedicated model use [NanoDet](./_models/README.md). Both check the largest centered square of the game window. On a 1920 × 1080 client this is the middle 1080 × 1080 pixels. Changing **HUD icons → Areas** only moves the icon search.

With NanoDet, two consecutive views of a large car near the lower center, each scoring at least 0.38, activate driving. While driving, two or more car proposals in the same frame scoring at least 0.30 in that area can keep the effect active through camera movement. A missed view or temporary capture error prompts an earlier retry. The effect ends after roughly a second without evidence, or immediately when the game loses focus.

Enable **Start checking only when L2 or R2 is pressed** to restrict when checks begin. The JSON key is `detection.driving.require_pedal`. A parked vehicle, a cutscene or a similar camera can resemble driving. A cockpit view may hide the vehicle. This feature estimates the camera state from the image and has no access to the game's seat or engine data.

For an unusual chase camera, you can [train a two-class model](../guide/driving/README.md). Place the ONNX file beside the game's `profile.json` and set `detection.driving.model` to its filename. The classifier uses the same center square. Set `enter_threshold` and `keep_threshold` in the same section to tune that game's confidence levels. The defaults are 0.90 to start and 0.60 to stay active. Both must be between 0.5 and 1, with the hold threshold no higher than the entry threshold. If the file is missing or unusable, the app reports a warning and uses NanoDet with its usual thresholds. Omit `model` to use NanoDet directly.

## How sources work together

```mermaid
flowchart TD
    G["Foreground game and personal switch"] --> D{"Driving active?"}
    D -->|Yes| R["Use driving preset"]
    D -->|No| W{"Open wheel?"}
    W -->|Yes| P["Keep the prior effect while browsing"]
    W -->|No| S{"New stable shortcut?"}
    S -->|Yes| C["Apply the shortcut and allow time to equip"]
    S -->|No| H["Read enabled HUD areas and held item view"]
    H --> V{"Stable item match?"}
    V -->|Yes| I["Apply the equipped item's preset"]
    V -->|No| F["Use the profile's retention or fallback rule"]
    C --> O
    I --> O["Apply one preset to the DualSense"]
    F --> O
    R --> O
    P --> O
```

An icon or example needs two consecutive matches. A confirmed shortcut takes priority for 650 ms while the game equips the item. With `hud.keep_last` enabled, a conflicting equipped icon must then remain stable for another 450 ms after confirmation. This delay also applies when an unknown shortcut resets the effect to the base profile.

When choosing between the held item view and the equipped HUD, wheel profiles favor the held item because the HUD can lag behind a change. Other profiles favor the equipped HUD. A short gap of up to one second allows for animation.

The worker waits about 150 ms between capture cycles, or 80 ms with an active wheel or shortcut detector, plus processing time. Switching windows pauses recognition and clears temporary selections. Disconnecting or leaving Xbox mode also stops the override.

## A portable game folder

Create `profiles/example_game/profile.json` when sharing settings or installing a model. Choose a unique lowercase folder name with underscores and replace `example.exe` with the foreground game process. `_exe` can list several process names. Each receives its own personal settings. Presets come from [profiles.json](profiles.json).

This example is for profile authors. The folder supplies two example crops from the target game. They share the same rectangle. The centered wheel needs no reference image. When the scanner appears, the app applies `investigate`. When the lantern appears, it applies `charge_hold`. Both can come from the same wheel position.

```text
profiles/example_game/
  profile.json
  visuals/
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
    "radial": {"enabled": true},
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

For an optional input-only game, select **Manage Game Profiles → Button rules**. The visual methods above work with **Controller input** off. Use the following example only when the game's actions have predictable button assignments.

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

Button rules react to input. An open wheel recognized by the app temporarily pauses these rules. A button that cycles through unknown inventory contents cannot tell the app which item the game chose. Use a visible icon when available.

## Local settings and compatibility

The personal master switch lives in `%APPDATA%\DualSenseBridge\profiles\<game.exe>\profile.json` as `detection.enabled`. Use **HUD icons → Open folder** after saving to find the profile. The `icons/` folder holds manually saved icons. Shared example images are read from the game folder. Older personal `visuals/` folders remain supported. Normal automatic captures stay in memory and are never uploaded.

**Restore game defaults** resets source switches, HUD locations and button assignments. Saved personal images remain available. A local switch can disable a source while its model, labels and area continue to come from the game folder.

The app checks game folders beside the executable before its packaged copy. Old single-file catalog entries take precedence for matching keys. Old `hud.melee` and `hud.driving` settings remain supported. Older hand-selected icon regions retain personal template matching. Restart the app after editing JSON or adding external game folders.

For development, [game settings](../src/games/feedback.py) validate each source, the [capture worker](../src/detection/hud_capture.py) collects the foreground regions and the [detection manager](../src/detection/manager.py) returns one decision to the [UI](../src/ui/dynamic_tab.py). Run `python -m pytest -q tests` after changing a detector.
