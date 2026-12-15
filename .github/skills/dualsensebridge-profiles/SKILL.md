---
name: dualsensebridge-profiles
description: Help DualSenseBridge users configure automatic trigger feedback, add a game profile, or diagnose a wrong or missing HUD, radial menu, held-item or driving match. Use for profile discovery, preset mapping, screenshot replay and packaged profile issues.
---

# DualSenseBridge game profiles

Work from the repository root. Start with the requested outcome. For setup questions, give the shortest applicable UI path. For a reported mismatch, reproduce the observation before changing a label, preset or threshold.

## Find the active configuration

1. Identify the foreground game executable and the build the user runs. Check [the profile loader](../../../src/games/bridge_profiles.py) and [profile reference](../../../profiles/README.md#where-the-settings-come-from). The shared catalog is `profiles/profiles.json`. A packaged app prefers its external catalog, then a legacy catalog beside the executable, then the bundled copy. An external game folder can override a bundled game independently.
2. Check `_exe`, the base `preset`, detector assets and per-game user overrides. `_auto_apply` controls automatic profile application. `_auto_detect` enables detection by default for a built-in game. Check saved switches and personal rules first. The `choices` table supplies editor suggestions. Recognition depends on detector evidence.
3. For live setup, check **Xbox mode**, **Manage Game Profiles → game executable**, the master switch and the relevant source in **Automatic feedback**. The game must be in front. A remembered **Last match** can outlive the temporary effect. Preserve personal settings while testing.

## Choose a detector by what is visible

| Observation | Path to investigate |
| --- | --- |
| A bright icon changes in a predictable area | [HUD workflow](../../../guide/hud/README.md). Check the capture area, isolated mask, model class order, confidence and conflicting regions. Compare the [007 example](../../../guide/examples/007_first_light/README.md). |
| The wheel hides a readable gameplay icon | [Radial visibility](../../../guide/radial/README.md). Wait for closure and fresh gameplay observations. |
| Only the open wheel shows the item | Use the [colored wheel template](../../../guide/examples/colored_wheel/profile.json) for equally spaced sectors with one bright highlight. Check the center, radius, clockwise order and labeled PNGs. For RDR2 check the active tab and the [mode example](../../../guide/examples/red_dead_redemption_2/README.md#2-compare-two-positions). |
| The held item is visible without a useful HUD | Check [first-person examples or an RGB model](../../../guide/first-person/README.md) against empty and ambiguous frames. |
| A chase view overrides an item effect | Check [driving settings and priority](../../../profiles/README.md#driving-detection) including pedal gating. |

For a new game, select an unused folder ID and create `profiles/<game>/profile.json` with its local assets. Reuse shared preset IDs. Keep sample PNGs under that game's `visuals/`. Prefer a profile-only change when a supported reader fits. If evidence is missing, identify the specific frame, executable or label needed. Keep provisional settings separate from verified support.

## Reproduce the decision

Use a Python environment with the repository's [test dependencies](../../../.github/CI.md). For wheels, run the checker with the target folder and available full game screenshots. The first example checks the included template. The second covers a direction without an item preset and a recognized item.

```powershell
python -m guide.starter.check_wheel guide/examples/colored_wheel
python -m guide.starter.check_wheel profiles/red_dead_redemption_2 training/games/red_dead_redemption_2/cnn/screenshots/wheel-l022.jpg training/games/red_dead_redemption_2/cnn/screenshots/wheel-l036.jpg
```

A single image yields a candidate. For icon switching, replay two matching open frames and two closed frames through the detection manager. Check a changed final icon and a non-item state. A direction alone cannot confirm equipment. A mode symbol can leave the direction valid and clear the wheel override.

Run the most relevant tests, extending a fixture for new behavior.

```powershell
python -m pytest -q tests/test_profiles.py tests/test_dynamic.py
python -m pytest -q tests/test_hud_cnn.py tests/test_profile_wheel.py tests/test_wheel_marker.py
```

Explain the first failing step and the smallest correction. State which profile and input were used, the expected and observed preset, and whether evidence comes from calibration, independent images, simulated output reports or a physical controller.
