# DualSense Bridge

A small, free Windows app that makes a **PS5 DualSense** (or **PS4 DualShock 4**) controller show up as an **Xbox 360 controller**, over **USB or Bluetooth**, with **HD haptics on PC**, sound-to-vibration, adaptive-trigger profiles you can make yourself, gyro aiming and button remapping. An open-source alternative to DS4Windows and DSX.

<p align="center"><img src="docs/demo.gif" alt="Earlier DualSense Bridge release showing live trigger values" width="420"></p>

- **Analog triggers** in every Xbox game (L2/R2 go 0–255, not just on/off)
- **Rumble** from the game goes to the DualSense, over USB and Bluetooth
- **No double input**: the real DualSense is hidden from games while Xbox mode is on ([HidHide](https://github.com/nefarius/HidHide))
- **Xbox mode** can be turned off to restore native DualSense support.
- **007 First Light** is the only bundled game in 0.4.0. Dynamic triggers follow the HUD, driving camera and controller input.
- **Profile editor** lets you build and save personal trigger effects.
- **Dynamic triggers** can follow mapped buttons, direct item slots, a chase camera or HUD icons. Each game has its own settings. Button rules work without screen capture.
- **Gyro aiming**: turn the controller to aim (moves the right stick, so it works in any Xbox game), while L2 is held or always
- **Controls**: stick and trigger deadzones (stick drift), and remap any button (e.g. Touchpad → Back)
- **Sound to vibration (experimental)**: feel the game's audio.
  - **HD haptics** (DualSense over USB, and over Bluetooth as an experiment): the sound itself drives the DualSense's haptic actuators, like on a PS5; the game's rumble is mixed in.
  - **Rumble motors** (USB and Bluetooth): bass on the left motor, high sounds on the right.
  - Pick which speakers/headphones to listen to (e.g. SteelSeries Sonar), with a built-in test sound
- **Trigger kick**: optional short kick in the triggers when the game rumbles (shots, hits)
- **Light bar**: automatic color by mode (green = Xbox mode, blue = off, red = low battery), your own color, or off
- **DualShock 4** works too (mapping, rumble, light bar; adaptive triggers are DualSense-only)
- **Automatic switching** recognizes 007 First Light and your own saved game rules.
- Auto-reconnect, battery level and low-battery warning, tray icon, start with Windows, update check

| Controller | Profile editor | Controls |
| --- | --- | --- |
| ![Controller tab](docs/screenshot-controller.png) | ![Profile editor tab](docs/screenshot-editor.png) | ![Controls tab](docs/screenshot-controls.png) |

| Gyro | Dynamic triggers | Settings |
| --- | --- | --- |
| ![Gyro tab](docs/screenshot-gyro.png) | ![Automatic feedback with two fixed slots and no screen capture](docs/screenshot-feedback.png) | ![Settings tab](docs/screenshot-settings.png) |

![How it works](docs/how-it-works.svg)

## Install

1. Download **`DualSenseBridge-Setup.exe`** from the [Releases](../../releases) page and run it.
2. The setup installs the app and, if they are missing, the two drivers it needs:
   - **[ViGEmBus](https://github.com/nefarius/ViGEmBus)**: creates the virtual Xbox controller (required)
   - **[HidHide](https://github.com/nefarius/HidHide)**: hides the real DualSense while Xbox mode is on (recommended)
3. Restart your PC if the setup asks (after installing HidHide).
4. Start **DualSense Bridge** from the Start menu or the desktop shortcut.
5. (Bluetooth only) Pair the DualSense once: hold **PS + Create** until the light bar flashes, then add it in *Settings → Bluetooth & devices*.

Windows asks for administrator rights on every start because HidHide needs them. Uninstall it from *Settings → Apps* like any other program.

No installer wanted? Download **`DualSenseBridge-portable-x64.zip`**, unzip it and run `DualSenseBridge.exe`. Then install ViGEmBus and HidHide yourself from their release pages.

> ViGEmBus is retired by its author. It still installs and works, but gets no new updates.
>
> Some antivirus programs flag new, unsigned apps by mistake. The source is all here, and every release is built by GitHub Actions from this code.

### Run from source (optional)

Requires Windows 10/11 and Python 3.10+.

1. Download this repository (green **Code** button → **Download ZIP**) and unzip it.
2. Double-click **`scripts\setup.bat`**. It creates a private Python environment, installs `requirements.txt` and puts a **DualSense Bridge** shortcut on your desktop.
   To use a specific Python: `scripts\setup.bat "C:\path\to\python.exe"`
3. To build it yourself: **`scripts\build.bat`** → `dist\DualSenseBridge.exe`, plus `dist\DualSenseBridge-Setup.exe` if [Inno Setup](https://jrsoftware.org/isinfo.php) is installed.

## Use

Start **DualSense Bridge** from the Start menu or desktop shortcut and accept the administrator prompt.

| Part of the window | What it does |
| --- | --- |
| **Controller** | Connection (USB / Bluetooth) and battery. Reconnects on its own. |
| **Xbox mode** | **ON**: games see an Xbox 360 controller, the DualSense is hidden. **OFF**: games see the DualSense as it is. |
| **Trigger profile** | Pick your game (type to search). Effects apply while Xbox mode is on. |
| **Test trigger effects** | Plays every effect for a few seconds; press L2/R2 to feel them. |
| **Per game** | Shows the game in front. With auto-switch on, its profile and Xbox mode are applied automatically. **Remember for this game** saves the current profile + Xbox mode for it; **Forget** removes that. |
| **Live** | Trigger values and the rumble the game is sending. |

The **Profile editor** tab builds trigger effects:

1. **Start from** any profile (or *off*), pick a mode for L2 and R2, move the sliders. The 10-zone strip shows where the trigger resists (blue), buzzes (orange) or clicks (red); the black line is where your trigger is.
2. Tick **Feel it on the controller now** to feel each change as you make it (works with Xbox mode off too; it stops when you leave the tab).
3. Give it a **Name**, optionally the **Game .exe** (**Browse…**, or start the game and press **Game in front**), and **Save as my profile**. With the .exe, the profile and Xbox mode switch on by themselves when that game starts, also for games that are not in the built-in list.

Your profiles (★ in the list) are kept in `%APPDATA%\DualSenseBridge\my_profiles.json`, so updates never overwrite them. **Copy JSON** gives you the profile as text to share in an issue.

The **Controls** tab (Xbox mode): deadzone per stick (the picture shows the raw position in grey and what games get in green), trigger deadzone and where a full press is reached, and a target for every button (any Xbox button, LT/RT full press, or nothing). The defaults change nothing.

The **Gyro** tab (Xbox mode): turn the controller to move the right stick. Choose when it is active (while L2 is held, always, while L1 is held, while touching the touchpad), turning or leaning, inverting, and the feel: *Full stick at* (lower = more sensitive), *Ignore below* (stops jitter) and *Skip game deadzone* (most games ignore the first ~20 % of the stick). Drift is corrected while the controller rests; **Calibrate** does it at once (lay it flat and still).

The **Settings** tab has the light bar (automatic / your color / off, brightness), the trigger kick, sound to vibration (HD haptics or motors, which output to listen to, strength, sensitivity, test sound), start with Windows, the low-battery warning and the update check.

Closing the window keeps the app in the **tray**. Right-click the tray icon to toggle Xbox mode or quit. The icon is green when Xbox mode is on, grey when off and red when no controller is connected.

**Rule of thumb:** game expects an Xbox controller → Xbox mode **on**. Game supports DualSense natively → Xbox mode **off**, and play over USB.

## Dynamic triggers (experimental)

Connect a DualSense and turn on **Xbox mode**. Each game can use any combination of controller input, driving detection and HUD icons. Automatic feedback pauses when the game loses focus, the controller disconnects or Xbox mode stops. Leave the automatic switch off to use only your base profile.

### Play without a HUD

1. In **Profile editor**, choose the **Game .exe** and press **Automatic feedback…**. You can also select the executable directly under **Dynamic triggers → Automatic feedback**.
2. Select **Controller input**. Leave **Driving detection** and **HUD icons** off for zero automatic screen capture. You can set this up before starting the game.
3. Use **Edit…** to change the initial X rule or **Add…** to assign another button. Choose the Xbox input after remapping. By default X is Square. A held button changes to its second preset after 0.38 seconds.
4. If the game has fixed item slots, assign each slot's normal button and check **Keep preset after release**. For example, assign D-pad Left to `light_all` and [D-pad Right to `charge_hold`](docs/screenshot-feedback-button.png). Pick the same preset for press and hold on each row. This works when each button selects a known slot. The app cannot infer a changing inventory from a single cycle button.
5. Enable **Switch triggers automatically for this game in Xbox mode**. Play normally. Switch back to **Dynamic triggers** to see the last matched Xbox input and preset. No extra shortcut, screenshot or training is needed.

An ordinary button effect ends after release and returns to the selected slot or base profile. Another kept rule replaces the slot. A confirmed visual match, loss of focus or disabling the rules clears the selection. If you switch back to the game, select the slot again. The bridge follows your controls, so the same buttons can also produce effects in menus.

Changes save separately for each executable. If a profile lists several games, use the game dropdown to configure each one. Save the base profile in **Profile editor** if you also want its default trigger settings applied at launch. See [game folders](profiles/README.md) for a complete JSON example.

### Driving without an icon

Enable **Driving detection** and choose a preset under **Automatic feedback**. This option uses screen capture even with **HUD icons** off. Use the usual accelerator or brake in third-person chase view. While either mapped trigger is pressed, the detector checks the center square of the game window about three times a second. Two consecutive views of a large car in the lower center activate the chosen preset and pause button effects. The app keeps checking while you coast. After roughly a second without a match, normal feedback resumes.

The [NanoDet model](profiles/_models/README.md) runs locally. Driving frames are never saved or uploaded. The app infers driving from the camera and controller input. A nearby parked car can look similar, and first-person views, occlusion or a different camera distance can prevent recognition.

### Built-in 007 First Light profile

**007 First Light** is preselected. In **Dynamic triggers**, enable **Switch triggers automatically for this game in Xbox mode**. No initial capture is required. The app finds the active icon in the lower-right HUD. A small [007 CNN](profiles/007_first_light/README.md) assigns one of three effect presets or skips an uncertain icon. The 24 names in the dropdown suggest presets for manual corrections. Earlier custom regions and manually saved matches take priority.

**007 training.** With **Controller input** enabled, tap Square (mapped Xbox X) for a brief pulse or hold for at least 0.38 seconds and release for a stronger pulse. Holding L2 suppresses it. With **HUD icons** enabled, the triggers relax when no item is recognized. **Driving detection** uses the `racing` preset by default. **Restore game defaults** restores all three sources and keeps personal icons.

The 007 profile uses gameplay references from [Interface In Game](https://interfaceingame.com/games/007-first-light/), [PowerPyx](https://www.powerpyx.com/007-first-light-all-intel-locations-mi6-files/) and QuestDuo's [training](https://questduo.com/007-first-light/chapter-1-the-needles-eye-walkthrough/) and [chase](https://questduo.com/007-first-light/chapter-10-for-england-walkthrough/) walkthroughs. Item suggestions draw on [GameWatcher](https://www.gamewatcher.com/007-first-light/guides/weapons-gadgets-list) and the [game wiki](https://007-first-light.fandom.com/wiki/Weapons). The [training guide](training/007_first_light/README.md) links to the source inventory, evaluation and offline gallery. The executable contains the ONNX export. Gameplay screenshots and PyTorch stay outside the app package.

### Teach the app a HUD icon

1. Start the game, then select **Dynamic triggers → Last game** or browse to its actual game executable. Open the **HUD icons** tab. Use the same HUD scale for all items.
2. Click **Capture in 5 s** and switch back to the game. If the game is still in the background after five seconds, capture waits up to 25 more seconds for it. Alternatively, check **F8 in game** and press F8 with the game in front, or open a screenshot of the entire game client.
3. On the first image, drag tightly around the active icon. Exclude counters, changing text and other slots. Name the item, pick a preset and **Save item**.
4. Change items and capture again. Later captures reuse the same area. Try `gun_semi` and `gun_auto` for two distinct R2 effects. Open another screenshot to check the match without a controller.
5. In **Automatic feedback**, check **HUD icons** and **Switch triggers automatically for this game in Xbox mode**. For an unlisted game, choose a base profile on the Controller tab and use **Remember for this game**. Return to the game. The tab shows the last match when you switch back.

Item detection samples the selected rectangle about every 150 ms while the game is in front. Two consecutive matches select an effect. Ambiguous matches are ignored. After one second without confirmation the base effect returns. Switching away pauses detection and clears the override. If capture is blank, try borderless windowed mode. Hidden or moving icons, different HUD scales and changing backgrounds can prevent recognition.

Calibration uses a full game image in memory for the initial selection. The app stores feedback settings, saved icon crops and their mappings in `%APPDATA%\DualSenseBridge\profiles\<game.exe>\`. **Open folder** shows the local pack. Select an item and save under the same name to update its preset. Removing every custom item lets you select a new region in games without a built-in model. The F8 option lasts for the current editing session and does not block the game's own F8 action.

## Trigger profiles (experimental)

The [007 First Light profile](profiles/007_first_light/profile.json) is the only game included in 0.4.0. Existing personal profiles and remembered preferences stay in your user folder. Add a game by creating `profiles/<game>/profile.json`. See the [game folder guide](profiles/README.md). External folders take precedence over the bundled copy. Existing legacy catalog entries also work. The editor and general Xbox controller features remain available.

[Shared presets](profiles.json) describe trigger effects. The 007 profile maps the detected state to a preset.

| State | Preset |
| --- | --- |
| On foot with no recognized item | `off` |
| Short or charged melee input | `melee_hits` or `melee_swing` |
| Recognized HUD icon | `gun_semi`, `gun_auto` or `gun_heavy` |
| Driving in chase view | `racing` |

**Why clicks sit early:** most Xbox games treat a trigger as pressed at about 12 % of its travel ([XInput threshold 30/255](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_gamepad)), which is zone 1. A click or snap placed deep in the travel lands *after* the game has already reacted and feels disconnected, so the presets put them in zones 1–4.

**Effect modes** (trigger travel is split into zones 0 = rest to 9 = fully pressed; based on [Nielk1's DualSense trigger effect reference](https://gist.github.com/Nielk1/6d54cc2c00d2201ccb8c2720ad7538db)):

| Mode | Parameters | Feels like |
| --- | --- | --- |
| `off` | – | Normal trigger |
| `feedback` | `start` 0–9, `strength` 1–8 | Even resistance from `start` to the end |
| `slope` | `start`, `end`, `start_strength`, `end_strength` | Resistance that grows (or fades) along the travel |
| `multi` | `strengths`: 10 values 0–8 | Your own resistance curve, zone by zone |
| `weapon` | `start` 2–7, `end`, `strength` | Resistance that breaks with a click, like a gun trigger |
| `bow` | `start` 0–7, `end`, `strength`, `snap` | Tension builds, then the trigger snaps back |
| `vibration` | `start`, `amplitude` 1–8, `frequency` Hz | Trigger buzzes while pressed |
| `machine` | `start`, `end`, `amplitude_a`/`amplitude_b` 0–7, `frequency`, `period` | Buzz that alternates between two strengths |
| `galloping` | `start`, `end`, `first_foot`, `second_foot`, `frequency` | Two-beat pulse, like hooves or an engine |

## Testing

Open **Win+R → `joy.cpl`** (or the **Open joy.cpl** button):

- Xbox mode on → only **Controller (Xbox 360 For Windows)** is listed
- Properties → L2/R2 move the **Z axis** smoothly (this old panel puts both triggers on one axis)
- Buttons: Cross = 1, Circle = 2, Square = 3, Triangle = 4, L1/R1 = 5/6, Create = 7, Options = 8, L3/R3 = 9/10
- Xbox mode off → the DualSense is listed again

## Button mapping

| DualSense | Xbox |
| --- | --- |
| Cross / Circle / Square / Triangle | A / B / X / Y |
| L1 / R1 | LB / RB |
| L2 / R2 | LT / RT (analog 0–255) |
| Create / Options / PS | Back / Start / Guide |
| L3 / R3 | Left / right stick click |
| D-pad | D-pad |
| Touchpad, Mute | not mapped (set them in the **Controls** tab) |

Every button can be remapped in the **Controls** tab.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| HD haptics selected but it says "rumble motors" | Over USB, use a **data cable** (Windows only creates the controller's audio device over USB). Over Bluetooth the status should say *HD haptics (Bluetooth, experimental)* once sound is captured. |
| HD haptics over Bluetooth feel weak, late or nothing | It is experimental: the signal is 3 kHz, 8-bit and shares the Bluetooth link. Use a USB cable for full HD haptics, or *Rumble motors* over Bluetooth. Please report what you feel. |
| Gyro aims the wrong way | Tick *Invert left / right* or *Invert up / down* in the Gyro tab (and please open an issue so the default can be fixed). |
| Gyro: small turns do nothing / the view creeps | Raise *Skip game deadzone* if small turns do nothing; lower it, raise *Ignore below* or press **Calibrate** if it creeps. |
| Gyro says "No gyro data yet" | Bluetooth is still in simple mode: reconnect the controller (see above). |
| Sound to vibration feels nothing in games, but the test works | The game plays through a different output than the one selected. In *Settings → Listen to* pick the device you actually hear the game on (e.g. *SteelSeries Sonar - Gaming*, your headset). |
| "No controller" | Check the cable or Bluetooth. Close Steam and DS4Windows, they can grab the controller. |
| Cable plugged in but it still says Bluetooth | The DualSense stays on Bluetooth while charging. Turn it off (hold PS ~10 s) or turn PC Bluetooth off, then plug in. |
| Nothing over USB at all | Some USB-C cables only charge. Try a data cable, directly on the PC. |
| Bluetooth stuck in "simple mode", triggers stay 0 | Remove the controller in Windows Bluetooth settings and pair it again. |
| "ViGEmBus / vgamepad not available" | Install ViGEmBus and restart. |
| "DualSense NOT hidden" | Install HidHide and restart. |
| DualSense invisible to games after a crash | Start the app once: it turns hiding off on startup. Or open *HidHide Configuration Client* and untick *Enable device hiding*. |
| Inputs doubled in Steam games | Steam → Settings → Controller → turn off *PlayStation Controller Support*, or per game. |
| An online game rejects the controller | Some anti-cheat systems block virtual controllers; nothing to fix on our side. |

## Command line (optional)

For scripting or debugging, everything also works without the window (run as administrator):

```
.venv\Scripts\python.exe src\bridge.py --profile 007_first_light
.venv\Scripts\python.exe src\bridge.py --list
.venv\Scripts\python.exe src\dualsense_reader.py      # raw controller values
.venv\Scripts\python.exe src\trigger_test.py          # cycle the trigger effects
```

## Developing

- [Add a game profile](profiles/README.md) with its own executable mapping and optional model.
- [Train a HUD model for your game](guide/README.md). Label your own screenshots, train with PyTorch and install an evaluated model in a new game folder.
- [Prepare training data and export an ONNX classifier](training/README.md). Training dependencies are separate from the desktop app.
- [Run the CI checks](.github/CI.md) locally or through the reusable Backend workflow.
- `scripts\setup.bat` once, then `scripts\build.bat` to build.
- **Auto-build while developing:** start `scripts\dev_watch.bat` (as administrator) and leave it open. Creating an empty file named `.rebuild` in the project folder closes the app, rebuilds `dist\DualSenseBridge.exe` and starts it again (`build_log.txt`, `build_status.txt`). An empty `.rundiag` runs `scripts\diag.py` and writes `diag_out.txt`.
- **Tests:** `scripts\test.bat` (or `python -m pytest tests`). They need no controller, driver or Windows: `hid` and `vgamepad` are replaced by fakes. They cover the USB / Bluetooth report parsing, output reports and CRC, trigger effects, every profile, mapping, deadzones, gyro, Bluetooth haptics and the engine loop with a scripted controller. GitHub Actions runs them on every push, and a release is only built if they pass.
- README images: `scripts\\screenshots.py` (run with the project's Python) re-creates `docs/screenshot-*.png` and `docs/demo.gif` from the real window with demo values.
- Releases: bump `src/version.py`, update `CHANGELOG.md`, push, and push a tag `vX.Y.Z`. GitHub Actions builds the exe, the installer and the portable zip.

## Project layout

```
DualSenseBridge/
├── profiles.json          shared trigger presets
├── profiles/              game folders, profiles and runtime models
├── guide/                 CNN training guide, project starter and worked example
├── training/              labeled grids, preparation, fitting and export checks
├── requirements.txt
├── src/
│   ├── app.py             window + tray icon (entry point)
│   ├── engine.py          background thread: connect, map, rumble, triggers, hiding
│   ├── dualsense_reader.py  finds the DualSense, parses USB / Bluetooth reports
│   ├── bridge.py          DualSense → Xbox mapping, command-line bridge
│   ├── output.py          rumble, trigger effects, Bluetooth CRC32
│   ├── hiding.py          HidHide control
│   ├── bridge_profiles.py reads shared presets and game folders
│   ├── dynamic.py         per-game settings, HUD extraction and manual icon matching
│   ├── feedback.py        feedback sources, Xbox button rules and direct slots
│   ├── feedback_panel.py  Windows controls for per-game feedback
│   ├── hud_cnn.py         shared HUD icon preparation and CNN prediction with OpenCV
│   ├── hud_model.py       legacy classifier for 6 × 4 grids
│   ├── driving.py         NanoDet and driving transitions
│   ├── hud_capture.py     foreground game capture worker
│   ├── dynamic_tab.py     item calibration and automatic switching
│   ├── audio_haptics.py   sound to vibration (WASAPI loopback → motors / HD haptics)
│   ├── bt_haptics.py      HD haptics over Bluetooth (report 0x32, experimental)
│   ├── mapping.py         button remapping, stick and trigger deadzones
│   ├── gyro.py            gyro aiming → right stick
│   ├── profile_editor.py  editor logic, your own profiles (my_profiles.json)
│   ├── editor_tab.py      Profile editor tab
│   ├── controls_tab.py    Controls tab
│   ├── gyro_tab.py        Gyro tab
│   ├── game_watch.py      detects the game in the foreground
│   ├── version.py         app version + repo name (update check)
│   └── trigger_test.py    command-line trigger effect test
├── scripts/
│   ├── setup.bat          run from source: venv, packages, desktop shortcut
│   ├── build.bat          build the exe (and the installer if Inno Setup is installed)
│   ├── get_drivers.ps1    downloads the ViGEmBus / HidHide installers to bundle
│   ├── test.bat           runs the tests
│   ├── screenshots.py     README images from the real window
│   ├── dev_watch.bat/.ps1 auto-rebuild helper for development
│   └── diag.py            diagnostics run by dev_watch
├── tests/                 pytest, no hardware needed
├── installer/DualSenseBridge.iss   Inno Setup script
├── assets/icon.ico
├── docs/how-it-works.svg
└── .github/workflows/
    ├── tests.yml          runs the tests on every push
    └── release.yml        tests, then builds the exe, the installer and the portable zip on every v* tag
```

## Roadmap

- [x] Read the controller over USB and Bluetooth
- [x] Virtual Xbox controller with analog triggers
- [x] Hide the real DualSense while running
- [x] Rumble
- [x] Trigger profiles (experimental)
- [x] Window + tray, auto-reconnect
- [x] Single `.exe` (no Python needed), built by GitHub Actions
- [x] Installer that also installs ViGEmBus / HidHide
- [x] Light bar colors, low-battery warning, update check
- [x] Trigger kick on in-game rumble
- [x] DualShock 4 support (untested on hardware so far: reports welcome)
- [x] Sound to vibration over USB and Bluetooth (rumble motors)
- [x] Real HD haptics from game audio over USB (DualSense audio channels 3–4)
- [x] HD haptics over Bluetooth (reverse-engineered protocol, experimental)
- [x] Automatic profile and Xbox mode per game
- [x] Profile editor with live preview, your own profiles for any game
- [x] Gyro aiming, stick deadzones, button remapping
- [x] Automated tests (no hardware needed)

## Credits

The installer bundles the unmodified ViGEmBus (BSD-3-Clause) and HidHide (MIT) installers from Nefarius Software Solutions.


Built on [hidapi](https://github.com/trezor/cython-hidapi), [vgamepad](https://github.com/yannbouteiller/vgamepad), [ViGEmBus](https://github.com/nefarius/ViGEmBus) and [HidHide](https://github.com/nefarius/HidHide). DualSense report layouts follow the Linux `hid-playstation` driver and community documentation. The Bluetooth HD haptics protocol (report 0x32) was reverse-engineered by [SAxense](https://apps.sdore.me/SAxense) ([source](https://github.com/egormanga/SAxense), MPL-2.0); `bt_haptics.py` is an independent implementation from its description.

Not affiliated with Sony or Microsoft. DualSense and PlayStation are trademarks of Sony Interactive Entertainment; Xbox is a trademark of Microsoft.

## License

[MIT](LICENSE)
