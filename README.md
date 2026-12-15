# DualSense Bridge

A small, free Windows app that makes a **PS5 DualSense** (or **PS4 DualShock 4**) controller show up as an **Xbox 360 controller**, over **USB or Bluetooth**, with **HD haptics on PC**, sound-to-vibration, adaptive-trigger profiles you can make yourself, gyro aiming and button remapping. An open-source alternative to DS4Windows and DSX.

<p align="center"><img src="docs/demo.gif" alt="DualSense Bridge window: Xbox mode on, Silent Hill f profile, live trigger values" width="420"></p>

- **Analog triggers** in every Xbox game (L2/R2 go 0–255, not just on/off)
- **Rumble** from the game goes to the DualSense, over USB and Bluetooth
- **No double input**: the real DualSense is hidden from games while Xbox mode is on ([HidHide](https://github.com/nefarius/HidHide))
- **One click to switch back**: turn Xbox mode off and the DualSense is a normal DualSense again, with full native support in games like Silent Hill 2 or Sony's PC ports
- **Trigger profiles (experimental)**: adaptive-trigger feel (resistance, weapon click, buzz) for 50+ games, with several feel presets
- **Profile editor**: build your own L2 / R2 effects with sliders and feel every change on the controller live; save them for any game, including games that are not on the list
- **Dynamic triggers** can switch effects when the active item icon changes. Teach the app the icons for your game and HUD layout.
- **Gyro aiming**: turn the controller to aim (moves the right stick, so it works in any Xbox game), while L2 is held or always
- **Controls**: stick and trigger deadzones (stick drift), and remap any button (e.g. Touchpad → Back)
- **Sound to vibration (experimental)**: feel the game's audio.
  - **HD haptics** (DualSense over USB, and over Bluetooth as an experiment): the sound itself drives the DualSense's haptic actuators, like on a PS5; the game's rumble is mixed in.
  - **Rumble motors** (USB and Bluetooth): bass on the left motor, high sounds on the right.
  - Pick which speakers/headphones to listen to (e.g. SteelSeries Sonar), with a built-in test sound
- **Trigger kick**: optional short kick in the triggers when the game rumbles (shots, hits)
- **Light bar**: automatic color by mode (green = Xbox mode, blue = off, red = low battery), your own color, or off
- **DualShock 4** works too (mapping, rumble, light bar; adaptive triggers are DualSense-only)
- **Automatic per game**: when a game comes to the front, its trigger profile and Xbox mode switch on their own (built-in list for many games; "Remember for this game" for the rest). Native DualSense games switch Xbox mode off
- Auto-reconnect, battery level and low-battery warning, tray icon, start with Windows, update check

| Controller | Profile editor | Controls |
| --- | --- | --- |
| ![Controller tab](docs/screenshot-controller.png) | ![Profile editor tab](docs/screenshot-editor.png) | ![Controls tab](docs/screenshot-controls.png) |

| Gyro | Settings |
| --- | --- |
| ![Gyro tab](docs/screenshot-gyro.png) | ![Settings tab](docs/screenshot-settings.png) |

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

Use a DualSense in Xbox mode and a game that shows a distinct active item icon. The included game profiles provide base effects. Teach the icons for your own HUD before turning on detection.

**007 First Light** has an experimental built-in detector. Choose `007firstlight.exe` and enable automatic switching. No initial capture is required. The app searches the lower-right HUD for a bright item symbol and compares its proportions and density with six examples across three effect presets. The 24 names in the item list suggest presets for manual corrections. They do not represent 24 individually recognized icons. Earlier custom regions are preserved.

**007 training.** With the built-in detector enabled, tap Square (mapped Xbox X) for a brief pulse or hold for at least 0.38 seconds and release for a stronger pulse. This follows the button, so menus and other actions bound to X can also produce feedback. Holding L2 suppresses it. Without a recognized item, the triggers relax.

**007 driving.** Use the usual accelerator or brake in third-person chase view. While either mapped trigger is pressed, the built-in detector checks the center square of the game window about three times a second. Two consecutive views of a large car in the lower center activate the racing preset and suspend melee feedback. The app keeps checking while you coast. After roughly a second without a match, normal item and melee detection resume. No extra key or manual capture is needed.

The [NanoDet model](profiles/_models/README.md) runs locally. Driving frames are never saved or uploaded. The app infers driving from the camera and controller input. A nearby parked car can look similar, and first-person views, occlusion or a different camera distance can prevent recognition.

The 007 profile uses gameplay references from [Interface In Game](https://interfaceingame.com/games/007-first-light/), [PowerPyx](https://www.powerpyx.com/007-first-light-all-intel-locations-mi6-files/) and QuestDuo's [training](https://questduo.com/007-first-light/chapter-1-the-needles-eye-walkthrough/) and [chase](https://questduo.com/007-first-light/chapter-10-for-england-walkthrough/) walkthroughs. Item suggestions draw on [GameWatcher](https://www.gamewatcher.com/007-first-light/guides/weapons-gadgets-list) and the [game wiki](https://007-first-light.fandom.com/wiki/Weapons). No gameplay screenshots ship with the detector.

1. Start the game, then select **Dynamic triggers → Last game** or browse to its actual game executable. Use the same HUD scale for all items.
2. Click **Capture in 5 s** and switch back to the game. If the game is still in the background after five seconds, capture waits up to 25 more seconds for it. Alternatively, check **F8 in game** and press F8 with the game in front, or open a screenshot of the entire game client.
3. On the first image, drag tightly around the active icon. Exclude counters, changing text and other slots. Name the item, pick a preset and **Save item**.
4. Change items and capture again. Later captures reuse the same area. Try `gun_semi` and `gun_auto` for two distinct R2 effects. Open another screenshot to check the match without a controller.
5. Check **Switch triggers automatically for this game in Xbox mode**. For an unlisted game, choose a base profile on the Controller tab and use **Remember for this game**. Return to the game. The tab shows the last match when you switch back.

Item detection samples the selected rectangle about every 150 ms while the game is in front. Two consecutive matches select an effect. Ambiguous matches are ignored. After one second without confirmation the base effect returns. Switching away pauses detection and clears the override. If capture is blank, try borderless windowed mode. Hidden or moving icons, different HUD scales and changing backgrounds can prevent recognition.

Calibration uses a full game image in memory for the initial selection. Only saved icon crops and their mappings go to `%APPDATA%\DualSenseBridge\profiles\<game.exe>\`. **Open folder** shows the local pack. Select an item and save under the same name to update its preset. Removing every item lets you select a new region. The F8 option lasts for the current editing session and does not block the game's own F8 action.

## Trigger profiles (experimental)

> **These profiles are first guesses.** They are based on each game's default controls and have not been tested in every game. If a profile feels wrong, tune it in the **Profile editor**, then **Copy JSON** and send it in an issue or a pull request.

Shared presets live in [`profiles.json`](profiles.json). Each game has a [folder](profiles) with its own `profile.json`, optional `_variants` and L2 or R2 overrides. The loader also accepts older single-file profiles. For example, [Dead Space](profiles/dead_space/profile.json) uses this entry.

```json
{"_controls": "L2 Aim, R2 Fire", "preset": "gun_heavy"}
```

| Preset | Feel | Games |
| --- | --- | --- |
| `gun_semi` | L2 aim: light tension. R2: short pull, crisp click right when the shot fires | Atomic Heart, Control, Red Dead Redemption, Red Dead Redemption 2, Resident Evil 2, Resident Evil 3, Resident Evil 4, Resident Evil 7, Resident Evil Requiem, Resident Evil Village, Silent Hill 2 |
| `gun_heavy` | L2 aim: firm. R2: longer, heavy pull, then a hard break (shotgun, plasma cutter) | Dead Space |
| `gun_auto` | L2 aim: light. R2: light resistance with a rapid-fire rattle | Apex Legends, Atomic Heart Auto, Fortnite, Metro 2033 Redux, Metro Exodus, Metro Last Light Redux, Stalker 2, Titanfall 2 |
| `gun_heavy_auto` | R2: heavy machine gun, slow strong pulses | Doom Eternal |
| `melee_swing` | R2 heavy attack: tension builds early, then snaps back like committing to a swing | Control Resonant, Dark Souls 3, Elden Ring, Kingdom Come Deliverance, Kingdom Come Deliverance 2, Sekiro, Silent Hill 2 Melee, Silent Hill f |
| `melee_light` | R2 attack: short, light tap of resistance that releases quickly | Silent Hill f Soft |
| `melee_hits` | R2 attack: quick, solid click (blunt weapons, kicks) | Atomfall Melee, Dying Light, Dying Light 2, Dying Light The Beast |
| `charge_hold` | R2 held to charge: resistance grows the deeper you press | Atomic Heart Melee, Black Myth Wukong, Silent Hill f Charge |
| `bow` | L2 aim: light. R2: string tension rising to the end | Atomfall Bow, Skyrim |
| `force_powers` | Both triggers: smooth resistance that grows, like pushing against a force | Star Wars Jedi Fallen Order, Star Wars Jedi Survivor |
| `power_and_gun` | L2 power hand: crackling buzz. R2 gun: crisp click | BioShock, BioShock 2, BioShock Infinite |
| `flashlight_and_gun` | L2 aim / flashlight: steady tension. R2 gun: crisp click | Alan Wake 2, Alan Wake Remastered |
| `racing` | L2 brake: progressive, gets firm. R2 throttle: light, even spring | Assetto Corsa Competizione, Forza Motorsport |
| `driving_rough` | Racing feel plus a light rumble in the throttle (off-road, trucks) | Euro Truck Simulator 2 |
| `gun_old` | L2 aim: firm. R2: firm, longer pull with a heavy break (bolt-action rifles, revolvers, old shotguns) | Atomfall, Nobody Wants to Die Revolver |
| `investigate` | Both triggers: soft, smooth resistance that grows a little (scanning, scrubbing time); never fights you | Nobody Wants to Die |
| `light_all` | Both triggers a little heavier, works in any game | Call of Cthulhu, EA Sports FC, Final Fantasy 7 Rebirth, Final Fantasy 7 Remake, GTA V, Monster Hunter Wilds, Split Fiction |

Some of these games support the DualSense natively on PC (marked `"_native_dualsense": true`, e.g. Silent Hill 2, Star Wars Jedi: Survivor, Final Fantasy VII Remake, Metro Exodus). For those, the game's own effects are better: turn Xbox mode off and play over USB.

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
.venv\Scripts\python.exe src\bridge.py --profile elden_ring
.venv\Scripts\python.exe src\bridge.py --list
.venv\Scripts\python.exe src\dualsense_reader.py      # raw controller values
.venv\Scripts\python.exe src\trigger_test.py          # cycle the trigger effects
```

## Developing

- `scripts\setup.bat` once, then `scripts\build.bat` to build.
- **Auto-build while developing:** start `scripts\dev_watch.bat` (as administrator) and leave it open. Creating an empty file named `.rebuild` in the project folder closes the app, rebuilds `dist\DualSenseBridge.exe` and starts it again (`build_log.txt`, `build_status.txt`). An empty `.rundiag` runs `scripts\diag.py` and writes `diag_out.txt`.
- **Tests:** `scripts\test.bat` (or `python -m pytest tests`). They need no controller, driver or Windows: `hid` and `vgamepad` are replaced by fakes. They cover the USB / Bluetooth report parsing, output reports and CRC, trigger effects, every profile, mapping, deadzones, gyro, Bluetooth haptics and the engine loop with a scripted controller. GitHub Actions runs them on every push, and a release is only built if they pass.
- README images: `scripts\\screenshots.py` (run with the project's Python) re-creates `docs/screenshot-*.png` and `docs/demo.gif` from the real window with demo values.
- Releases: bump `src/version.py`, update `CHANGELOG.md`, push, and push a tag `vX.Y.Z`. GitHub Actions builds the exe, the installer and the portable zip.

## Project layout

```
DualSenseBridge/
├── profiles.json          shared presets and native games
├── profiles/              one folder per game with profile.json
├── requirements.txt
├── src/
│   ├── app.py             window + tray icon (entry point)
│   ├── engine.py          background thread: connect, map, rumble, triggers, hiding
│   ├── dualsense_reader.py  finds the DualSense, parses USB / Bluetooth reports
│   ├── bridge.py          DualSense → Xbox mapping, command-line bridge
│   ├── output.py          rumble, trigger effects, Bluetooth CRC32
│   ├── hiding.py          HidHide control
│   ├── bridge_profiles.py reads shared presets and game folders
│   ├── dynamic.py         per-game icons and OpenCV matching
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
