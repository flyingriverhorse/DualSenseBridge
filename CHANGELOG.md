# Changelog

## 0.4.2

- Added automatic DualSense trigger feedback for Resident Evil Requiem. The app reads the highlighted weapon shortcut and checks the equipped icon beside the ammo count. The effect stays active when the HUD fades.
- Added a reusable **Shortcut HUD** reader for reassignable slots. Each game supplies its layout and icon library. Players can switch shortcut and equipped HUD recognition on or off independently.
- Added a Requiem gallery with 42 recorded frames and a library of 18 weapons. Compare the two readers separately or together during a swap.

## 0.4.1

- Added a chase camera model for 007 First Light. The racing effect can stay active through weaker views and short camera changes. NanoDet remains available as a fallback.
- Added per-game driving thresholds and support for a local chase model in a game profile.
- Added a gallery home page and a six-step 007 replay showing how frame scores and recent matches affect the triggers.
- Moved the 007 and Red Dead Redemption 2 training projects directly under `training/`. The 007 HUD and chase projects have separate training scripts, inputs and model files.

## 0.4.0

- Simplified Home to show the current game, item, effect and available match score. Manage Game Profiles holds optional teaching and detection controls. Advanced Settings contains manual profiles, the editor and diagnostics.
- Added Red Dead Redemption 2 trigger switching from highlighted wheel icons. The profile also supports direction-only tracking and 71 English Story Mode suggestions in the HUD editor.
- Added automatic per-game recognition for moving HUD icons, radial menus, held items and chase cameras. Supported profiles load their own images, regions and model settings.
- The selection wheel holds the current effect while browsing. After it closes, the equipped item or HUD icon determines the effect. Older wheel images still work and the app ignores previous slot presets.
- Added automatic detection for centered wheels without reference images and a first-person RGB training guide with PyTorch and OpenCV export checks.
- Moved optional input actions, combinations and persistent slots to Button rules. New visual profiles work without controller shortcuts. Driving can start without a pedal press.
- Grouped the source into controller, detection, games, haptics, UI and Windows packages while preserving the original launchers.
- Enabled automatic Xbox mode and local detection for 007 First Light and Red Dead Redemption 2. Saved user rules and detection switches take precedence. Removed the old static catalog and native game list. Saved personal profiles and preferences stay in place.
- Added per-game dynamic trigger switching in Xbox mode, local HUD calibration and automatic driving detection with NanoDet.
- Trained a 5,692-parameter PyTorch CNN on 007 gameplay HUD crops. OpenCV runs the packaged ONNX export locally. Personal templates take priority and an unknown class rejects unfamiliar icons.
- Kept automatic discovery for new game folders. Each game can supply its own model and ordered effect labels.
- Added 435 reviewed screenshots and matching PGM inputs, an offline visual gallery, a separate kernel ridge archive and a reusable Windows and Ubuntu test workflow.
- Added an optional tap and hold rule for Square / Xbox X. The 007 HUD profile relaxes the triggers when no item is recognized.

## 0.3.0

- **Profile editor** (new tab): build L2 / R2 effects with sliders, see them on a 10-zone strip with your trigger's position, and feel every change on the controller live (Xbox mode on or off; it stops when you leave the tab). Save them as your own profiles (★), kept in your user folder (`my_profiles.json` under AppData) so updates never overwrite them. **Copy JSON** to share one.
- **Add any game:** give your profile the game's .exe (**Browse…** or **Game in front**) and it switches on by itself when the game starts, also for games that are not in the built-in list. It replaces an earlier "Remember for this game" for that .exe.
- **Controls** (new tab): deadzone per stick (radial, no jump at the edge), trigger deadzone and full-press point, and remap any button to any Xbox button, LT/RT full press or nothing (e.g. Touchpad → Back). The defaults behave exactly as before.
- **Gyro aiming** (new tab): turn the controller to move the right stick, so it works in any Xbox game. Active while L2 is held, always, while L1 is held or while touching the touchpad; turn or lean; invert; sensitivity, jitter filter and game-deadzone skip; automatic drift correction and a Calibrate button. DualSense and DualShock 4, USB and Bluetooth.
- **HD haptics over Bluetooth (experimental):** the game's sound drives the actuators over Bluetooth too (report 0x32, 3 kHz, protocol research by SAxense). The game's rumble is mixed in as tones. USB stays the best quality.
- Fixed the update check and the "Releases" link: they pointed to an old repository name and always failed. 0.2.0 cannot tell you about this release, so update by hand once.
- Automated tests (315, no controller or driver needed) for report parsing, output reports and CRC, trigger effects, every profile, mapping, gyro, Bluetooth haptics and the engine loop. GitHub Actions runs them on every push and before every release build.
- README screenshots for every tab.

## 0.2.0

- **Automatic per game:** the game in front switches the trigger profile and Xbox mode by itself. Built-in .exe list for many games, "Remember for this game" for the rest; native DualSense games (Cyberpunk 2077, Sony ports, Silent Hill 2) turn Xbox mode off.
- **Sound to vibration (experimental):**
  - **HD haptics** for a DualSense on USB: the game's audio is sent to the controller's haptic channels (3–4), with the game's rumble mixed in as low tones. The app leaves the controller's rumble-emulation mode while this runs, which is what lets the audio through.
  - **Rumble motors** over USB and Bluetooth: bass → left, high sounds → right, on top of the game's own rumble.
  - Settings: HD or motors, which output to listen to, strength, sensitivity, and a test sound.
- **Light bar:** automatic color by mode (green = Xbox mode, blue = off, red = low battery), your own color, or off, with brightness.
- **Trigger kick:** optional short kick in both triggers when the game rumbles (DualSense).
- **More trigger effects and presets:** slope, multi-zone, bow, galloping and machine effects; 16 presets with clicks placed where Xbox games register a press; three Silent Hill f variants.
- **DualShock 4 support:** mapping, rumble, light bar, battery (adaptive triggers are DualSense-only). Not yet tested on hardware.
- Low-battery notification, update check, Settings tab.
- Xbox mode off no longer touches the triggers, so games with native DualSense support keep their own effects.
- Installer (`DualSenseBridge-Setup.exe`) that also installs ViGEmBus / HidHide, plus a portable zip.

## 0.1.0

- First public version: DualSense as a virtual Xbox 360 controller over USB and Bluetooth, analog triggers, rumble, HidHide hiding, experimental trigger profiles, window + tray app.
