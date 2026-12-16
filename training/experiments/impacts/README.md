# Punch contact replay

The [trainer](train.py) tests whether the last three gameplay views contain enough motion and contact information to time a vibration. You can use clips from any game. Train and evaluate each game separately. The desktop app still uses button rules for melee feedback. See the [007 pilot results](../../games/007_first_light/experiments/video-replay.md) for known limitations.

## Prepare a recording

Record short gameplay clips at a constant 30 or 60 fps. Use several fights, camera distances, lighting conditions and opponents. Include misses, blocks, dodges, incoming hits, running, climbing, camera cuts and other uses of X. A clip of driving or a menu is also a useful negative example.

Step through each clip and mark the first visible frame of **each contact**. Record milliseconds from the start of that file. For example, frame 90 counting from zero at 60 fps is 1500 ms. Include a short lead-in and follow-through. Give each contact exactly one label.

| What happened | Column | Simulated vibration |
| --- | --- | --- |
| Opponent blocks the player's punch | `blocked_ms` | Light |
| Player lands a punch | `contacts_ms` | Normal |
| Player takes a punch, kick or other blow | `received_ms` | Strong |
| Miss, dodge or no contact | Leave unmarked | Off |

Keep the videos and a UTF-8 `labels.csv` together in a fresh local folder such as `build/contacts`. This example illustrates the format. Replace every time with your own annotations.

```csv
file,session,split,contacts_ms,blocked_ms,received_ms
fight-a.mp4,warehouse,train,1500 2133 4050,2850,3517
misses.mp4,warehouse,train,,,
fight-b.mp4,street,test,1183 2950,650,4133
driving.mp4,road,test,,,
```

Keep all clips from one recording session in the same split. Reserve independent sessions for the test. The loader rejects repeated files and session names shared between splits. Use short clips because it holds the decoded windows in memory.

## Run and interpret the replay

Use the [training environment](../../README.md#choose-a-training-device) from the repository root. Choose a new output directory for each run.

```powershell
build/cnn/Scripts/python.exe -m training.experiments.impacts.train build/contacts/labels.csv build/contact-run-01
```

The trainer samples at 20 Hz and stacks three 160 × 90 grayscale frames in chronological order. The newest frame is the decision time. Training labels cover the first 100 ms from contact. The [small CNN](../first_person/train.py) starts from random weights and sees a balanced sample of contact and other windows. The run writes `impacts.onnx`, compares PyTorch and OpenCV outputs, then evaluates the test clips with OpenCV.

The trainer uses background and the contact types you label. Every contact type in the test clips must appear in training. Leave ambiguous examples out of a pilot. Check `classes.json` for the output order. A contact class scoring at least 0.8 produces one simulated pulse. The background score must rise above 0.6 to rearm the detector. Review each test clip in `replay.json`.

| Field | How to read it |
| --- | --- |
| `delay_ms` | One delay for each pulse matched to a contact in the first 100 ms. This measures video timing only. |
| `missed_ms` | Contact times without a timely pulse. |
| `false_pulses_ms` | Extra, early or late pulses, including pulses on clips without contacts. |
| `pulses` | Time, expected class, predicted class and simulated strength. A timely pulse can still have the wrong strength. |

Review individual errors and false pulses per minute before considering live use. A live implementation also needs to measure capture, inference and controller latency. The existing HUD loop waits 150 ms between samples and cannot deliver this cadence. A live reader would need faster sampling, a single pulse per event, a reset on focus loss and suppression of the X rule while visual feedback is active. Keep experimental weights out of the shipped profile.
