# DualSense Bridge

Use a **PS5 DualSense** or **PS4 DualShock 4** as an Xbox controller on Windows over USB or Bluetooth. Remap buttons, aim with the gyro and use rumble. In supported games, DualSense Bridge reads the screen locally and adjusts **L2 and R2** as you switch weapons or start driving.

[Install](#install) · [See the controls](#use) · [Model galleries](https://flyingriverhorse.github.io/DualSenseBridge/) · [Fix a problem](#troubleshooting) · [Add a game](#other-games)

## Supported games

Connect a DualSense, open the desktop app and start a supported game. By default, the app selects the game profile and turns on Xbox mode when you switch to the game. **Resident Evil Requiem support starts with [v0.4.2](CHANGELOG.md#042).**

| Game | What the app looks for | What you feel |
| --- | --- | --- |
| [**007 First Light**](#007-first-light) | The active item icon in the lower-right corner, or the camera following your car | The triggers can give a light click, a rapid vibration or a heavier pull. In chase view, L2 gets firmer as you brake and R2 feels like a light spring. |
| [**Red Dead Redemption 2**](#red-dead-redemption-2) | The icon under the red highlight on the **Weapons** wheel | The current effect stays in place while you browse. Close the wheel on a recognized icon to switch effects. For example, the bow makes R2 progressively harder to pull. |
| [**Resident Evil Requiem**](#resident-evil-requiem) | The white shortcut frame and the equipped weapon beside the ammo count | Changing weapons changes the trigger effect. It stays active when the display fades. |

**Playing another game?** Both controllers support analog triggers, rumble, button remapping and gyro aiming in games that accept Xbox controllers. DualSense users can also [save a custom trigger feel](#create-a-personal-effect) for any game.

### How does the app know what changed?

Each game includes a small **CNN** (convolutional neural network), a model that learned to recognize patterns in gameplay screenshots.

- In **007**, the CNN looks at the shape of the on-screen icon and picks a trigger effect. A separate model recognizes the driving view.
- In **RDR2**, the CNN checks whether the wheel is open. The app then follows the red highlight and compares the selected icon with saved examples.
- In **Requiem**, the app reads the highlighted shortcut and uses a CNN to check the weapon in the lower-right corner.

Recognition runs **on your PC**. The app checks selected areas of the game while it is in front. It keeps those frames in memory and does not upload them. The [Capture button](#capture-and-privacy) is for teaching the app a new icon.

<p align="center"><img src="docs/demo.gif" alt="DualSense Bridge Home changes the effect as the 007 icon appears and disappears" width="420"></p>

The demo replays a recorded 007 icon with a simulated controller. **Automatic** is the item group and `gun_auto` is the effect that makes R2 vibrate. **Match** shows how confident the model is about that image. Overall accuracy varies with the game and display settings.

## Install

1. Open [Releases](https://github.com/flyingriverhorse/DualSenseBridge/releases), download **`DualSenseBridge-Setup.exe`** and run it. Check the version on the release page. The 007 chase camera model requires **v0.4.1** or later. For Resident Evil Requiem, use **v0.4.2** or later.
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

For most PC games, turn on **Xbox mode**. If a game has its own DualSense effects, try turning Xbox mode off and connecting over USB. To keep that choice for one game, open **Advanced Settings → Profiles and diagnostics** and select **Remember for this game**.

| Where | What you can do |
| --- | --- |
| **Home** | Check the connection, battery, game, detection state, item and effect. A dash under **Match** means there is no score to show. Wheel selections and driving can still change the effect. |
| **Manage Game Profiles** | Review detection for a game, turn individual sources off or teach a fixed icon under **HUD icons**. |
| **Advanced Settings → Profiles and diagnostics** | Choose a profile manually, change automatic game switching, remember or forget a game rule, test effects and inspect live input. |
| **Advanced Settings → Profile editor** | Create or preview a personal effect. |
| **Controls** | Remap buttons, adjust how far a stick moves before it responds and choose when a trigger reaches full input. |
| **Gyro** | Tilt or turn the controller to aim. Choose when motion takes over the right stick. |
| **Settings** | Adjust the light bar, vibration, trigger kick, startup, battery warnings and update checks. |

When you return to the app, detection pauses. **Last match** shows what the app recognized before you switched windows. When you return to RDR2, open the wheel and select again.

Closing the window keeps the app in the **system tray**. Right-click its icon to toggle Xbox mode or quit. Green means Xbox mode is on, grey means it is off and red means no controller is connected.

<details>
<summary>See all screens and the controller connection diagram</summary>

| Home | Advanced Settings → Profile editor | Controls |
| --- | --- | --- |
| ![Home with a simulated controller and a recorded 007 HUD match](docs/screenshot-controller.png) | ![Profile editor tab](docs/screenshot-editor.png) | ![Controls tab](docs/screenshot-controls.png) |

| Gyro | Manage Game Profiles | Settings |
| --- | --- | --- |
| ![Gyro tab](docs/screenshot-gyro.png) | ![Automatic visual feedback for 007 First Light](docs/screenshot-feedback.png) | ![Settings tab](docs/screenshot-settings.png) |

![How it works](docs/how-it-works.svg)

</details>

### Create a personal effect

1. Open **Advanced Settings → Profile editor**. Under **Start from**, choose an existing profile or *off*. Adjust L2 and R2. The strip shows resistance in blue, vibration in orange and clicks in red. The black line tracks your press.
2. Select **Feel it on the controller now** to try each change. Preview works with Xbox mode off and stops when you leave the editor.
3. Enter a **Name**. To apply the profile automatically, choose the **Game .exe** with **Browse…** or **Game in front**. Select **Save as my profile**.

Personal profiles appear with a star. The app saves them in `%APPDATA%\DualSenseBridge\my_profiles.json`. **Copy JSON** copies the current profile so you can share it.

### Fine-tune the controller

- **Controls** shows raw stick input in grey and the adjusted position in green. Each button can send an Xbox button, a full trigger press or no input.
- **Gyro** can stay active or work only while you hold L2, L1 or touch the touchpad. Lower **Full stick at** for more sensitivity. If the view drifts, lay the controller flat and press **Calibrate**.
- **Settings → Sound to vibration** can add vibration from game audio. Choose the output you listen to. Try HD haptics on DualSense over USB, or use rumble motors for bass on the left and higher sounds on the right. Bluetooth HD haptics are experimental.
- **Settings → Triggers** can add a short kick when a game sends rumble. This works independently of screen recognition.

## Dynamic triggers (experimental)

### 007 First Light

The [007 profile](profiles/007_first_light/README.md) follows `007firstlight.exe`. Try switching between two items with different icons in the lower-right display (the **HUD**). Two consecutive matches change the effect. Several items share a group, so switching between them can feel the same. If the icon disappears for about a second, the triggers relax.

The [007 driving model](profiles/007_first_light/README.md#driving-model) looks for the camera following a car from behind. Two strong views start the racing effect. A lower threshold keeps it active through turns, and a brief grace period covers missed frames. The app falls back to [NanoDet](profiles/_models/README.md) if the 007 model is unavailable. You can disable **Driving detection** under **Manage Game Profiles → Automatic feedback**.

Step through the [chase camera gallery](https://flyingriverhorse.github.io/DualSenseBridge/007/#chase) to see how individual scores affect the triggers. The [driving guide](guide/examples/007_first_light/chase.md) explains the timing and the limits of the recorded comparison.

**Button rules → Controller input** is optional and off by default. The Square / Xbox X rule uses how long you press the button. Any action on that button can trigger the rule.

[Follow a real 007 screenshot from icon to effect](guide/examples/007_first_light/README.md) · [See the effect names](#trigger-profiles-experimental)

<details>
<summary>007 training images, sources and model</summary>

The 007 profile uses gameplay references from [Interface In Game](https://interfaceingame.com/games/007-first-light/), [PowerPyx](https://www.powerpyx.com/007-first-light-all-intel-locations-mi6-files/) and QuestDuo's [training](https://questduo.com/007-first-light/chapter-1-the-needles-eye-walkthrough/) and [chase](https://questduo.com/007-first-light/chapter-10-for-england-walkthrough/) walkthroughs. Item suggestions draw on [GameWatcher](https://www.gamewatcher.com/007-first-light/guides/weapons-gadgets-list) and the [game wiki](https://007-first-light.fandom.com/wiki/Weapons). The [training guide](training/007_first_light/README.md) links to the source inventory, evaluation and offline gallery. The executable contains the HUD and chase ONNX exports. Gameplay screenshots and PyTorch stay outside the app package.

</details>

### Red Dead Redemption 2

The [RDR2 profile](profiles/red_dead_redemption_2/README.md) follows `rdr2.exe`. Open the **Weapons** tab, pause briefly over one icon and close the wheel. The app waits for two matching views of the selection and two views of the closed wheel before switching.

**The icon matters.** The paired arrows at the top mean **Dual Wield**. They mark a mode and give no item effect. A single icon in the same position can select an effect. [Compare the screenshots](guide/examples/red_dead_redemption_2/README.md#2-compare-two-positions).

The app sees the highlighted choice. It cannot confirm what the character equipped. Cancelling the wheel can still change the effect, and switching items outside the wheel can leave the previous effect active. Reopen the wheel to make a fresh selection.

### Resident Evil Requiem

Leave both readers enabled under **Manage Game Profiles → re9.exe → Automatic feedback**. They look at different parts of the screen.

- **Shortcut HUD** compares the icon inside the white selection frame with saved examples. You can move weapons between slots or cycle between two weapons on the same direction.
- **HUD icons** uses a CNN to identify the equipped weapon beside the ammo count. It can pick up a change even if the shortcut overlay disappeared between captures.

The equipped icon can briefly show the previous weapon. After a confirmed shortcut, the app waits 650 ms before checking that icon again. The effect stays active when the HUD fades. Switching windows clears the selection. When you return, show the equipped icon or use a shortcut.

Both readers support the same [18 weapons](profiles/resident_evil_requiem/README.md#weapon-coverage), including Matilda IMP, Ghost Grudge and the RPG-7. Melee weapons and throwables have no dedicated effects.

Open the **Weapon swap** replay in the [model galleries](https://flyingriverhorse.github.io/DualSenseBridge/) or [open it locally](training/resident_evil_requiem/gallery/index.html). Compare **Both** and **HUD only** at 30.50 s. The shortcut shows MSBG 500 while the equipped icon still shows Alligator Snapper.

### Other games

You can [add a game profile](profiles/README.md) with its own model, images and detection areas. The app loads them from the game folder. **Shortcut HUD**, **Radial menu** and **Held item view** appear automatically when the profile supplies these features. Players can turn individual sources off.

| What you see | Profile source | What happens in play |
| --- | --- | --- |
| A small HUD icon, sometimes on the left and sometimes on the right | [HUD icons](profiles/README.md#hud-icons) | All configured locations share one icon library and one vote per frame. |
| A shortcut panel that briefly highlights an item | [Shortcut HUD](profiles/README.md#shortcut-hud) | The app compares the selected icon with the game's reference images. Slots can be reassigned. |
| A selection wheel that disappears | [Radial menu](guide/radial/README.md) | The effect stays active while browsing. After closure the profile can use a fresh gameplay match or a stable icon as in [RDR2](guide/examples/red_dead_redemption_2/README.md). |
| A visible item with no useful icon | [Held item view](guide/first-person/README.md) | The app compares packaged images or runs the game's RGB model. |
| A chase camera | [Driving detection](profiles/README.md#driving-detection) | Two matching views start driving feedback. A similar camera or parked vehicle can be misleading. |

| Optional HUD locations | Automatic sources in a demonstration profile |
| --- | --- |
| ![Two HUD areas](docs/screenshot-feedback-areas.png) | ![Automatic item and wheel recognition](docs/screenshot-feedback-auto.png) |

Driving has priority. With wheel detection active, a confirmed held item takes priority over an outdated HUD icon. With wheel detection off, the HUD takes priority. A wheel position alone cannot identify the item.

The demonstration profile above illustrates a game with both sources. To add support for a new title, see the [profile reference](profiles/README.md) and [training guide](guide/README.md).

### Capture and privacy

In **Manage Game Profiles**, choose the game and open **HUD icons** to teach a fixed icon. Drag around the active icon, enter a name, choose a preset and press **Save item**. Later captures use the first saved area. **F8 in game** is an optional shortcut for teaching icons only. The optional HUD area editor can **Test screenshot…** without a controller.

Automatic capture reads selected areas of the foreground game and keeps the frames in memory. Leaving the game, disconnecting the controller or exiting Xbox mode clears the override. On a black frame, try borderless windowed mode. Personal settings and saved crops live under `%APPDATA%\DualSenseBridge\profiles\<game.exe>\`. Use **HUD icons → Open folder** to inspect them.

To stop automatic capture for one game, open **Manage Game Profiles**, select the executable and clear **Switch triggers automatically for this game in Xbox mode**. The app remembers your choice. To keep button feedback without capture, leave the switch on, turn off the visual sources and enable **Button rules → Controller input**. See the [optional input example](profiles/README.md#button-rules).

## Trigger profiles (experimental)

A profile connects a game to [shared trigger effects](profiles/profiles.json), called presets. **Home → Effect** shows the preset name. These are the defaults and optional button effects for 007 First Light.

| State | Preset |
| --- | --- |
| On foot with no recognized item | `off` |
| Optional Square / X button rule | `melee_hits` or `melee_swing` |
| Recognized HUD icon | `gun_semi`, `gun_auto` or `gun_heavy` |
| Driving in chase view | `racing` |

<details>
<summary>How trigger zones and effect settings work in the profile editor</summary>

The editor divides trigger travel into ten zones, from 0 at rest to 9 when fully pressed. A game using the [XInput threshold of 30/255](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_gamepad) can react about 12% into a press. Several presets put the click early so you feel it close to the moment the game responds.

The effect modes below follow [Nielk1's DualSense trigger effect reference](https://gist.github.com/Nielk1/6d54cc2c00d2201ccb8c2720ad7538db).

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

</details>

## Testing

Press **Win+R**, type `joy.cpl` and press Enter. You can also use **Advanced Settings → Profiles and diagnostics → Open joy.cpl**.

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
| I only see the old Controller tab | Check the version in **Settings**. The new Home screen and bundled automatic profiles require v0.4.0 or later. |
| My game starts but nothing switches | Connect a DualSense. Check **Advanced Settings → Profiles and diagnostics → Per game** for a remembered rule and automatic switching. Under **Manage Game Profiles**, choose the game and check the per-game switch. Return to the game with Xbox mode on. |
| Home says **Paused** | The game needs to be in front. **Last match** is the previous result. |
| 007 shows no match | Wait until the lower-right icon is visible. Check **HUD icons** under **Automatic feedback**. If the captured image is black, try borderless windowed mode. |
| RDR2 keeps the wrong effect | Open the **Weapons** tab again, hold the red highlight on a single known icon and close the wheel. Check **Radial menu** and **Switch triggers from highlighted wheel icons** under **Automatic feedback**. |
| Requiem misses a weapon change | Check **Shortcut HUD** and **HUD icons** under **Manage Game Profiles → re9.exe → Automatic feedback**. After returning to the game, use a shortcut or bring up the ammo display. |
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
| "DualSense is still visible" | Install HidHide and restart. |
| DualSense invisible to games after a crash | Start the app once: it turns hiding off on startup. Or open *HidHide Configuration Client* and untick *Enable device hiding*. |
| Inputs doubled in Steam games | Steam → Settings → Controller → turn off *PlayStation Controller Support*, or per game. |
| An online game rejects the controller | Some anti-cheat systems block virtual controllers; nothing to fix on our side. |

## Command line (optional)

Run these commands as administrator for diagnostics or a fixed base profile. Use the desktop app for automatic game switching and visual detection.

```
.venv\Scripts\python.exe src\bridge.py --profile 007_first_light
.venv\Scripts\python.exe src\bridge.py --list
.venv\Scripts\python.exe src\dualsense_reader.py      # raw controller values
.venv\Scripts\python.exe src\trigger_test.py          # cycle the trigger effects
```

## Developing

- [Work with an agent](AGENTS.md) to trace a profile, reproduce a detection issue or add a game using the [GitHub Copilot skill](.github/skills/dualsensebridge-profiles/SKILL.md).
- [Add a game profile](profiles/README.md) with its own executable mapping and optional model.
- [Train a visual model for your game](guide/README.md). Choose a HUD icon or a [first-person RGB model](guide/first-person/README.md), label screenshots and test the exported model with OpenCV.
- [Prepare training data and export an ONNX classifier](training/README.md). Training dependencies are separate from the desktop app.
- [Run the CI checks](.github/CI.md) locally or through the reusable Backend workflow.
- `scripts\setup.bat` once, then `scripts\build.bat` to build.
- **Auto-build while developing:** start `scripts\dev_watch.bat` (as administrator) and leave it open. Creating an empty file named `.rebuild` in the project folder closes the app, rebuilds `dist\DualSenseBridge.exe` and starts it again (`build_log.txt`, `build_status.txt`). An empty `.rundiag` runs `scripts\diag.py` and writes `diag_out.txt`.
- **Tests:** `scripts\test.bat` (or `python -m pytest tests`). Tests use simulated `hid` and `vgamepad` devices. Windows also runs the Tk interface tests. They cover the USB / Bluetooth report parsing, output reports and CRC, trigger effects, every profile, mapping, deadzones, gyro, Bluetooth haptics and the engine loop with a scripted controller. GitHub Actions runs them on pull requests and pushes to `main`. Release builds also run the desktop tests.
- README images: `scripts\screenshots.py` (run with the project's Python) re-creates `docs/screenshot-*.png` and `docs/demo.gif` from the real window with demo values.
- For releases, update `src/version.py`, the local installer version in `installer/DualSenseBridge.iss` and `CHANGELOG.md`. Pushing the matching `vX.Y.Z` tag starts the Windows release workflow.

## Project layout

```
DualSenseBridge/
├── profiles/              game folders and runtime models
│   └── profiles.json      shared trigger presets
├── guide/                 HUD, wheel and held item guides with worked examples
├── training/              labeled grids, preparation, fitting and export checks
├── requirements.txt      Windows app dependencies
├── requirements/         test and model checks with locked versions and hashes
├── src/
│   ├── app.py              desktop launcher
│   ├── bridge.py           command-line bridge launcher
│   ├── dualsense_reader.py controller diagnostics launcher
│   ├── trigger_test.py     trigger test launcher
│   ├── controller/         input, remapping, gyro, output and engine
│   ├── detection/          image recognition and foreground screen capture
│   ├── games/              catalog, personal profiles and feedback rules
│   ├── haptics/            audio and Bluetooth haptic data
│   ├── ui/                 main window, tray and editor tabs
│   ├── windows/            foreground process and HidHide integration
│   └── version.py          application version and repository
├── scripts/
│   ├── setup.bat          run from source: venv, packages, desktop shortcut
│   ├── build.bat          build the exe (and the installer if Inno Setup is installed)
│   ├── get_drivers.ps1    downloads the ViGEmBus / HidHide installers to bundle
│   ├── test.bat           runs the tests
│   ├── screenshots.py     README images from the real window
│   ├── demo_visuals.py    original wheel and scanner examples
│   ├── dev_watch.bat/.ps1 auto-rebuild helper for development
│   └── diag.py            diagnostics run by dev_watch
├── tests/                 pytest, no hardware needed
├── installer/DualSenseBridge.iss   Inno Setup script
├── assets/icon.ico
├── docs/how-it-works.svg
└── .github/workflows/
    ├── tests.yml          runs tests on pull requests and pushes to main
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
- [x] Local screen recognition for 007 First Light, Red Dead Redemption 2 and Resident Evil Requiem
- [x] Profile editor with live preview, your own profiles for any game
- [x] Gyro aiming, stick deadzones, button remapping
- [x] Automated tests (no hardware needed)

## Credits

The installer bundles the unmodified ViGEmBus (BSD-3-Clause) and HidHide (MIT) installers from Nefarius Software Solutions.


Built on [hidapi](https://github.com/trezor/cython-hidapi), [vgamepad](https://github.com/yannbouteiller/vgamepad), [ViGEmBus](https://github.com/nefarius/ViGEmBus) and [HidHide](https://github.com/nefarius/HidHide). DualSense report layouts follow the Linux `hid-playstation` driver and community documentation. The Bluetooth HD haptics protocol (report 0x32) was reverse-engineered by [SAxense](https://apps.sdore.me/SAxense) ([source](https://github.com/egormanga/SAxense), MPL-2.0); `bt_haptics.py` is an independent implementation from its description.

Not affiliated with Sony or Microsoft. DualSense and PlayStation are trademarks of Sony Interactive Entertainment; Xbox is a trademark of Microsoft.

## License

[MIT](LICENSE)
