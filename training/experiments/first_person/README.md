# How much of the first-person view should the model see?

The [general trainer](../../first_person/README.md) is a reusable command. This experiment asks a narrower question about the [Metro Exodus screenshots](../metro_exodus/README.md). If a character is holding a map, is the bottom of the view enough to recognize it?

We trained a new network for each smaller area. Feeding a different crop to a trained network would change its input without giving it a chance to learn the new layout.

| Crop | Left | Top | Width | Height | Correct on first test | Correct on extra pages |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Wide reference | 4.5% | 6.5% | 91% | 79% | 210/212 | 84/85 |
| Middle | 20% | 27.5% | 60% | 45% | 200/212 | 76/85 |
| Lower middle | 20% | 55% | 60% | 45% | 204/212 | 73/85 |

**Moving the same crop down helped find more maps.** Across both sets the lower crop detected 28 of 30 maps. The middle crop detected 23. The lower crop also triggered on 18 of 267 non-map images, compared with 14 for the middle crop. The wide view found all 30 with three false detections. This comparison supports keeping the wide view for this map. The best area for another item may be different.

Compare [a map the lower crop recovered](../metro_exodus/images/psu-036.jpg), [one both small crops missed](../metro_exodus/images/psu-163.jpg) and [ordinary gameplay](../metro_exodus/images/et-v-024.jpg). For the underlying scores, see the [per-frame table](metro_exodus/csv/predictions.csv) and [confusion matrices](metro_exodus/summary.json).

## Repeat the comparison

Use the [training environment](../../README.md#check-the-saved-models) and run from the project root.

```powershell
# Only read and evaluate the saved models
build/cnn/Scripts/python.exe -m training.experiments.first_person.regions --check

# Train both alternatives into a new directory
build/cnn-cuda/Scripts/python.exe -m training.experiments.first_person.regions --device cuda --output build/region-comparison
```

For CPU training use the CPU environment and `--device cpu`. Scores can differ between machines. Existing run directories are protected against replacement.

- [regions.py](regions.py) defines the three rectangles as fractions of the game window. The two small rectangles have the same size, so only their vertical position changes. The wide reference also changes the amount of visible context.
- The [shared CNN trainer](../gameplay/train.py) uses the existing 127 training frames, 71 validation frames, 96 × 64 RGB input, seed 704 and 60 epochs. The baseline uses the [existing map network](../metro_exodus/layout_jitter/models/equipment.onnx). The [middle](metro_exodus/middle/equipment.onnx) and [lower](metro_exodus/lower/equipment.onnx) models use the same structure and a fixed 0.80 threshold. The [training record](metro_exodus/training.json) lists the selected epochs, model hashes and OpenCV checks. Each alternative has its own `csv/equipment.csv` loss history.
- [test_regions.py](test_regions.py) checks for accidental changes in model settings, test-image use during training and differences in the exported predictions.
- The 212 and 85 evaluation frames were already viewed in earlier experiments. This is a follow-up comparison on saved images. It cannot establish the best location for other objects, other games or a live capture.
