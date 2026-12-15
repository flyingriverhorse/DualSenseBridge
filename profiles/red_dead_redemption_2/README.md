# Red Dead Redemption 2

## Switch trigger effects from the wheel

1. Connect a DualSense and open the app and game. Xbox mode and wheel recognition start automatically with the default settings.
2. If you previously disabled the switch, re-enable it under **Manage Game Profiles → rdr2.exe**. Leave **Radial menu** and **Switch triggers from highlighted wheel icons** on.
3. In the foreground game, open the **Weapons** tab. Hold the red highlight over one icon briefly and close the wheel. Check **Last match** and **Last wheel position** when you return to the app.

The [menu model](menu.onnx) checks visibility. The red arc locates the selected icon on the first tab. The [icon matcher](wheel_icons.npz) compares its shape with saved examples. The previous effect stays active while browsing. Two consecutive matches of direction and preset, then two closed captures, switch L2 and R2 together. No controller button rule or network connection is required.

The same left position can produce `bow`, `gun_old` or `gun_heavy`. For example, the menu label **Carbine Repeater** maps to the shared effect `gun_old`. The two **Dual Wield** arrows mark a mode. They report the top position without assigning an item preset, so the base effect resumes on closure. [Compare both examples](../../guide/examples/red_dead_redemption_2/README.md#2-compare-two-positions).

The reader cannot confirm the equipped item. Cancelling after highlighting an icon can switch effects, and changing items outside the wheel can leave the last effect active.

An unrecognized or unstable marked choice returns to the base profile. An unrelated tab alone leaves the previous choice in place. Switching windows, a capture failure or leaving Xbox mode clears the temporary effect. Reopen the wheel to select again. To keep only direction tracking, turn off **Switch triggers from highlighted wheel icons**.

The [builder](../../scripts/rdr2_wheel_icons.py) uses 61 UI graphics from the [RDR2 texture index](https://github.com/femga/rdr3_discoveries/tree/master/useful_info_from_rpfs/textures/inventory_items) and seven examples from the [reviewed frames](../../training/games/red_dead_redemption_2/cnn/csv/wheel_tabs.csv). The replay covers a subset of the graphics. Changes in UI scale, mods and very short selections can affect matching.

## Suggested effects

Select **Manage Game Profiles → rdr2.exe → HUD icons**. Picking an **Item name** fills in the suggested **Preset**. Saved personal choices take priority. Selecting a name in the editor does not change the live controller.

The [game profile](profile.json) contains 71 English Story Mode labels. The names come from the [game compendium](https://www.powerpyx.com/red-dead-redemption-2-full-compendium/), [Rockstar's Story Mode additions](https://www.rockstargames.com/reddeadonline/newswire/article/75o941131a8257/Red-Dead-Redemption-2-Photo-Mode-and-Story-Mode-Additions-Now-Availabl) and the [equipment index](https://rdr2progress.com/compendium/equipment). The DualSense effects are editable suggestions from this project.

The base preset is `off`. A remembered game rule or personal profile takes priority over the built-in selection. Profile suggestions and personal settings belong to `rdr2.exe` only.

See the [offline replay](../../training/games/red_dead_redemption_2/cnn/README.md) for the recorded screenshots, results and limitations.
