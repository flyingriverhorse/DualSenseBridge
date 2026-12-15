# Automatic radial menu detection

[All guides](README.md) · [Held item view](first-person.md) · [Example game profile](../profiles/README.md#a-portable-game-folder)

Most profiles wait for the gameplay view after a wheel closes. The [RDR2 profile](../profiles/red_dead_redemption_2/README.md) can also use the highlighted icon itself. A position alone has no assigned effect.

## During play

For a supported game, turn on **Xbox mode** and **Switch triggers automatically for this game in Xbox mode** once. Play normally. The game profile supplies its detectors. You can leave **Button rules** off. You never have to record the menu, mark a region, pick a highlight color or enter a preset for a wheel position.

![Automatic held item and menu detection in an example profile](../docs/screenshot-feedback-auto.png)

Suppose your character is holding a scanner and you open the menu to switch to melee.

| What happens in the game | What happens to the effect |
| --- | --- |
| The wheel opens | Item detection pauses. The scanner effect stays active. |
| You browse several entries | The highlight can move freely. The effect stays the same. |
| You select melee and the game shows the character wearing the recognized gloves | Two fresh matches select the gloves' effect, such as `melee_hits`. |
| You cancel and still hold the scanner | The scanner is recognized again and keeps its effect. |
| A different item occupies the same sector next time | The newly equipped item supplies its own effect. |
| No known item or HUD icon appears | After a short grace period the configured idle effect or base profile takes over. |

Profiles without a wheel icon matcher need a visible HUD icon or recognizable held item after the wheel closes. If **Radial menu** is absent from **Automatic feedback**, the current game profile does not include that method.

## How it works

The app looks at the center square of the foreground game window. It checks for a prominent circular rim and several lines that divide the outer ring. This works independently of the wheel's colors and the selected entry. A profile can also provide its own region or outline for a different layout.

```mermaid
flowchart TD
    A["Wheel opens"] --> B["Keep current effect and pause item detection"]
    B --> C{"Two consecutive frames with the wheel closed?"}
    C -->|No| B
    C -->|Yes| D["Read the held item and HUD again"]
    D --> E{"Two matching gameplay observations?"}
    E -->|Yes| F["Apply the equipped item's preset"]
    E -->|No| G["Keep the old effect briefly, then use the fallback"]
    F --> D
    G --> D
```

The second closed frame can supply the first fresh item observation. A previous effect can remain active for up to one more second during the equip animation. With menu detection active, a confirmed held item takes priority if the HUD still shows the previous icon. The HUD can supply the match on its own. Recognition continues during ordinary gameplay, including item changes made outside the menu.

## For game profile authors

The [HUD starter](01-setup.md) and [RGB starter](first-person.md#train-a-first-person-model-for-your-game) accept `--radial-menu` when creating a project. This adds `"radial_menu": true` to the training configuration. Packaging includes the following `detection.radial` section in the resulting game profile.

```json
{
  "enabled": true
}
```

The default menu check requires no extra model, menu image or labeled sectors. Pair it with `hud` or `detection.equipment`. This visibility check only runs alongside an item source. The [complete folder example](../profiles/README.md#a-portable-game-folder) uses two packaged item images.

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

The [RDR2 wheel replay](../training/games/red_dead_redemption_2/cnn/README.md) includes screenshots, the original training settings and a test for cropped windows. Test the overlay against inventory pages and full-screen maps as well as gameplay.

### Track a highlighted direction

The [RDR2 profile](../profiles/red_dead_redemption_2/profile.json) adds three optional settings to `detection.radial`.

- `model_region` is the model input rectangle **inside the capture**, in fractions of its width and height. The desktop captures the centered square once. The smaller region keeps the original CNN framing while the full square retains the tab heading.
- `marker` set to `red_arc` enables the [cursor reader](../src/games/red_dead_redemption_2.py) for an eight-way wheel with a bright first tab. It uses the brightness of the banner and the red outer arc. The menu model must confirm that the wheel is open first.

- `icons` enables matching against `wheel_icons.npz` beside the menu model. This requires the red arc reader. The switch in **Automatic feedback** lets players keep only direction tracking.

This mode can run without a HUD or held item source. It reports a direction after two matching highlights and two closed frames. A preset also needs two matching icon readings. Changing tabs or losing focus clears a pending choice. Leaving the wheel can mean either selection or cancellation. Leave out `marker` and `icons` for games with a different layout.

The [menu detector](../src/detection/radial.py) measures visibility. The [detection manager](../src/detection/manager.py) combines it with the game’s item sources. During play the app keeps captured images in memory.
