# Offline visual experiments

Use this folder to try an idea before adding it to a game profile. All commands in these guides start at the repository root. The checks use files on disk and work without a game or controller.

| Question | Where to start |
| --- | --- |
| Can I see the labels, crops and model decisions without installing Python? | [Offline frame gallery](gameplay/gallery/index.html) |
| How do we check first-person maps, game menus and HUD prompts on real screenshots? | [Gameplay experiments](gameplay/README.md) |
| Is a lower crop better than the middle of the screen? | [First-person crop comparison](first_person/README.md) |
| Can the automatic detector find a drawn wheel over a busy background? | [Menu replay](radial_menu/README.md) |
| How did the first small grayscale classifier work? | [Kernel ridge archive](kernel_ridge/README.md) |

Keep shared experiments here. A comparison that only changes how the 007 model is trained belongs in [that game's experiments](../007_first_light/experiments/README.md). The [training guide](../README.md) covers setup and reusable model tools.
