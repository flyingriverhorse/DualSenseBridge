# Working with an agent in DualSenseBridge

Use this page to describe a controller problem, request a game profile or check a change. The repository includes a [game profile skill](.github/skills/dualsensebridge-profiles/SKILL.md) and [instructions for coding agents](AGENTS.md).

## Start with the result you want

| Goal | Helpful details | Example request |
| --- | --- | --- |
| Get a supported game working | Game executable, Xbox mode, automatic switching and the visible status | “RDR2 shows a wheel position but the triggers stay off. Trace the profile and replay the recorded frame before changing anything.” |
| Add a game | Foreground process, interface scale, full-window screenshots and the desired preset for each state | “Build a profile using the colored wheel example. Two different icons share the top sector. Check both choices and a closed screen.” |
| Diagnose a HUD mismatch | Original screenshot, expected label, actual result and whether the HUD moved | “Show me the crop, the 40 × 20 mask and the prediction for this frame. Explain where the expected match was lost.” |
| Check a build | Source, installed or portable version, and which folders sit beside the executable | “Verify which preset catalog and game models this build actually loads. Leave my personal settings intact.” |

Crop private desktop content out of anything you share. Keep the game window itself intact so coordinates remain meaningful. For a wheel, include a closed frame, different highlighted entries and at least one unrelated menu. For a HUD, include a clear icon, a changed icon and a frame with no icon.

## Find the right file

- [Shared presets](profiles/profiles.json) define reusable L2 and R2 effects. Changes here can affect many games.
- [Game folders](profiles/README.md) contain executable mappings and detector assets. Add a profile under `profiles/<game>/profile.json`. Use a unique game ID and check the foreground executable.
- The profile editor saves personal profiles in `%APPDATA%\DualSenseBridge\my_profiles.json`. Per-game detection overrides live under `%APPDATA%\DualSenseBridge\profiles\<exe>\`. A local preference may explain a difference between the app and a clean replay.
- [Diagram index](guide/README.md#diagram-index) traces profile loading, HUD inference, wheel selection and worked examples. [Training projects](training/README.md) contain labels and reproducible experiments.

## Check the evidence

Ask for a replay of the problem and one case that should leave the effect unchanged. From the repository root, an environment with the [training dependencies](training/README.md#check-the-saved-models) can run the included example.

```powershell
python -m guide.starter.check_wheel guide/examples/colored_wheel
```

The two sample images should both report `top`. The presets should be `investigate` and `charge_hold`. These are template checks. To evaluate another image, append its full-window screenshot path. Use [the RDR2 walkthrough](guide/examples/red_dead_redemption_2/README.md) to see how consecutive frames lead to a switch.

A useful report separates the recorded screen reading, the effect selected by the app and the response felt on a physical controller. Include the commands actually run and any remaining uncertainty.
