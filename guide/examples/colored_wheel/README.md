# Add a colored wheel with JSON and PNGs

[All guides](../../README.md) · [Radial menu decisions](../../radial/README.md) · [Complete profile](profile.json)

This working example has two icons in the same sector. Both report **top**. The glyph determines which trigger preset the app can apply when the wheel closes.

| Inspect | Charge |
| --- | --- |
| ![A magnifier in the highlighted sector](visuals/inspect.png) | ![A lightning bolt in the same sector](visuals/charge.png) |
| `investigate` | `charge_hold` |

## 1. Check the example offline

Use the [Python environment](../../hud/01-setup.md#set-up-python-once) from the repository root. The [checker](../../starter/check_wheel.py) loads the same configuration, visibility detector and icon matcher as the desktop. It leaves personal settings untouched.

```powershell
$python = (Resolve-Path "build/cnn/Scripts/python.exe").Path
& $python -m guide.starter.check_wheel guide/examples/colored_wheel
```

The two inputs should report `open | top | investigate` and `open | top | charge_hold`. This checks the examples against themselves. Pass independent screenshots after the folder path to assess recognition. Single-frame results show candidate effects. The [four-frame check](../../diagrams/radial-menu.svg) happens in the running app.

## 2. Make a folder for a game

Copy [profile.json](profile.json) and the [visuals folder](visuals/) to a new game folder. Replace the two PNG files with full game-window screenshots, each showing one highlighted item. Keep the same UI scale and capture framing. Use your own folder name and game process.

```text
profiles/
  my_game/
    profile.json
    visuals/
      inspect.png
      charge.png
```

Set `_exe` to a list containing the actual foreground executable. Choose a base `preset` from [the shared catalog](../../../profiles/profiles.json). The example uses `off` and `_auto_apply: false`, so installing it leaves the current controller mode alone. Reuse shared preset IDs in each sample. You can rename the images and labels.

## 3. Measure the wheel

The default capture is the largest centered square inside the window. For an off-center wheel set `detection.radial.region` to the left, top, width and height as fractions of the game window. Choose a square area that centers the wheel for geometry detection. The reader resizes this area to a square before measuring angles.

| Field under `detection.radial.marker` | How to fill it in |
| --- | --- |
| `color` | A bright, saturated highlight in `#RRGGBB` format. The example uses `#fab532`. |
| `directions` | One unique label per equal sector, in clockwise order. Use 3 to 16 labels. |
| `center` | Fractions of the capture width and height. The default is `[0.5, 0.5]`. |
| `radius` | Distance from center to the colored band divided by capture width. Default `0.45`. The circle must fit inside the capture. |
| `offset` | Clockwise degrees from twelve o'clock to the center of the first sector. Default `0`. Use `30` for a six-way wheel whose first sector is at one o'clock. |
| `icon_radius` | Distance from center to the icon divided by the highlight radius. Default `0.75`. |

For a 480-pixel square with a centered wheel, a colored band 216 pixels from the center gives `radius = 216 / 480 = 0.45`. An icon 162 pixels from the center gives `icon_radius = 162 / 216 = 0.75`.

[![Measure the wheel and compare two icons and an unknown shape in the same sector](../../diagrams/wheel-calibration.svg)](../../diagrams/wheel-calibration.svg)

[Edit the wheel setup diagram in draw.io](../../diagrams/wheel-calibration.drawio)

First try just the marker and omit `samples`. Confirm that only one direction is reported. The geometry check needs a clear rim and at least four distinct dividers. For three sectors, use a reference or menu model. If the menu is missed, try [a reference or visibility model](../../radial/README.md#use-a-game-specific-menu-model).

## 4. Add icon examples and verify

Add up to 32 entries under `detection.radial.samples`. Each entry supplies `name`, `preset` and an `image` path under `visuals/`. The profile automatically enables icon matching when samples are present. Setting `icons` to `false` keeps only direction tracking.

The reader finds each sample's highlighted sector and extracts the grayscale icon near its center. Include an example for each sector where an icon can appear. A direction alone cannot assign an effect. If a sample has no clear highlight or visible icon, the reader reports a warning and leaves icon switching inactive. Check the configured color, radius and icon location before retrying.

```powershell
& $python -m guide.starter.check_wheel profiles/my_game open.png closed.png
```

Use actual paths to independent full-window screenshots. Check that the open view gives the right direction and preset, and the closed view reports no match. Try two simultaneous highlights, a different icon, an unrelated menu and a second resolution. The generic reader has no knowledge of game tabs. If unrelated tabs use the same graphics, consider [recognition after closure](../../radial/README.md#choose-what-the-wheel-should-do).

## 5. Play

Place the game folder under `profiles/` beside the executable and restart DualSenseBridge. Choose the game in **Manage Game Profiles**, enable **Xbox mode** and opt into automatic switching. Keep **Radial menu** and **Switch triggers from highlighted wheel icons** enabled. Hold the highlight briefly and close the wheel. The app needs two matching open frames and two closed frames. Cancelling can also close the wheel and change the effect.
