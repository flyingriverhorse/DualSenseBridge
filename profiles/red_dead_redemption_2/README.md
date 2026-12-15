# Red Dead Redemption 2

## Follow the wheel

1. Enable **Xbox mode** and select **Dynamic triggers → rdr2.exe**.
2. Leave **Radial menu** on. Select **Track the wheel position automatically in Xbox mode**.
3. Open the **Weapons** tab in the game. Move the red highlight and close the wheel. Return to the app to see **Last wheel position**.

The [menu model](menu.onnx) checks whether the wheel is visible. The app checks which tab is bright and reads the red arc around the outside. It waits for the same direction in two consecutive captures, followed by two closed captures. An ambiguous highlight, a different tab or an interrupted capture discards the pending direction.

The result is a direction such as **left**. A single position can contain several items. A closed menu can also mean that the player cancelled. The direction alone never changes a trigger effect. This profile includes no automatic equipped-item model.

## Suggested effects

Select **Dynamic triggers → rdr2.exe → HUD icons**. Picking an **Item name** fills in the suggested **Preset**. Saved personal choices take priority. Selecting a name in the editor does not change the live controller.

The [game profile](profile.json) contains 71 English Story Mode labels. The names come from the [game compendium](https://www.powerpyx.com/red-dead-redemption-2-full-compendium/), [Rockstar's Story Mode additions](https://www.rockstargames.com/reddeadonline/newswire/article/75o941131a8257/Red-Dead-Redemption-2-Photo-Mode-and-Story-Mode-Additions-Now-Availabl) and the [equipment index](https://rdr2progress.com/compendium/equipment). The DualSense effects are editable suggestions from this project.

The base preset is `off`. Opening the game leaves your current profile and Xbox mode alone unless you have saved your own game rule. Profile suggestions and personal settings belong to `rdr2.exe` only.

See the [offline replay](../../training/experiments/red_dead_redemption_2/README.md) for the recorded screenshots, results and limitations.
