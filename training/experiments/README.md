# Offline visual experiments

Use this folder to try an idea before adding it to a game profile. All commands in these guides start at the repository root. The checks use files on disk and work without a game or controller.

| Question | Where to start |
| --- | --- |
| Can a game-specific model recognize a chase camera? | [Driving classifier](driving/README.md) |
| Can a short sequence of frames time a contact vibration? | [Contact replay](impacts/README.md) |
| Can the automatic detector find a drawn wheel over a busy background? | [Menu replay](radial_menu/README.md) |
| How did the first small grayscale classifier work? | [Kernel ridge archive](kernel_ridge/README.md) |

Keep shared experiments here. The [RDR2 wheel model and replay](../games/red_dead_redemption_2/README.md) live in that game's training folder. A comparison that only changes how the 007 model is trained belongs in [that game's experiments](../games/007_first_light/experiments/README.md). The [training guide](../README.md) covers setup and reusable model tools.
