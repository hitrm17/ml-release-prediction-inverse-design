# Machine learning for release prediction and inverse formulation design

Can a model predict how much of a drug a formulation will release over time? Can it then find existing formulations whose predicted curves come closest to a target?

This project uses **181 experimental profiles** of long-acting injectables to study both questions. A tuned LightGBM model predicts cumulative in-vitro release after 48 hours. A separate search compares eligible formulations against four hypothetical target curves.

[Held-out evaluation](05_final_model_evaluation.ipynb) · [Inverse design](08_inverse_formulation_design.ipynb) · [Results in JSON](docs/results.json)

**Explore the results offline.** Download the repository as a ZIP, extract it and open **docs/index.html**. Choose a target to compare its curve with the top prediction and inspect the three closest matches. The report uses saved outputs and runs without Python, a server or an API key.

## What the model learned

| Test measure | Result |
| --- | ---: |
| Held-out profiles | 37 |
| Held-out measurements | 615 |
| R² across measurements | 0.7899 |
| Mean absolute error across measurements | 8.81 percentage points |
| Root mean squared error across measurements | 13.00 percentage points |
| Mean absolute error with equal weight per profile | 10.92 percentage points |

Splitting by profile keeps repeated measurements from a single experiment together. The development set contained 144 profiles. Five-fold grouped cross-validation compared linear regression, ridge regression, support vector regression, random forest, XGBoost and LightGBM against a dummy baseline. The final 14-feature model used 400 trees. Bounded isotonic regression kept each predicted cumulative release curve nondecreasing and within 0–100%.

![Examples of strong and weak predictions for held-out experimental profiles](docs/profiles.png)

**Where the model struggled.** The bounded prediction intervals covered 97.56% of individual observations. They covered every measurement in only 31 of the 37 test profiles (83.78%), below the 90% target. [See the coverage figure](docs/coverage.png).

**What influenced predictions.** Native LightGBM SHAP contributions identified time as the strongest feature. The same five features led on both splits. The notebook verified that the contributions plus baseline reproduced all 3,040 raw predictions. [Compare feature importance](docs/shap.png).

## Inverse design

Starting with 139 distinct formulations from the development data, the search filtered by drug identity and available time range. It evaluated 47 unique formulations across 84 eligible candidate–target pairs. For each target, the ranking minimized the mean absolute gap between the predicted and desired release at five equally weighted time points.

| Scenario | Eligible candidates | Closest predicted match | Target MAE (percentage points) |
| --- | ---: | --- | ---: |
| PTX · 30 days | 28 | CAND_109 | 5.61 |
| PTX · 60 days | 23 | CAND_099 | 6.74 |
| PTX · 90 days | 14 | CAND_101 | 5.18 |
| LDC · 30 days | 19 | CAND_054 | 3.84 |

![Comparison of predicted curves and four hypothetical release targets](docs/inverse.png)

The target errors measure agreement with desired curves. Only the forward model was evaluated against held-out measurements. Uncertainty analysis did not establish a clear winner for any target. The ranked candidates require experimental validation.

## Notebook guide

| Notebook | Focus |
| --- | --- |
| [00 · Environment](00_environment_setup.ipynb) | Python and package checks |
| [01 · Exploration](01_data_exploration.ipynb) | Data checks, distributions and unusual measurements |
| [02 · Preprocessing](02_data_preprocessing.ipynb) | Profile grouping, feature sets and train/test split |
| [03 · Benchmarks](03_baseline_model_development.ipynb) | Six regressors and a dummy baseline |
| [04 · Optimization](04_model_optimization.ipynb) | Hyperparameter search, selection and curve correction |
| [05 · Evaluation](05_final_model_evaluation.ipynb) | Frozen model performance and residuals |
| [06 · Uncertainty](06_uncertainty_quantification.ipynb) | Out-of-fold calibration and held-out coverage |
| [07 · Explainability](07_model_explainability.ipynb) | SHAP contributions and consistency checks |
| [08 · Inverse design](08_inverse_formulation_design.ipynb) | Target matching, shortlists and uncertainty |

## Reviewing and reproducing the work

Run `python verify.py` with Python 3.11 or later. This check uses only the standard library. It checks the archive, recomputes four target errors from the saved curves and compares the rankings with the report. It does not train the model or reproduce the full experiment.

This repository is a research archive. It preserves the nonempty source cells and selected saved tables, figures and summaries from the original run. Most outputs, local logs, machine details, raw data and model checkpoints are omitted. The notebook files differ from the originals, so original notebook checksums will also differ.

For a full rerun, use an isolated project folder. The original workflow used Python 3.11, Jupyter and the libraries in [requirements.txt](requirements.txt). The dependency list is a guide. Some cells restore previous sessions and expect local paths and particular timestamped checkpoints. Review the cells before execution.

1. Obtain the original 14- and 17-feature data from the source below. Notebook 02 expects `Data/Raw_data/Dataset_14_feat.tsv` and `Data/Raw_data/Dataset_17_feat.tsv` relative to the working directory. The original files contained Excel workbooks despite their suffix. Confirm the workbook format and the integrity checks in 02.
2. Review 00–03 to prepare the environment, processed datasets and grouped splits. Keep the notebooks together at the project root. Later notebooks refer to `Path.home() / "MTech_LAI_Project"`.
3. Regenerate the intermediate files in `Data/Processed_data` and `Outputs`, or use the corresponding original archive. Update paths and checkpoint manifests to reference the matching artifacts before proceeding through 04–08. The notebooks cannot run end to end from this download alone.

## Data and scope

The notebooks use data associated with [The Matter Lab’s long-acting injectables repository](https://github.com/the-matter-lab/long-acting-injectables) and its [research preprint](https://doi.org/10.26434/chemrxiv-2021-mxrxw-v2). The metrics on this page come from this project's saved notebook outputs. The work concerns in-vitro release and computational screening. It has no clinical or manufacturing validation.
