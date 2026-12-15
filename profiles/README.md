# Game folders

DualSenseBridge discovers `profiles/<game>/profile.json` on startup. The 0.4.0 catalog ships with [007 First Light](007_first_light/README.md). The loader accepts additional games without code changes.

## Add a base profile

Create `profiles/example_game/profile.json` for a new game. Replace the illustrative executable with the process shown in the foreground.

```json
{
  "_exe": ["example.exe"],
  "preset": "light_all",
  "_controls": "Light resistance on both triggers."
}
```

Use a lowercase folder name with underscores and a unique executable name. Preset keys come from [profiles.json](../profiles.json). Optional `L2` and `R2` objects override individual sides. For extra manual choices, add an `_variants` object with keys starting with the folder name and an underscore. Give the main entry the automatic mapping.

The application checks the folder beside the executable before its packaged copy. Old single-file catalog entries still take precedence for matching keys. The profile editor stores personal overrides under AppData separately. Restart the app after editing files.

## Automatic feedback for any game

You can configure a game in **Profile editor → Game .exe → Automatic feedback…** or in **Dynamic triggers → Automatic feedback**. Each executable has independent settings. Choose the sources you want, then turn on **Switch triggers automatically for this game in Xbox mode**. Changes save immediately. Saving the base profile is a separate action.

| Source | When to use it | Screen access |
| --- | --- | --- |
| Controller input | A known button, pair or direct slot corresponds to an action. | None |
| Driving detection | The game has a third-person chase camera and uses the mapped triggers for pedals. | The center square while checking for a car |
| HUD icons | An icon changes shape in a predictable location. | The saved icon area |

With every source off, the base profile still works. A shared game folder can suggest sources, but the automatic switch requires a personal opt-in. The app runs automatic feedback only for a connected DualSense in Xbox mode with the game in front.

### Example without a HUD

Save this as `profiles/example_game/profile.json` and replace `example.exe` with the game process. It works without screenshots, a region, a model or training data.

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

### Button rules

- Use the **Xbox input** that the game receives after remapping in **Controls**. By default Square maps to X, Cross to A, L1 to LB and R1 to RB. The other names come from [the Xbox mapping](../src/controller/mapping.py), plus `LT` and `RT` for the mapped triggers.
- **On press** uses the button name. **On hold** adds `_hold` to that exact name. Omit the hold entry to reuse the press preset. Each action also gives a short vibration. Controller reports sent to the game stay unchanged.
- Join two different buttons with `+`. The pair wins over either single button when both are down. For ties, the first declared rule wins. Use only one order for a pair.
- **Keep preset after release** adds the input to `keep_after_release`. Use it for a button that always selects the same slot. A different kept input replaces that selection. Temporary actions return to it. A confirmed HUD or driving match, loss of focus, disconnect or disabling the rules clears it. The selected slot exists only during play.
- **Pause other buttons while LT is down** sets `block_lt`. Rules explicitly containing LT can still run. The existing selected slot remains available.

Button rules react to input, including in menus. A button that cycles through unknown inventory contents cannot tell the app which item the game chose. Use a visible icon when available.

### Optional screen sources

Enable `detection.driving.enabled` to use the shared [NanoDet model](./_models/README.md). Choose a preset from [profiles.json](../profiles.json). Two matching views with pedal input start driving feedback. It takes priority over button rules and HUD matches. Checks continue while coasting and stop after the car disappears. This works independently of the icon settings.

Enable `detection.hud.enabled` for icons. You can teach an icon under **Dynamic triggers → HUD icons**, or add a top-level `hud` object as in [the 007 profile](007_first_light/profile.json). The checkbox becomes available when the game has a built-in HUD configuration or a personal icon.

- `hud.region` contains x, y, width and height as fractions of the game client.
- `hud.classifier` selects the input format. Use `cnn` for a centered 40 × 20 mask and a final unknown output. Omitting the field preserves the kernel ridge format.
- `hud.classes` defines the ordered names and preset keys for the adjacent `model.onnx`. Follow the [HUD training guide](../guide/README.md) to create both files from your own screenshots. Older `shapes` entries still work.
- `hud.idle` selects a fallback when icon detection is active and no item or kept slot is selected. With HUD icons off, unmatched inputs return to the base profile.

### Local settings and compatibility

Personal settings live in `%APPDATA%\DualSenseBridge\profiles\<game.exe>\profile.json`. The app stores the master switch in `detection.enabled` here. **Restore game defaults** restores the sources and bindings without removing saved icon images. A custom icon region still takes priority over a built-in HUD region. Older game folders using `hud.melee` and `hud.driving` remain supported.

Only install models from sources you trust. Run `python -m pytest tests` after adding a game.
