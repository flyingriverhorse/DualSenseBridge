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

## Optional dynamic detection

Manual matching only needs a learned icon and the selected HUD region. Built-in detection can also use a `hud` object as in [the 007 profile](007_first_light/profile.json).

- `region` contains x, y, width and height in fractions of the game client.
- `classifier` selects the input format. Use `cnn` for a centered 40 × 20 mask and a final unknown output. Omitting the field preserves the kernel ridge format.
- `classes` defines the ordered names and preset keys for the sibling `model.onnx`. Follow the [HUD training guide](../guide/README.md) to create both files from your own screenshots. Older `shapes` entries still work.
- `idle` selects the fallback effect. `melee` maps short and charged Square / X presses. `driving` enables the shared chase-camera detector. Omit mappings the game does not use.
- The current HUD extractor looks for one bright isolated icon. Games with other HUD styles may need a different extractor. Validate the game with multiple camera views before enabling detection.

Only install models from sources you trust. Run `python -m pytest tests` after adding a game.
