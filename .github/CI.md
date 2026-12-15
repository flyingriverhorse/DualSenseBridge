# DualSenseBridge Python checks

[Tests](workflows/tests.yml) calls [Backend](workflows/backend.yml) for pull requests, pushes to main and manual runs. The reusable workflow follows Koloni's Python checks. DualSenseBridge runs the full desktop suite on each OS because it finishes in seconds. No frontend or API generation is required.

| Input | Default | Purpose |
| --- | --- | --- |
| `python-version` | `3.12` | Interpreter for the selected runner |
| `os` | `ubuntu-latest` | Select Ubuntu or Windows |
| `lint` | `true` | Run quality checks and reproduce the models |
| `coverage` | `false` | Measure branch coverage in src and upload coverage.xml for three days |

The caller runs Ubuntu and Windows in parallel. Windows exercises the Tk UI. Both use fake controller devices. Ubuntu also runs lint, export verification and coverage. Backend can be run separately from the Actions tab with different inputs.

## Local checks

Use a clean Python 3.12 environment from the repository root. No controller drivers are required.

```powershell
python -m pip install -r .github/requirements-ci.txt -r .github/requirements-lint.txt
python -m pip install -r training/games/007_first_light/cnn/requirements.txt
python -m pytest -q --cov=src --cov-branch --cov-report=xml tests
python -m pytest -q training
ruff check --select E4,E7,E9,F src scripts tests training .github/scripts
ruff format --check training src/detection/hud_model.py src/detection/hud_cnn.py tests/test_hud_model.py tests/test_hud_cnn.py .github/scripts
python .github/scripts/check_file_size.py
ty check --extra-search-path training/games/007_first_light training src/detection/hud_model.py src/detection/hud_cnn.py .github/scripts
pyrefly check --search-path . --search-path training/games/007_first_light training src/detection/hud_model.py src/detection/hud_cnn.py .github/scripts
vulture src training .github/scripts --min-confidence 80 --ignore-names it,in_data,time_info,led_number,user_data
```

Ruff lint and the 1,500-line limit cover Python sources across the repository. Formatting and type checks focus on the training pipeline, classifier and CI scripts. Vulture excludes required callback arguments. The model job checks all 435 original 007 crops and hashes, runs two PyTorch epochs, checks OpenCV parity and verifies the stored evaluation. The 60-epoch runs remain offline. The extra search path lets type checkers handle the numeric game folder. The desktop suite runs without PyTorch.

Adding a game dataset under `training/experiments/kernel_ridge/<game>/samples.csv` automatically adds its export to the training checks.
