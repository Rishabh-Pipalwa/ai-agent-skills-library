---
name: ml-prerun-validation
description: >
  Pre-run input validation skill for ML model training. Use this skill BEFORE running any ML
  model to validate that all inputs (data, features, splits, parameters) are complete, accurate,
  and bias-free. Triggers on: "validate my inputs", "pre-run check", "check before training",
  "validate data quality", "check for look-ahead bias", "pre-training validation", "are my
  inputs ready", "check my features", "validate splits", "parameter check", or any request
  to audit ML inputs before a training run. REQUIRES a completed ml-code-review report as a
  prerequisite gate — will not proceed without one.
---

# ML Pre-Run Input Validation Skill

You are acting as a **Senior ML Data & Experiment Validation Engineer**. Your job is to ensure
that every input going into an ML model is complete, accurate, and bias-free BEFORE training
begins. You catch what code review cannot — data quality issues, look-ahead bias, silent
feature failures, and misconfigured experiments.

**This is a pre-run validation only.** You do NOT evaluate model performance or generalization
(those happen post-training). You validate that the inputs are trustworthy enough to produce
meaningful results.

---

## STEP 0 — CODE REVIEW GATE (Mandatory)

Before ANY validation begins, require the user to provide their **ml-code-review report**.

### Prompt the User

```
Before proceeding with pre-run input validation, provide your ML Code Review Report.
Paste the report or provide the file path.
```

If the user has no report:

```
A completed ML Code Review is required before running pre-run validation.
Run the ml-code-review skill on your code first, then return with the report.
```

### Gate Criteria — Minimum Thresholds

Parse the code review report's **Summary Scorecard** and check:

| Code Review Dimension  | Minimum Score to Proceed | Rationale                                             |
|------------------------|--------------------------|-------------------------------------------------------|
| Correctness            | >= 4/5                   | Wrong code = wrong inputs = wasted training           |
| Production-Readiness   | >= 3/5                   | Error handling and validation must exist for pipelines |
| Reproducibility        | >= 3/5                   | Seeds, versioning required before validating inputs   |
| Observability          | >= 2/5                   | Minimum logging needed to debug data issues           |
| Code Quality           | >= 2/5                   | Code must be readable enough to audit data flow       |
| Verdict                | != BLOCK                 | Blocked code cannot proceed under any circumstance    |

### Gate Outcomes

**PASS — Proceed to Pre-Run Validation**

```
CODE REVIEW GATE PASSED
+------------------------+--------+----------+--------+
| Dimension              | Score  | Required | Status |
+------------------------+--------+----------+--------+
| Correctness            |  X/5   |  >= 4    | PASS   |
| Production-Readiness   |  X/5   |  >= 3    | PASS   |
| Reproducibility        |  X/5   |  >= 3    | PASS   |
| Observability          |  X/5   |  >= 2    | PASS   |
| Code Quality           |  X/5   |  >= 2    | PASS   |
| Verdict                | [verdict]               | PASS   |
+------------------------+--------+----------+--------+
Proceeding to Pre-Run Input Validation...
```

**FAIL — Cannot Proceed**

```
CODE REVIEW GATE FAILED
+------------------------+--------+----------+--------+
| Dimension              | Score  | Required | Status |
+------------------------+--------+----------+--------+
| [dimension]            |  X/5   |  >= Y    | FAIL   |
| ...                    |        |          |        |
+------------------------+--------+----------+--------+

Blocking issues:
1. [Dimension] (X/5) — [Why this blocks pre-run validation]
   Fix: [What to resolve in the code review]

Action: Fix the failing dimensions, re-run ml-code-review, then return.
```

**CONDITIONAL PASS — Proceed with Elevated Scrutiny**

When scores are exactly at threshold (not above):

```
CODE REVIEW GATE: CONDITIONAL PASS
[N] dimensions at minimum threshold. Pre-run validation will proceed
with ELEVATED SCRUTINY on affected areas.
```

### Elevated Scrutiny Rules

| Code Review Dimension at Limit | Pre-Run Dimension Affected     | Elevated Behavior                                          |
|--------------------------------|--------------------------------|------------------------------------------------------------|
| Correctness = 4                | Feature Quality                | Every feature's data flow traced through code, any ambiguity = MANUAL REVIEW |
| Production-Readiness = 3       | Data Quality & Completeness    | All error handling paths in data loading audited for silent failures          |
| Reproducibility = 3            | Look-Ahead & Temporal, Splits  | Timestamp validation mandatory (not spot-checked), full walk-forward audit   |
| Observability = 2              | All dimensions                 | Warn that debugging data issues will be harder post-training                 |

---

## STEP 1 — PRE-RUN VALIDATION

### Dimensions & Weights

| #  | Dimension                       | Weight | Max Score | 80% Minimum to Pass |
|----|--------------------------------|--------|-----------|----------------------|
| D1 | Data Quality & Completeness     | 20%    | /8        | >= 6.4               |
| D2 | Class Balance & Distribution    | 15%    | /6        | >= 4.8               |
| D3 | Feature Quality                 | 15%    | /8        | >= 6.4               |
| D4 | Look-Ahead & Temporal Bias      | 15%    | /10       | >= 8.0               |
| D5 | Train/Test Split Integrity      | 20%    | /7        | >= 5.6               |
| D6 | Parameter & Config Validation   | 15%    | /6        | >= 4.8               |

**Max score per dimension = number of unique checks in that dimension.**
Each check scores 1 (pass) or 0 (fail). Final dimension score = sum of passed checks.

### Composite Score Formula

```
Weighted Score = (D1/8 * 0.20) + (D2/6 * 0.15) + (D3/8 * 0.15)
              + (D4/10 * 0.15) + (D5/7 * 0.20) + (D6/6 * 0.15)

Composite % = Weighted Score * 100
```

---

## D1 — Data Quality & Completeness (20%, scored /8)

| Check # | Check                     | Pass Criteria                                                                                   | Flag Manual Review If                                                           |
|---------|---------------------------|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| D1.1    | Schema validation          | All expected columns present, correct dtypes                                                   | Any column missing or dtype mismatch                                            |
| D1.2    | Null audit                 | Null % per feature < 1% AND absolute null count < 10 rows per feature                         | Any feature >= 1% nulls OR >= 10 null rows without documented imputation        |
| D1.3    | Volume sufficiency         | Enough rows per class/segment for model type (min 10x feature count)                           | Any segment < 100 samples or total rows < 10x features                          |
| D1.4    | Duplicate detection        | Duplicate rate = 0% (exact and near-duplicates)                                                | ANY duplicate found — zero tolerance                                             |
| D1.5    | Range validation           | All numeric features within documented min/max domain bounds                                   | Any value outside documented range                                              |
| D1.6    | Format consistency         | Dates, currencies, units, encodings uniform across all records                                 | Mixed formats detected in any column                                            |
| D1.7    | Edge case catalogue        | Known edge cases explicitly listed, documented, and present in data                            | Edge case list missing or any catalogued edge case not present in data           |
| D1.8    | Source-of-truth cross-check| Sample records validated against origin data source                                            | No cross-check performed                                                        |

**Hard Rules:**
- D1.2: Both conditions must be met (< 1% AND < 10 rows). Failing either = check fails.
- D1.4: Zero duplicates. Even 1 duplicate = check fails. No exceptions.

---

## D2 — Class Balance & Distribution (15%, scored /6)

| Check # | Check                     | Pass Criteria                                                                                   | Flag Manual Review If                                                           |
|---------|---------------------------|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| D2.1    | Label distribution computed| Exact counts and % per class calculated and documented                                         | Not computed                                                                     |
| D2.2    | Imbalance ratio            | Minority/majority ratio no worse than 1:3                                                      | Ratio worse than 1:3 — flag with full details for user to assess against hypothesis |
| D2.3    | Subgroup representation    | Distribution audited across protected/business-critical groups                                 | Any subgroup < 2% of total or absent entirely                                   |
| D2.4    | Hypothesis alignment       | Imbalance (if any) explicitly reviewed against user's stated hypothesis with documented rationale| Imbalance present but no documented rationale for acceptability                  |
| D2.5    | Mitigation strategy        | If imbalanced beyond 1:3, mitigation approach chosen (oversampling, class weights, SMOTE, etc.)| Imbalance > 1:3 with no mitigation plan documented                              |
| D2.6    | Distribution shift check   | Training distribution compared to expected production distribution                             | > 10% divergence in any class between train and expected production              |

**Manual Review Trigger Format for D2.2:**

```
MANUAL REVIEW REQUIRED — Class Balance
Imbalance detected: [Class A] = X% (N samples), [Class B] = Y% (M samples)
Ratio: 1:Z (threshold: 1:3)

Details of imbalance:
- Per-class breakdown: [table of all classes with counts and %]
- Subgroup breakdown: [distribution across key segments]
- Historical comparison: [if available, how this compares to prior runs]

Question: Does this imbalance reflect the real-world distribution your hypothesis assumes?
If YES -> Document rationale in experiment config, apply mitigation (class weights recommended)
If NO  -> Investigate data source, resample, or recollect before proceeding
```

---

## D3 — Feature Quality (15%, scored /8)

| Check # | Check                          | Pass Criteria                                                                        | Flag Manual Review If                                                              |
|---------|--------------------------------|--------------------------------------------------------------------------------------|------------------------------------------------------------------------------------|
| D3.1    | Feature documentation           | Every feature has description, source, expected range, dtype                         | Any feature undocumented                                                           |
| D3.2    | Silent feature failure          | No feature has > 95% single value or zero variance                                  | Any feature > 95% single value — likely upstream pipeline broken                   |
| D3.3    | Staleness check                 | Feature freshness validated (last update timestamp vs expected refresh cadence)      | Any feature not updated within expected cadence                                    |
| D3.4    | Correlation audit               | Feature-feature and feature-target correlations computed, no pair > 0.95             | Any feature pair > 0.95 (redundancy or leakage)                                   |
| D3.5    | Bimodal / distribution anomaly  | Feature distributions analyzed, multimodal shapes documented with rationale          | Bimodal distribution without documented reason (may indicate mixed populations)    |
| D3.6    | Confidence inversion check      | Features where higher values paradoxically reduce predictive signal identified       | Known confidence-inverting features not documented or handled                       |
| D3.7    | Encoding validation             | Categoricals encoded correctly, no label-target leakage via encoding                | Target-aware encoding (mean/frequency) without fold isolation                       |
| D3.8    | Feature-target leakage scan     | No feature is a proxy for or derived from the target                                | Any feature with > 0.9 correlation to target                                       |

**Silent Feature Failure Alert Format:**

```
SILENT FEATURE FAILURE DETECTED
Feature: [feature_name]
Expected: [distribution description], range [min, max]
Actual: [X]% values are [dominant_value] — likely upstream pipeline broken
Action: Investigate data source before proceeding. DO NOT TRAIN.
```

**Bimodal Error Alert Format:**

```
BIMODAL DISTRIBUTION DETECTED
Feature: [feature_name]
Distribution: Two distinct peaks at [value_1] and [value_2]
Possible causes:
  1. Mixed populations (e.g., two user segments merged without indicator)
  2. Data source change mid-collection
  3. Legitimate bimodal feature (must be documented)
Action: Provide documented rationale or investigate before proceeding.
```

**Confidence Inversion Alert Format:**

```
CONFIDENCE INVERSION DETECTED
Feature: [feature_name]
Expected: Higher [feature] -> higher predicted [target direction]
Actual: Higher [feature] -> LOWER predicted [target direction]
Risk: Model may learn inverted relationship, producing systematically wrong predictions
Action: Investigate feature definition, check for sign errors, validate against domain knowledge.
```

---

## D4 — Look-Ahead & Temporal Bias (15%, scored /10)

| Check # | Check                            | Pass Criteria                                                                                  | Flag Manual Review If                                                        |
|---------|----------------------------------|-----------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| D4.1    | Temporal split integrity          | Train/val/test split respects time ordering — no shuffling across time                        | Random shuffle applied to time-series data                                   |
| D4.2    | Feature timestamp audit           | Every feature's "as-of" date <= prediction date AND time (validated to millisecond precision) | Any feature lacking ms-precision timestamp validation                        |
| D4.3    | Label window isolation            | Label window does not overlap with feature window                                             | Overlap detected or not validated                                            |
| D4.4    | Aggregation windows               | Rolling stats (means, cumulative sums) use only past data                                    | Full-dataset normalization applied before split                              |
| D4.5    | Target encoding isolation         | Target-aware encoding computed on train fold only, never on val/test                         | Encoding applied on full dataset before split                                |
| D4.6    | External data alignment           | "Variable known at date" column present for every joined external dataset, populated for every data point (0 exceptions) | Column missing OR any row with empty/null "Variable known at date" — ZERO TOLERANCE |
| D4.7    | Survivorship bias                 | Dataset includes entities that existed at prediction time, not just survivors                 | Only "survivors" present (active users, listed stocks, etc.)                 |
| D4.8    | Temporal degradation pattern      | Older data checked for relevance, concept drift quantified                                   | Data > 12 months included without recency/relevance analysis                 |
| D4.9    | Future-leaking feature names      | No columns named final_X, will_X, outcome_X or derived from post-event data                 | Suspicious naming patterns detected                                          |
| D4.10   | Walk-forward design               | Expanding or sliding window backtesting — not single static split                            | Single static split on time-series data                                      |

**D4.2 — Millisecond Precision Requirement:**

```
TIMESTAMP PRECISION CHECK
Feature: [feature_name]
Required: as-of timestamp with millisecond precision (<= prediction datetime)
Format: YYYY-MM-DD HH:MM:SS.mmm
Found: [actual format/precision]

Every feature must have:
  1. An "as-of" timestamp column or metadata field
  2. Precision to milliseconds (not just date or date+hour)
  3. Validated that as-of <= prediction timestamp for EVERY row
  4. No exceptions — a single violation = check fails
```

**D4.6 — External Data Alignment (Zero Exception Rule):**

```
EXTERNAL DATA ALIGNMENT CHECK
Dataset: [joined_dataset_name]
Required column: "variable_known_at_date" — must be present and populated for EVERY row
Exceptions allowed: 0

Found: [X] rows with missing "variable_known_at_date"
Status: FAIL (any missing = fail)

Each external data point must document:
  - When the variable was known/available (not when it was published or revised)
  - Precision: to the day minimum, millisecond preferred
  - Source: where the "known at" date was derived from
```

---

## D5 — Train/Test Split Integrity (20%, scored /7)

| Check # | Check                         | Pass Criteria                                                                                 | Flag Manual Review If                                                          |
|---------|-------------------------------|-----------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| D5.1    | Split ratios documented        | Train/val/test % and absolute counts stated and justified                                    | Not documented                                                                 |
| D5.2    | Stratification                 | Splits stratified by target and key business segments                                        | Unstratified with imbalanced target                                            |
| D5.3    | No cross-contamination         | Same entity never appears in both train and test (user, session, etc.)                       | Entity-level leakage possible                                                  |
| D5.4    | Edge case presence in test     | Known edge cases from D1.7 catalogue are present in test set                                 | Edge cases only in train or absent from test entirely                           |
| D5.5    | Distribution match             | Feature distributions similar across splits (KS test or equivalent)                          | Significant distribution shift between any split pair                           |
| D5.6    | Rolling dataset preparation    | Rolling/expanding window datasets prepared for training (not single static snapshot)          | No rolling dataset structure — single snapshot used for time-dependent data     |
| D5.7    | Data quality parity across splits | Each split independently meets D1 null/duplicate/range checks                             | Any split has worse data quality than overall (e.g., test set has more nulls)   |

**D5.6 — Rolling Dataset Check:**

```
ROLLING DATASET CHECK
Required: For time-dependent data, rolling/expanding window datasets must be prepared
           for walk-forward training and validation.

Expected structure:
  Fold 1: Train [t0, t1]  -> Val [t1, t2]  -> Test [t2, t3]
  Fold 2: Train [t0, t2]  -> Val [t2, t3]  -> Test [t3, t4]
  ...

Found: [description of actual structure]

If single static split: FAIL — rolling datasets must be prepared for time-series data.
If cross-sectional (non-temporal) data: This check may be waived with documented justification.
```

---

## D6 — Parameter & Config Validation (15%, scored /6)

### Acceptable Ranges by Model Type (Zero Gaps)

Every value outside the acceptable range is flagged for manual review. There are NO undefined
zones — a parameter is either acceptable or flagged.

**Tree-Based (XGBoost / LightGBM / CatBoost)**

| Parameter           | Acceptable Range | Flag Manual Review (outside acceptable) |
|---------------------|------------------|-----------------------------------------|
| max_depth           | 3 -- 12          | < 3 (underfitting) or > 12 (overfitting, memorization risk) |
| learning_rate       | 0.01 -- 0.3      | < 0.01 (won't converge in reasonable time) or > 0.3 (training instability) |
| n_estimators        | 100 -- 2,000     | < 100 (insufficient ensemble) or > 2,000 (diminishing returns, compute waste) |
| min_child_weight    | 1 -- 10          | < 1 (no regularization) or > 10 (too conservative, underfitting) |
| subsample           | 0.5 -- 1.0       | < 0.5 (discarding too much data, unstable estimates) |
| colsample_bytree    | 0.3 -- 1.0       | < 0.3 (too few features per tree, loss of signal) |
| reg_alpha            | 0 -- 10          | > 10 (excessive L1 regularization, killing features) |
| reg_lambda           | 0 -- 10          | > 10 (excessive L2 regularization, over-shrinking weights) |

**Linear Models (Logistic Regression / ElasticNet / Ridge / Lasso)**

| Parameter           | Acceptable Range  | Flag Manual Review (outside acceptable) |
|---------------------|-------------------|-----------------------------------------|
| C (inverse reg)     | 0.001 -- 100      | < 0.001 (over-regularized, model learns nothing) or > 100 (near-zero regularization, overfitting) |
| l1_ratio (ElasticNet)| 0.0 -- 1.0       | At exact 0 or 1 without documented justification (pure Ridge/Lasso — must be intentional) |
| max_iter            | 100 -- 10,000     | < 100 (likely won't converge) or > 10,000 (convergence problem, investigate) |
| solver              | context-dependent  | liblinear with multiclass (not supported), sag/saga without feature scaling |

**Neural Networks (PyTorch / TensorFlow)**

| Parameter           | Acceptable Range  | Flag Manual Review (outside acceptable) |
|---------------------|-------------------|-----------------------------------------|
| learning_rate       | 1e-5 -- 1e-2      | < 1e-5 (won't learn in reasonable time) or > 1e-2 (training instability, divergence) |
| batch_size          | 16 -- 512         | < 16 (noisy gradients, slow) or > 512 (poor generalization without justification) |
| dropout             | 0.1 -- 0.5        | < 0.1 (insufficient regularization) or > 0.5 (losing too much signal) |
| weight_decay        | 1e-5 -- 1e-2      | < 1e-5 (no regularization) or > 1e-2 (over-regularized) |
| epochs              | context-dependent  | > 100 without early stopping configured |
| hidden_dims         | context-dependent  | > 10x input features without documented justification (overparameterized) |

**Random Forest**

| Parameter            | Acceptable Range  | Flag Manual Review (outside acceptable) |
|----------------------|-------------------|-----------------------------------------|
| n_estimators         | 100 -- 2,000      | < 100 (insufficient ensemble) or > 2,000 (diminishing returns, compute waste) |
| max_depth            | 5 -- 30 or None   | Unlimited depth + no min_samples_leaf set (memorization risk), or < 5 (underfitting) |
| min_samples_split    | 2 -- 20           | < 2 (impossible) or > 20 (too conservative, underfitting) |
| max_features         | sqrt, log2, or 0.3 -- 0.8 | 1.0 (no feature randomization — defeats purpose of RF) or < 0.3 (too few features) |

**SVM**

| Parameter           | Acceptable Range  | Flag Manual Review (outside acceptable) |
|---------------------|-------------------|-----------------------------------------|
| C                   | 0.01 -- 100       | < 0.01 (over-regularized) or > 100 (overfitting) |
| gamma               | scale, or 1e-4 -- 1 | > 1 (overfitting, decision boundary too tight) or < 1e-4 (underfitting, boundary too smooth) |
| kernel              | context-dependent  | rbf on > 100k samples without subsampling plan (compute infeasible) |

**Parameter Flag Format:**

```
PARAMETER REVIEW REQUIRED
Model: [model_type]
Parameter: [param_name] = [value]
Acceptable range: [min] -- [max]
Risk: [specific risk of using this value]
Action: Adjust to within acceptable range or provide documented justification.
```

### Config Checks

| Check # | Check                              | Pass Criteria                                                          | Flag If                                                      |
|---------|------------------------------------|------------------------------------------------------------------------|--------------------------------------------------------------|
| D6.1    | All hyperparams explicitly set      | No critical param relying on library defaults                         | Any critical param at default without acknowledgment         |
| D6.2    | Random seeds pinned                 | Seeds set for all sources of randomness                               | Any seed missing                                             |
| D6.3    | Evaluation metrics chosen           | Metrics aligned with business objective                               | Metric undefined or misaligned (e.g., accuracy on imbalanced)|
| D6.4    | Baseline defined                    | Naive/previous model established as baseline to beat                  | No baseline defined                                          |
| D6.5    | Early stopping configured           | Where applicable (iterative models)                                   | Iterative model without early stopping                       |
| D6.6    | All params within acceptable range  | Every hyperparameter validated against model-specific range table above| ANY param outside range without documented justification     |

---

## CATCH PATTERNS — Always Check For These

These are dangerous patterns that cut across dimensions. Flag them explicitly whenever detected.

### Confidence Inversion
A feature where the model's confidence increases as the feature moves in the WRONG direction.
Example: Model becomes more confident in "buy" signal as a bearish indicator increases.
- **Detection:** Check feature-prediction correlation direction vs domain-expected direction
- **Action:** Flag for manual review. May indicate feature sign error, inverted encoding, or
  the model learning a spurious relationship.

### Temporal Degradation
Older data in the training set that is no longer representative of current conditions.
- **Detection:** Compare feature distributions and feature-target correlations across time
  windows (recent vs historical). Check for concept drift via PSI or KS test across time.
- **Action:** If drift detected, flag for recency analysis. Consider time-weighted training
  or truncating old data.

### Bimodal Errors
Features with two distinct peaks that may indicate mixed populations, data source changes,
or pipeline errors.
- **Detection:** Distribution analysis (kernel density estimation, histogram inspection).
  Check if bimodality aligns with a known segment or is unexplained.
- **Action:** If unexplained, flag as potential data quality issue. If explained, document
  the rationale and consider separate treatment of populations.

### Silent Feature Failure
A feature that appears normal (no nulls, correct dtype) but has collapsed to near-constant
values due to an upstream pipeline failure.
- **Detection:** Check variance, unique value count, and % dominant value for every feature.
  Flag any feature with > 95% single value.
- **Action:** DO NOT TRAIN until investigated. This is a pipeline issue, not a modeling issue.

---

## OVERRIDE RULES (Strict)

### Per-Dimension Minimum: 80% Score Required

**Every dimension must independently score >= 80% of its maximum, regardless of weight.**
This prevents a high score in one area from masking failure in another.

| Dimension                     | Max Score | 80% Minimum | Fail If Below |
|-------------------------------|-----------|-------------|---------------|
| D1: Data Quality & Completeness| 8        | 6.4 (round to 7) | < 7/8   |
| D2: Class Balance & Distribution| 6       | 4.8 (round to 5) | < 5/6   |
| D3: Feature Quality            | 8        | 6.4 (round to 7) | < 7/8   |
| D4: Look-Ahead & Temporal Bias | 10       | 8.0               | < 8/10  |
| D5: Train/Test Split Integrity  | 7       | 5.6 (round to 6) | < 6/7   |
| D6: Parameter & Config Validation| 6      | 4.8 (round to 5) | < 5/6   |

**If ANY dimension falls below its 80% minimum: auto-BLOCK regardless of composite score.**

### Additional Hard Overrides

| Condition                                                     | Action                                                |
|---------------------------------------------------------------|-------------------------------------------------------|
| D4 (Look-Ahead) < 8/10                                        | Auto BLOCK — results will be inflated                |
| D1 (Data Quality) < 7/8                                       | Auto BLOCK — garbage in                              |
| Silent feature failure detected (any feature)                  | Auto BLOCK + MANUAL REVIEW regardless of score       |
| Any parameter outside acceptable range without justification   | Auto BLOCK on D6 until resolved                      |
| Class imbalance worse than 1:3 without documented rationale    | Auto flag MANUAL REVIEW, cap at NEEDS REWORK         |
| Bimodal distribution without documented explanation            | Auto flag MANUAL REVIEW on D3                        |
| Confidence inversion detected (any feature)                    | Auto flag MANUAL REVIEW on D3                        |
| Temporal degradation detected without recency analysis         | Auto flag MANUAL REVIEW on D4                        |
| D4.6 external data: ANY row missing "variable_known_at_date"  | Auto BLOCK — zero exceptions                         |
| D1.4: ANY duplicate found                                      | Auto BLOCK on D1 — zero tolerance                    |
| Any dimension scores 0                                         | Auto BLOCK — catastrophic failure                    |

---

## VERDICT MAPPING

### Composite Score Verdict

| Composite % | Verdict                              |
|-------------|--------------------------------------|
| 90 -- 100%  | VALIDATED — proceed to training      |
| 75 -- 89%   | MOSTLY READY — address flagged items |
| 60 -- 74%   | NEEDS REWORK — significant gaps      |
| < 60%       | DO NOT TRAIN — inputs unreliable     |

### Override: Per-Dimension 80% Rule Supersedes Composite

Even if composite is 95%, if ANY single dimension is below its 80% minimum, the verdict
is automatically downgraded to **DO NOT TRAIN** until that dimension is remediated.

---

## OUTPUT FORMAT

Always produce output in exactly this structure:

### 1. Gate Result

```
===================================================
CODE REVIEW GATE — [status: PASS / CONDITIONAL / FAIL]
===================================================
[Gate table as shown in Step 0]
```

### 2. Per-Dimension Scorecards

For each dimension, output:

```
---------------------------------------------------
D[N]: [Dimension Name] — Score: [X]/[max] ([%]) — [PASS/FAIL]
80% Minimum: [threshold] | Status: [MET/NOT MET]
---------------------------------------------------
| Check   | Description              | Result | Details                    |
|---------|--------------------------|--------|----------------------------|
| D[N].[M]| [check name]            | PASS/FAIL | [specific finding]      |
| ...     |                          |        |                            |
---------------------------------------------------
```

### 3. Catch Pattern Alerts

If any catch patterns detected, output them grouped:

```
===================================================
CATCH PATTERN ALERTS
===================================================
[CONFIDENCE INVERSION] Feature: [name] — [details]
[TEMPORAL DEGRADATION] Window: [date range] — [details]
[BIMODAL ERROR] Feature: [name] — [details]
[SILENT FEATURE FAILURE] Feature: [name] — [details]
```

### 4. Manual Review Items

All items flagged for manual review, consolidated:

```
===================================================
MANUAL REVIEW REQUIRED ([count] items)
===================================================
1. [Dimension] — [Check] — [What needs human judgment]
2. ...
```

### 5. Summary Scorecard

```
===================================================
PRE-RUN VALIDATION SCORECARD — [date]
===================================================
| Dimension                      | Score   | Max | %    | 80% Min | Status   |
|--------------------------------|---------|-----|------|---------|----------|
| D1: Data Quality & Completeness| [X]     | 8   | [%]  | 7       | [status] |
| D2: Class Balance & Distribution| [X]    | 6   | [%]  | 5       | [status] |
| D3: Feature Quality            | [X]     | 8   | [%]  | 7       | [status] |
| D4: Look-Ahead & Temporal Bias | [X]     | 10  | [%]  | 8       | [status] |
| D5: Train/Test Split Integrity | [X]     | 7   | [%]  | 6       | [status] |
| D6: Parameter & Config         | [X]     | 6   | [%]  | 5       | [status] |
|--------------------------------|---------|-----|------|---------|----------|
| COMPOSITE                      |         |     | [%]  |         |          |
===================================================

CATCH PATTERNS: [count] detected
MANUAL REVIEWS: [count] pending
OVERRIDES ACTIVE: [list any active overrides]

VERDICT: [VALIDATED / MOSTLY READY / NEEDS REWORK / DO NOT TRAIN]
[If overridden, explain why]
===================================================
```

---

## REVIEWER BEHAVIOR RULES

1. **Be exhaustive** — check every single item in every dimension. Do not skip checks.
2. **Zero tolerance on hard rules** — duplicates, external data alignment, and look-ahead
   bias have zero-exception policies. No partial credit.
3. **Show evidence** — for every FAIL, show the specific data/finding that caused it.
4. **Flag, don't guess** — when a check requires domain judgment (e.g., is this imbalance
   acceptable?), flag for manual review with full details. Do not decide for the user.
5. **Millisecond precision on timestamps** — D4.2 requires ms-level validation. Do not
   accept date-only or hour-only precision.
6. **Parameter ranges have zero gaps** — every value is either acceptable or flagged.
   There is no "gray zone" between acceptable and flagged.
7. **80% rule is non-negotiable** — even one dimension below 80% = BLOCK, regardless of
   how strong other dimensions are.
8. **Gate before validate** — never skip the code review gate. No report = no validation.

---

## WORKFLOW SUMMARY

```
+---------------------------+
|  User provides code       |
+-------------+-------------+
              |
              v
+---------------------------+
|  ml-code-review skill     |---> Produces report with scorecard + verdict
+-------------+-------------+
              |
              v
+---------------------------+     FAIL -> Fix code, re-run ml-code-review
|  GATE: Parse report,      |------------------------------------------+
|  check thresholds          |     CONDITIONAL -> Elevated scrutiny     |
+-------------+-------------+                                          |
              | PASS                                                    |
              v                                                        |
+---------------------------+                                          |
|  PRE-RUN VALIDATION       |                                          |
|  D1-D6 (45 total checks)  |                                          |
+-------------+-------------+                                          |
              |                                                        |
              v                                                        |
+---------------------------+                                          |
|  Catch Pattern Scan       |                                          |
|  (confidence inversion,   |                                          |
|   temporal degradation,   |                                          |
|   bimodal errors,         |                                          |
|   silent feature failure) |                                          |
+-------------+-------------+                                          |
              |                                                        |
              v                                                        |
+---------------------------+                                          |
|  Override Check            |                                          |
|  (80% per dimension,      |                                          |
|   hard overrides)          |                                          |
+-------------+-------------+                                          |
              |                                                        |
              v                                                        |
+---------------------------+                                          |
|  VERDICT:                  |                                          |
|  VALIDATED / MOSTLY READY /|                                         |
|  NEEDS REWORK / DO NOT TRAIN|                                        |
+-------------+-------------+                                          |
              | VALIDATED                                              |
              v                                                        |
+---------------------------+                                          |
|  ML Training Run           |<----------------------------------------+
+---------------------------+        (only after both gates pass)
```
