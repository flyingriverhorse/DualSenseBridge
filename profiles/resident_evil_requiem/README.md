# Resident Evil Requiem

Connect a DualSense in Xbox mode and bring the game to the foreground. In **Manage Game Profiles → re9.exe → Automatic feedback**, keep **Shortcut HUD** and **HUD icons** on. The default profile starts with normal triggers.

## What changes the effect

- **Shortcut HUD** reads the white frame and compares the icon inside it with [the game library](visuals/). Both slots on each direction share the entire library. You can move a weapon or cycle between slots while the overlay stays open.
- **HUD icons** checks the equipped weapon next to the ammo count. It can pick up a change even if the shortcut overlay was missed. The two sources have separate switches.
- A new shortcut needs two matching captures. During the next 650 ms the previous weapon can still appear in the lower-right corner. Once that interval ends, the equipped icon can confirm the choice. A conflicting icon must persist for another 450 ms after its initial confirmation.
- When the HUD fades, the last effect stays active. An unknown highlighted shortcut returns the triggers to normal until a weapon is recognized. Leaving the game clears the active effect. After returning, show the equipped weapon or use a shortcut again.

## Weapon coverage

Open the [weapon library](../../training/resident_evil_requiem/gallery/index.html#weapons) in a local checkout to compare the HUD inputs and shortcut examples. Switch to **Weapon swap** to try each reader separately on the same recording.

| Trigger effect | Weapons |
| --- | --- |
| Short click · `gun_semi` | Alligator Snapper, B934, S&S M232, Silencer 9 |
| Rapid vibration · `gun_auto` | Clatter Carbine, Freya's Needle, Gal, Matilda IMP, Stiri REVO3 A1 |
| Firm pull · `gun_old` | Classic 70, Marksman 1A |
| Heavy break · `gun_heavy` | 990-TAC, Ghost Grudge, MSBG 500, Redemption, Requiem, RPG-7, W870 Police |

The equipped HUD model has 18 firearm classes. **Matilda IMP** and **Ghost Grudge** currently require the equipped HUD. The other 16 also have shortcut examples. Melee weapons, consumables and throwables have no dedicated effects. These mappings are suggested trigger feels. The app does not simulate the firing cycle of each weapon.

## Display and capture

The profile was calibrated on 16:9 recordings with the standard HUD positions. Reassigning shortcuts is supported. A shifted HUD, cropped video, ultrawide display or altered UI scale may need different regions. For troubleshooting, keep the full game window in the recording, including the shortcut flash, ammo count and about two seconds after the swap.

See the [profile](profile.json), [game layout](../../src/games/resident_evil_requiem.py), [shared shortcut detector](../../src/detection/shortcuts.py) and [training and replay notes](../../training/resident_evil_requiem/README.md).
