# DualSenseBridge repository instructions

Use the [guide](guide/README.md) for user scenarios and the [game profile skill](.github/skills/dualsensebridge-profiles/SKILL.md) when adding, validating or troubleshooting a game. Answer in the user's language. Follow the English terminology in the existing UI and guides when editing them.

## Where changes belong

- [src/games](src/games/) loads the catalog, game folders and feedback settings. The shared catalog is [profiles/profiles.json](profiles/profiles.json). Prefer a game folder and existing readers for new games.
- [src/detection](src/detection/) owns image processing, source priority and stable decisions. Keep UI-specific geometry for exceptional layouts in [src/games](src/games/). Keep device writes in [src/controller](src/controller/).
- [src/ui](src/ui/) owns the Windows interface. Reproduce feedback changes with the hidden Tk fixtures and simulated controller before relying on live behavior.
- [guide](guide/README.md) contains authoring instructions and examples. Keep each edited draw.io source and its SVG preview consistent.
- [training](training/README.md) contains offline training, replay tools and galleries. Keep each game's work directly under `training/<game>/`, with separate folders for independently trained models. Write practice runs to a fresh output directory. Review replay results before replacing a shipped model or refreshing generated data.

## Adding or extending a game

- Reuse a reader when the layout fits. Keep reusable matching and decisions in `src/detection/`. Register new game-specific readers in [vision.py](src/games/vision.py). Keep capture regions, model files, reference images and preset mappings in `profiles/<game>/`.
- For reassignable slots, identify the highlighted item by its icon. Test the same item in different positions and a different item in the same position. When multiple readers work together, replay each alone and in combination. Check conflicting readings, hidden HUDs, unknown icons and focus loss.
- Check weapon coverage against a named reference list, the model's ordered classes, labeled samples and preset mappings. Count unique weapons per reader. Report missing items and items supported by only one reader. Editor suggestions alone do not establish recognition.
- For a new visual model or reader, add or refresh `training/<game>/gallery/index.html` with reviewed frames and actual replay decisions. Link it from the [gallery home page](index.html), register it in [make_site.py](training/make_site.py) and update the [navigation tests](training/test_gallery_site.py), guide and relevant READMEs.
- Run `python -m training.make_site <fresh-destination>` for gallery changes. Check local and exported navigation, playback and mobile layout. Exclude raw recordings and private training data. Distinguish a local preview from a [Pages deployment](.github/workflows/pages.yml) on `main`.

## Verification

Run the relevant checks from the repository root. See [CI setup](.github/CI.md) for environments and quality checks.

- `python -m pytest -q tests` exercises the application with fake devices. Windows also exercises the Tk interface.
- `python -m pytest -q training` checks datasets, training tools and exports. Use the training environment for this suite.
- For catalog or packaging changes, check [release.yml](.github/workflows/release.yml), [build.bat](scripts/build.bat), [dev_watch.ps1](scripts/dev_watch.ps1) and [the installer](installer/DualSenseBridge.iss). Verify the catalog and runtime assets in the package as well as the checkout.

Use isolated settings and fixtures for tests. The developer rebuild watcher stops the running application, and build scripts may fetch drivers. Choose the narrowest check that exercises the change. Report what was tested offline and whether any live game or hardware was exercised.
