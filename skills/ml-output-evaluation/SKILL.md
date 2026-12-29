---
name: ml-output-evaluation-team-guide
description: >
  Universal ML model output evaluation framework for teams. Scores any ML model
  (classification, regression, ranking, time-series, trading) across 4 layers:
  Statistical Performance, Error Analysis & Confusion Intelligence, Robustness &
  Edge Cases, and Business/Domain Alignment. Produces a composite score (0–100),
  hard flags, manual review triggers, and ranked improvement suggestions.
  Trigger on: "evaluate my model", "score ML output", "confusion matrix analysis",
  "should we review this model", "check model blind spots", "RMSE analysis",
  "precision recall tradeoff", "model ready for production", "edge case audit",
  "statistical significance of results", "is this model good enough", "model
  evaluation report", "team review checklist", or any request to assess whether
  an ML model's output is production-worthy.
---

# ML Output Evaluation — Team Guide

A universal, task-agnostic framework for evaluating ML model outputs.
Designed as a **team-shareable decision system** — not just metrics, but a
structured process that answers: _"Should a human review this model before
it ships?"_

---

## Design Philosophy

Most evaluation frameworks stop at "here are your metrics." This one goes further:

1. **Metrics are necessary but not sufficient** — a model with 95% accuracy can still be catastrophically wrong on the cases that matter most.
2. **Every metric needs a significance test** — a 0.02 lift in F1 means nothing if p > 0.05.
3. **Edge cases are where models kill products** — systematic blind spot detection is not optional.
4. **The final question is always business-facing** — does the model serve the user's actual goal?

---

## Scope & Applicability

| Model Type | Supported | Primary Metrics |
|---|---|---|
| Binary Classification | Yes | Precision, Recall, F1, AUC-ROC, AUC-PR, MCC |
| Multi-class Classification | Yes | Macro/Micro/Weighted F1, Per-class P/R, Confusion Matrix |
| Regression | Yes | RMSE, MAE, MAPE, R-squared, Residual analysis |
| Ranking / Recommendation | Yes | NDCG, MAP, MRR, Precision@K, Recall@K |
| Time-series Forecasting | Yes | RMSE, MASE, Directional accuracy, Forecast bias |
| Trading / Alpha Models | Yes | IC, ICIR, Sharpe, Hit rate (defer to algo-trading-model-scorer for full depth) |

---

## Scoring Architecture — 4 Layers

```
ML Model Output
       |
       v
+--------------------------------------------------+
|          ML OUTPUT EVALUATOR                      |
|  +-- Layer 1: Statistical Performance    (30%)    |
|  +-- Layer 2: Confusion Intelligence     (25%)    |
|  +-- Layer 3: Robustness & Edge Cases    (25%)    |
|  +-- Layer 4: Business/Domain Alignment  (20%)    |
+--------------------------------------------------+
       |
       v
  Composite Score (0-100)
       |
       v
  Hard Flag Check (23 flags across all layers)
       |
       v
  Decision Engine --> [SHIP | REVIEW | RETRAIN | REJECT]
       |
       v
  Manual Review Trigger? --> Yes/No + Reason
       |
       v
  Improvement Roadmap --> Ranked experiments
```

---

## Pre-Evaluation: Task Type Detection & User Configuration

Before scoring, determine task type and user priorities.

### Step 0a — Detect or Ask Task Type

```
IF user provides labels AND predictions:
    IF labels are binary (0/1, True/False, pos/neg):
        task_type = "binary_classification"
    ELIF labels are categorical with >2 classes:
        task_type = "multiclass_classification"
    ELIF labels are continuous numeric:
        task_type = "regression"
    ELIF labels are ranked lists or relevance scores:
        task_type = "ranking"
    ELSE:
        ASK user to specify task type
```

### Step 0b — Ask User: Which Confusion Parameter Was Targeted?

This is critical. Different business problems optimize for different things:

```
ASK: "Which metric did you optimize this model for?"

OPTIONS (with business context):
  1. Precision   -- "We can't afford false positives" (spam, fraud flagging, medical diagnosis)
  2. Recall      -- "We can't afford to miss positives" (cancer screening, security threats)
  3. F1          -- "We need balance between precision and recall"
  4. AUC-ROC     -- "We care about ranking quality across all thresholds"
  5. AUC-PR      -- "Imbalanced dataset, we care about positive class performance"
  6. RMSE/MAE    -- "We're minimizing prediction error" (regression)
  7. Custom      -- User specifies their own target metric

STORE as: target_metric
```

### Step 0c — Ask User: Minimum Acceptable Thresholds

```
ASK: "What are your minimum thresholds? (Leave blank for defaults)"

  - Target metric minimum:     [e.g., Precision >= 0.90]
  - Statistical significance:  [default: p < 0.05]
  - Minimum sample size:       [default: 1000 for classification, 200 for regression]
  - Class imbalance tolerance:  [default: warn if minority class < 5%]
  - Maximum acceptable error:   [for regression: e.g., MAPE < 10%]
```

---

## Layer 1 — Statistical Performance (30% weight)

### 1A. Core Metrics by Task Type

#### Classification Metrics (scored 0–10 each)

| Metric | What It Measures | Score = 10 When | Hard Flag |
|---|---|---|---|
| Precision | Correctness of positive predictions | >= user threshold or 0.90 | < 0.50 -> `PRECISION_COLLAPSE` |
| Recall | Coverage of actual positives | >= user threshold or 0.85 | < 0.30 -> `RECALL_FAILURE` |
| F1 Score | Harmonic mean of P and R | >= 0.85 | < 0.40 -> `F1_CRITICAL` |
| AUC-ROC | Ranking quality across thresholds | >= 0.90 | < 0.60 -> `NEAR_RANDOM` |
| AUC-PR | Positive class ranking (imbalanced) | >= 0.80 | < 0.30 -> `PR_COLLAPSE` |
| MCC | Balanced measure even with imbalance | >= 0.70 | < 0.10 -> `MCC_NEAR_ZERO` |

#### Regression Metrics (scored 0–10 each)

| Metric | What It Measures | Score = 10 When | Hard Flag |
|---|---|---|---|
| RMSE | Average magnitude of error | <= user threshold | > 2x baseline -> `RMSE_BLOWUP` |
| MAE | Median-style average error | <= user threshold | > 2x baseline -> `MAE_BLOWUP` |
| MAPE | Percentage error (scale-free) | <= 5% | > 25% -> `MAPE_CRITICAL` |
| R-squared | Variance explained | >= 0.85 | < 0.30 -> `LOW_R2` |
| Residual normality | Shapiro-Wilk on residuals | p > 0.05 | p < 0.001 -> `RESIDUAL_PATTERN` |

#### Ranking Metrics (scored 0–10 each)

| Metric | What It Measures | Score = 10 When | Hard Flag |
|---|---|---|---|
| NDCG@K | Ranking quality at position K | >= 0.85 | < 0.50 -> `RANKING_POOR` |
| MAP | Mean average precision | >= 0.80 | < 0.30 -> `MAP_COLLAPSE` |
| MRR | Mean reciprocal rank | >= 0.70 | < 0.20 -> `MRR_FAILURE` |

### 1B. Statistical Significance Testing

**Every metric must pass a significance gate.** A model that scores 0.92 F1 is meaningless if you can't prove it's better than baseline.

```
FOR each reported metric:
    1. Bootstrap confidence interval (1000 resamples, 95% CI)
    2. IF comparing to baseline model:
         - Paired bootstrap test (or McNemar's test for classification)
         - Report p-value
         - Flag if p > 0.05 --> INSIGNIFICANT_IMPROVEMENT
    3. IF no baseline:
         - Compare against naive baseline (majority class / mean prediction / random)
         - Report lift over naive

HARD FLAG: INSIGNIFICANT_IMPROVEMENT
  Triggered when: target metric improvement over baseline has p > 0.05
  Action: Cannot SHIP -- must REVIEW at minimum
```

### 1C. Sample Size Adequacy

```
Rule of Thumb Minimums:
  - Binary classification:    1000 total, 100+ per class
  - Multi-class (K classes):  200 * K total, 50+ per class
  - Regression:               200 total, 30+ per segment if segmented
  - Ranking:                  500 queries with 10+ items each
  - Rare event detection:     50+ positive cases minimum

HARD FLAG: INSUFFICIENT_SAMPLE
  Triggered when: test set below minimums
  Action: Cannot SHIP -- results are unreliable
```

### Layer 1 Score Calculation

```
layer_1_score = weighted_mean(metric_scores)
  where weight = 2x for target_metric, 1x for all others

IF any hard flag active:
    layer_1_score = min(layer_1_score, 4.0)  # Cap at 40%
```

---

## Layer 2 — Confusion Intelligence (25% weight)

This layer goes beyond a simple confusion matrix to understand _how_ and _why_ the model makes mistakes.

### 2A. Confusion Matrix Deep Dive (Classification Only)

```
GENERATE:
  1. Standard confusion matrix (raw counts)
  2. Normalized confusion matrix (row-normalized = recall per class)
  3. Column-normalized confusion matrix (precision per class)
  4. Error concentration matrix -- which class PAIRS have the most confusion?

IDENTIFY:
  - Top 3 most confused class pairs (by volume)
  - Top 3 most confused class pairs (by rate)
  - Any class with recall < 50% --> BLIND_CLASS flag
  - Any class with precision < 50% --> NOISY_CLASS flag
```

### 2B. Error Taxonomy — Classify Every Mistake

For each misclassification (or large regression error), categorize:

```
ERROR TYPES:
  1. BOUNDARY ERRORS    -- predictions near the decision threshold (within 0.1 of boundary)
                           These are "honest mistakes" -- model is uncertain
  2. CONFIDENT ERRORS   -- model predicted with high confidence (>0.8 prob) but was WRONG
                           These are the DANGEROUS ones -- model is confidently wrong
  3. CLASS CONFUSION    -- systematic misclassification between specific class pairs
                           Indicates feature overlap between classes
  4. OUTLIER ERRORS     -- errors on samples far from training distribution
                           Expected -- but must be monitored
  5. SUBGROUP ERRORS    -- errors concentrated in a demographic or feature subgroup
                           Fairness concern -- requires investigation

SCORING:
  - boundary_error_rate:   scored 0-10 (lower is better, but some is expected)
  - confident_error_rate:  scored 0-10 (even 1% is concerning)
  - class_confusion_rate:  scored 0-10 (systematic patterns score poorly)
  - outlier_error_rate:    scored 0-10 (forgiven if flagged as low-confidence)
  - subgroup_disparity:    scored 0-10 (any group >2x error rate triggers flag)

HARD FLAGS:
  - CONFIDENT_ERRORS_HIGH:  confident error rate > 5% --> force REVIEW
  - SUBGROUP_DISPARITY:     any subgroup error rate > 2x overall --> force REVIEW
  - BLIND_CLASS:            any class recall < 30% --> force RETRAIN
```

### 2C. Confidence Calibration

A model that says "90% confident" should be right 90% of the time.

```
COMPUTE:
  1. Calibration curve (reliability diagram) -- 10 bins
  2. Expected Calibration Error (ECE)
  3. Maximum Calibration Error (MCE) -- worst single bin
  4. Brier Score (for probabilistic evaluation)

SCORING:
  ECE < 0.03  --> score = 10
  ECE < 0.05  --> score = 8
  ECE < 0.10  --> score = 5
  ECE > 0.15  --> score = 2

HARD FLAG: MISCALIBRATED
  Triggered when: ECE > 0.15 OR MCE > 0.30
  Action: Model probabilities are unreliable -- do not use for risk-sensitive decisions
```

### 2D. Regression Error Analysis

For regression models, replace confusion matrix with:

```
COMPUTE:
  1. Residual distribution (histogram + QQ plot)
  2. Residuals vs predicted (heteroscedasticity check)
  3. Residuals vs each feature (systematic bias check)
  4. Error by quantile (does model fail more on extreme values?)
  5. Directional accuracy (% of times model gets the direction right)

IDENTIFY:
  - Systematic over/under-prediction in any region
  - Heteroscedastic patterns (error grows with prediction magnitude)
  - Feature-correlated residuals (missed nonlinear relationship)

HARD FLAGS:
  - HETEROSCEDASTIC:     Breusch-Pagan p < 0.01 --> error is not random
  - SYSTEMATIC_BIAS:     mean residual > 0.5 * MAE in any decile --> model has blind spot
  - EXTREME_VALUE_FAIL:  error on top/bottom 5% is > 3x overall MAE --> fails on extremes
```

### Layer 2 Score Calculation

```
FOR classification:
  layer_2_score = mean(
    error_taxonomy_score,        # 2B
    calibration_score,           # 2C
    confusion_concentration      # 2A: inverse of how concentrated errors are
  )

FOR regression:
  layer_2_score = mean(
    residual_normality_score,
    heteroscedasticity_score,
    extreme_value_score,
    directional_accuracy_score
  )
```

---

## Layer 3 — Robustness & Edge Cases (25% weight)

This layer answers: _"Will this model fail silently in production?"_

### 3A. Distribution Shift Detection

```
FOR each feature in test set vs training set:
  1. KS test (continuous) or Chi-squared test (categorical)
  2. Population Stability Index (PSI)
  3. Wasserstein distance

FLAG THRESHOLDS:
  - KS stat > 0.10       --> feature drifted
  - PSI > 0.20           --> significant shift
  - >30% features drifted --> MASS_DRIFT (likely data pipeline issue)

SCORE: percentage of features that are stable
  100% stable --> 10
  90% stable  --> 8
  70% stable  --> 5
  <50% stable --> 2
```

### 3B. Edge Case Audit — 8 Anomaly Detectors

Systematically probe for failure modes:

```
DETECTOR 1: MISSING VALUE SENSITIVITY
  - Score model on test set with 10% values randomly set to NaN
  - Measure performance degradation
  - Flag if degradation > 15% --> MISSING_VALUE_FRAGILE

DETECTOR 2: FEATURE PERTURBATION
  - Add Gaussian noise (sigma = 0.1 * feature_std) to each feature independently
  - Measure performance degradation per feature
  - Identify features where small noise causes large output changes
  - Flag if any single feature perturbation drops performance > 10% --> BRITTLE_FEATURE

DETECTOR 3: LABEL NOISE TOLERANCE
  - Flip 5% of training labels randomly, retrain, re-evaluate
  - Measure performance change
  - Flag if degradation > 20% --> LABEL_NOISE_SENSITIVE
  - (Skip if retraining not feasible -- note as untested)

DETECTOR 4: CLASS BOUNDARY STRESS TEST (classification)
  - Identify samples within 0.05 of decision boundary
  - Report % of test set in this "uncertain zone"
  - Flag if > 25% of predictions are in uncertain zone --> HIGH_UNCERTAINTY_ZONE

DETECTOR 5: EXTREME VALUE BEHAVIOR
  - Score model on feature values at 1st/99th percentile
  - Compare error rate to overall
  - Flag if extreme-value error > 2x overall --> EXTREME_VALUE_BLIND

DETECTOR 6: TEMPORAL STABILITY (if time-series or temporal data)
  - Score model on first half vs second half of test window
  - Flag if performance delta > 15% --> TEMPORAL_DECAY

DETECTOR 7: SEGMENT CONSISTENCY
  - Break test set by natural segments (geography, user type, product category)
  - Score model on each segment
  - Flag if any segment's performance < 70% of overall --> SEGMENT_BLIND_SPOT

DETECTOR 8: ADVERSARIAL SENSITIVITY
  - Apply minimal adversarial perturbation (FGSM or simple input tweaks)
  - Measure how easily predictions flip
  - Flag if > 20% of predictions flip with epsilon < 0.01 --> ADVERSARIALLY_FRAGILE
```

### 3C. Overfitting Detection

```
COMPUTE:
  1. Train performance vs test performance gap
  2. Learning curve analysis (if training logs available)
  3. Cross-validation variance

FLAG THRESHOLDS:
  - Train-test gap > 10% on target metric --> OVERFITTING_LIKELY
  - CV fold variance > 0.05 --> UNSTABLE_ACROSS_FOLDS
  - Train performance improving but validation plateaued --> OVERFITTING_TREND
```

### Layer 3 Score Calculation

```
layer_3_score = mean(
  distribution_shift_score,           # 3A
  edge_case_audit_score,              # 3B: average of 8 detector scores (0-10 each)
  overfitting_score                   # 3C
)

# Weight edge case audit at 2x since it reveals production risks
layer_3_score = (shift_score + 2 * audit_score + overfit_score) / 4
```

---

## Layer 4 — Business/Domain Alignment (20% weight)

Metrics don't matter if the model doesn't serve the business goal.

### 4A. Cost-Sensitive Evaluation

```
ASK user or infer from context:
  - Cost of false positive (FP_cost):  e.g., $50 per unnecessary investigation
  - Cost of false negative (FN_cost):  e.g., $10,000 per missed fraud case
  - Cost of true positive (TP_benefit): e.g., $10,000 saved per caught fraud
  - Cost of true negative (TN_benefit): e.g., $0 (normal operation)

COMPUTE:
  total_value = (TP * TP_benefit) - (FP * FP_cost) - (FN * FN_cost) + (TN * TN_benefit)
  value_per_prediction = total_value / n_predictions
  value_vs_baseline = total_value - baseline_total_value

SCORE:
  value_vs_baseline > 0 and significant --> score based on magnitude
  value_vs_baseline <= 0 --> score = 0, HARD FLAG: NEGATIVE_BUSINESS_VALUE
```

### 4B. Threshold Optimization

```
IF classification:
  1. Plot precision, recall, F1 as function of threshold (0.0 to 1.0)
  2. Find optimal threshold for:
     a. Maximum F1
     b. User's target metric
     c. Cost-minimizing threshold (using 4A costs)
  3. Report all three and their metric values
  4. Flag if optimal thresholds diverge significantly --> THRESHOLD_CONFLICT

  IMPORTANT: Default threshold (0.5) is almost never optimal.
  Always report optimal threshold alongside metrics.
```

### 4C. Operational Feasibility

```
CHECK:
  1. Inference latency -- does model meet production SLA?
  2. Prediction volume -- can model handle expected throughput?
  3. Feature availability -- are all features available at inference time?
  4. Feature freshness -- do features have acceptable staleness?
  5. Model size -- does it fit deployment constraints?

FLAG: OPERATIONALLY_INFEASIBLE
  Triggered when: any operational constraint is violated
  Action: Cannot SHIP regardless of model quality
```

### 4D. Fairness & Bias Audit

```
IF protected attributes available (or inferable):
  1. Equalized odds -- FPR and FNR across groups
  2. Demographic parity -- positive prediction rate across groups
  3. Predictive parity -- precision across groups
  4. Disparate impact ratio -- selection rate minority / selection rate majority

FLAG: FAIRNESS_VIOLATION
  Triggered when: disparate impact ratio < 0.8 (80% rule)
  Action: force REVIEW -- legal and ethical implications
```

### Layer 4 Score Calculation

```
layer_4_score = mean(
  cost_value_score,        # 4A
  threshold_score,         # 4B: is the model using optimal threshold?
  operational_score,       # 4C: binary -- feasible or not
  fairness_score           # 4D: only if protected attributes available
)
```

---

## Composite Score & Decision Engine

### Composite Score Formula

```
raw_composite = (
    layer_1_score * 0.30 +    # Statistical Performance
    layer_2_score * 0.25 +    # Confusion Intelligence
    layer_3_score * 0.25 +    # Robustness & Edge Cases
    layer_4_score * 0.20      # Business/Domain Alignment
) * 10                         # Scale to 0-100

# Apply target metric multiplier
IF target_metric_score < 5:
    composite = raw_composite * 0.7   # 30% penalty if the ONE thing they care about is bad

composite = min(100, max(0, composite))
```

### All 23 Hard Flags — Master Reference

| # | Flag | Layer | Trigger | Override Action |
|---|---|---|---|---|
| 1 | `PRECISION_COLLAPSE` | L1 | Precision < 0.50 | RETRAIN |
| 2 | `RECALL_FAILURE` | L1 | Recall < 0.30 | RETRAIN |
| 3 | `F1_CRITICAL` | L1 | F1 < 0.40 | RETRAIN |
| 4 | `NEAR_RANDOM` | L1 | AUC-ROC < 0.60 | REJECT |
| 5 | `PR_COLLAPSE` | L1 | AUC-PR < 0.30 | REJECT |
| 6 | `MCC_NEAR_ZERO` | L1 | MCC < 0.10 | REJECT |
| 7 | `RMSE_BLOWUP` | L1 | RMSE > 2x baseline | RETRAIN |
| 8 | `MAPE_CRITICAL` | L1 | MAPE > 25% | RETRAIN |
| 9 | `LOW_R2` | L1 | R-squared < 0.30 | REJECT |
| 10 | `INSIGNIFICANT_IMPROVEMENT` | L1 | p > 0.05 vs baseline | REVIEW |
| 11 | `INSUFFICIENT_SAMPLE` | L1 | Below minimum sample sizes | REVIEW |
| 12 | `CONFIDENT_ERRORS_HIGH` | L2 | Confident error rate > 5% | REVIEW |
| 13 | `SUBGROUP_DISPARITY` | L2 | Any group > 2x error rate | REVIEW |
| 14 | `BLIND_CLASS` | L2 | Any class recall < 30% | RETRAIN |
| 15 | `MISCALIBRATED` | L2 | ECE > 0.15 or MCE > 0.30 | REVIEW |
| 16 | `HETEROSCEDASTIC` | L2 | Breusch-Pagan p < 0.01 | REVIEW |
| 17 | `SYSTEMATIC_BIAS` | L2 | Mean residual > 0.5*MAE in any decile | REVIEW |
| 18 | `MASS_DRIFT` | L3 | >30% features drifted | REVIEW (investigate pipeline) |
| 19 | `OVERFITTING_LIKELY` | L3 | Train-test gap > 10% | RETRAIN |
| 20 | `EXTREME_VALUE_BLIND` | L3 | Extreme error > 2x overall | REVIEW |
| 21 | `NEGATIVE_BUSINESS_VALUE` | L4 | Cost-adjusted value <= 0 | REJECT |
| 22 | `OPERATIONALLY_INFEASIBLE` | L4 | Any SLA/infra constraint violated | REJECT |
| 23 | `FAIRNESS_VIOLATION` | L4 | Disparate impact < 0.8 | REVIEW |

### Decision Thresholds

| Score Range | Decision | Meaning |
|---|---|---|
| 80–100 | **SHIP** | Deploy to production with standard monitoring |
| 60–80 | **REVIEW** | Requires manual team review before deployment |
| 40–60 | **RETRAIN** | Do not deploy; iterate on model with suggested improvements |
| 0–40 | **REJECT** | Fundamental issues; likely needs re-architecture, not just retraining |

### Hard Flag Override Priority (applied before score thresholds)

```
PRIORITY 1 -- REJECT overrides (model is fundamentally broken):
  NEAR_RANDOM, PR_COLLAPSE, MCC_NEAR_ZERO, LOW_R2,
  NEGATIVE_BUSINESS_VALUE, OPERATIONALLY_INFEASIBLE

PRIORITY 2 -- RETRAIN overrides (model needs significant work):
  PRECISION_COLLAPSE, RECALL_FAILURE, F1_CRITICAL,
  RMSE_BLOWUP, MAPE_CRITICAL, BLIND_CLASS, OVERFITTING_LIKELY

PRIORITY 3 -- REVIEW overrides (model needs human judgment):
  INSIGNIFICANT_IMPROVEMENT, INSUFFICIENT_SAMPLE,
  CONFIDENT_ERRORS_HIGH, SUBGROUP_DISPARITY, MISCALIBRATED,
  HETEROSCEDASTIC, SYSTEMATIC_BIAS, MASS_DRIFT,
  EXTREME_VALUE_BLIND, FAIRNESS_VIOLATION

RULE: Highest-priority active flag determines the floor.
      Score can only push decision DOWN (worse), never override UP past a hard flag.
```

---

## Manual Review Trigger — The Key Question

Beyond the hard flags, the system explicitly answers: **"Does a human need to look at this?"**

```
MANUAL_REVIEW_REQUIRED = TRUE if ANY of:
  1. Decision is REVIEW, RETRAIN, or REJECT
  2. Any hard flag is active
  3. Composite score dropped > 10 points from last evaluation
  4. Model is being deployed to a new domain/segment for the first time
  5. Confident error rate > 2% (model is wrong AND sure about it)
  6. Target metric improved but non-target metrics degraded (tradeoff detected)
  7. No baseline comparison available (first model -- always review)
  8. Statistical significance test could not be run (insufficient data)
  9. Any Layer 3 detector flagged (edge case / robustness concern)
  10. Fairness violation detected

MANUAL_REVIEW_REQUIRED = FALSE only when:
  - Decision is SHIP
  - Zero hard flags
  - All significance tests pass
  - No regression on any metric vs baseline
  - Model has been previously reviewed and approved for this domain
```

---

## Improvement Roadmap — Ranked Experiments

### Trigger-to-Experiment Mapping

| Trigger Condition | Suggested Experiment | Priority |
|---|---|---|
| Low precision | Raise decision threshold; add precision-focused features | HIGH |
| Low recall | Lower threshold; oversample minority class; SMOTE | HIGH |
| Confident errors > 5% | Add MC Dropout / ensemble for uncertainty; calibrate | HIGH |
| RMSE blowup on extremes | Add quantile regression; log-transform target; clip outliers | HIGH |
| Heteroscedastic residuals | Use weighted regression; transform target; heteroscedastic model | MEDIUM |
| Subgroup disparity | Stratified training; fairness constraints; re-weigh samples | HIGH |
| Overfitting | Increase regularization; reduce features; add dropout; more data | MEDIUM |
| Mass feature drift | Audit data pipeline; rebuild feature store snapshots | HIGH (upstream) |
| Miscalibrated | Platt scaling; isotonic regression post-hoc; temperature scaling | MEDIUM |
| Temporal decay | Rolling retrain window; add recency-weighted features | MEDIUM |
| Low AUC-PR (imbalanced) | Focal loss; class weights; undersample majority | HIGH |
| Blind class | Collect more examples; synthesize via augmentation; hierarchical model | HIGH |
| Threshold conflict | Multi-objective optimization; deploy with business-optimal threshold | MEDIUM |
| Adversarially fragile | Adversarial training; input validation layer; ensemble smoothing | LOW |
| Insignificant improvement | Collect more test data; increase effect size; try different architecture | MEDIUM |
| Missing value fragile | Imputation strategy; train with synthetic missingness; use tree models | MEDIUM |

### Improvement Output Format

```
IMPROVEMENT ROADMAP (ranked by expected impact):
  1. [CRITICAL] Calibrate model -- confident error rate at 7.2%
     Action: Apply temperature scaling on logits
     Expected impact: Reduce confident errors to <2%, improve trust

  2. [HIGH] Raise threshold from 0.50 to 0.72 -- precision jumps 0.81 -> 0.93
     Action: Update inference config, re-evaluate recall tradeoff
     Expected impact: FP reduction of ~40%, minor recall drop

  3. [MEDIUM] Address Class 3 blindness -- recall at 22%
     Action: Collect 500+ additional Class 3 examples, apply SMOTE
     Expected impact: Class 3 recall from 22% to estimated 55-65%

  4. [LOW] Investigate feature_7 perturbation sensitivity
     Action: Feature engineering -- replace raw value with rolling average
     Expected impact: Improved robustness, marginal accuracy change
```

---

## Evaluation Workflow — Step by Step

When asked to evaluate an ML model, execute this sequence:

```
STEP 1: DETECT & CONFIGURE
  - Determine task type (classification / regression / ranking)
  - Ask user: target metric, minimum thresholds, cost structure
  - Check: do we have a baseline model to compare against?
  - Check: sample size adequacy

STEP 2: LAYER 1 — STATISTICAL PERFORMANCE
  - Compute all task-appropriate metrics
  - Score each 0-10
  - Run bootstrap CI on each metric
  - Run significance test vs baseline (if available)
  - Check hard flags (6 for classification, 5 for regression)

STEP 3: LAYER 2 — CONFUSION INTELLIGENCE
  - Classification: build confusion matrix (all 4 normalizations), error taxonomy
  - Regression: residual analysis, heteroscedasticity, directional accuracy
  - Both: calibration analysis (if probabilistic), subgroup error analysis

STEP 4: LAYER 3 — ROBUSTNESS & EDGE CASES
  - Distribution shift detection per feature (KS / PSI)
  - Run all 8 anomaly detectors (skip where infeasible, note as untested)
  - Overfitting check (train-test gap, CV variance)

STEP 5: LAYER 4 — BUSINESS ALIGNMENT
  - Cost-sensitive evaluation (if costs provided)
  - Threshold optimization (report optimal vs default)
  - Operational feasibility check
  - Fairness audit (if protected attributes available)

STEP 6: COMPOSITE & DECISION
  - Compute 4-layer weighted composite (0-100)
  - Check all 23 hard flags, apply overrides
  - Map to decision: SHIP / REVIEW / RETRAIN / REJECT
  - Determine: MANUAL_REVIEW_REQUIRED? Yes/No + reasons

STEP 7: IMPROVEMENT ROADMAP
  - Map active flags + low scores to ranked experiments
  - Prioritize by expected impact and feasibility

STEP 8: OUTPUT SCORE CARD
  - Generate structured report (see output format below)
```

---

## Output Format

Always produce this structured score card:

```
================================================================================
ML MODEL EVALUATION — [model_name] — [date]
Task: [classification / regression / ranking]
Target Metric: [user's chosen metric]
================================================================================

COMPOSITE SCORE:          72.4 / 100
DECISION:                 REVIEW
MANUAL REVIEW REQUIRED:   YES

REASON(S) FOR REVIEW:
  - Confident error rate at 6.1% (threshold: 5%)
  - Subgroup disparity detected in segment "mobile_users" (2.3x error rate)

--------------------------------------------------------------------------------
LAYER BREAKDOWN:                    Score    Weight    Contribution
  L1  Statistical Performance:      7.8/10    30%       23.4
  L2  Confusion Intelligence:       6.2/10    25%       15.5
  L3  Robustness & Edge Cases:      7.5/10    25%       18.8
  L4  Business/Domain Alignment:    7.3/10    20%       14.6
                                                        ------
                                              Raw:      72.4

--------------------------------------------------------------------------------
ACTIVE HARD FLAGS (2):
  [L2] CONFIDENT_ERRORS_HIGH   -- 6.1% of predictions are wrong with >80% confidence
  [L2] SUBGROUP_DISPARITY      -- "mobile_users" segment: 14.2% error vs 6.1% overall

--------------------------------------------------------------------------------
L1 — STATISTICAL PERFORMANCE (7.8/10):
  Precision:     0.91  (score: 9.1)   95% CI: [0.89, 0.93]
  Recall:        0.84  (score: 8.0)   95% CI: [0.81, 0.87]
  F1:            0.87  (score: 8.7)   95% CI: [0.85, 0.90]
  AUC-ROC:       0.93  (score: 9.3)
  AUC-PR:        0.78  (score: 7.1)
  MCC:           0.69  (score: 6.9)
  vs baseline:   F1 +0.04 (p=0.012) -- SIGNIFICANT

--------------------------------------------------------------------------------
L2 — CONFUSION INTELLIGENCE (6.2/10):
  Error Taxonomy:
    Boundary errors:    42%   (expected -- near threshold)
    Confident errors:   6.1%  !! FLAGGED -- model is dangerously sure when wrong
    Class confusion:    31%   (Class 2 <-> Class 4 most confused pair)
    Outlier errors:     12%
    Subgroup errors:    9%    !! FLAGGED -- mobile_users segment

  Calibration:
    ECE: 0.08  (score: 6.0)
    MCE: 0.21  (score: 5.0)
    Brier: 0.14

  Top Confused Pairs:
    Class 2 <-> Class 4:  23% of all errors (feature overlap in price range)
    Class 1 <-> Class 3:  11% of all errors

--------------------------------------------------------------------------------
L3 — ROBUSTNESS & EDGE CASES (7.5/10):
  Distribution shift:      92% features stable (score: 8.5)
  Missing value test:      -8% degradation (score: 7.0)   PASS
  Feature perturbation:    feature_7 sensitive (score: 6.0) -- see roadmap
  Label noise tolerance:   -12% degradation (score: 7.5)  PASS
  Boundary stress:         18% in uncertain zone (score: 7.5) PASS
  Extreme values:          1.4x error on extremes (score: 8.0) PASS
  Temporal stability:      -4% first vs second half (score: 8.5) PASS
  Segment consistency:     mobile_users flagged (score: 5.0) -- see flags
  Adversarial:             Not tested (noted)
  Overfitting:             Train-test gap 3.2% (score: 8.5) PASS

--------------------------------------------------------------------------------
L4 — BUSINESS/DOMAIN ALIGNMENT (7.3/10):
  Cost-adjusted value:     +$142K/month vs baseline (score: 8.0)
  Optimal threshold:       0.62 (vs default 0.50) -- would improve precision to 0.94
  Operational:             All SLAs met (score: 10)
  Fairness:                Disparate impact = 0.84 (score: 5.0) -- borderline

--------------------------------------------------------------------------------
IMPROVEMENT ROADMAP (ranked):
  1. [CRITICAL]  Address confident errors -- apply temperature scaling
  2. [HIGH]      Investigate mobile_users segment -- collect targeted data
  3. [HIGH]      Shift threshold to 0.62 for precision gain
  4. [MEDIUM]    Improve Class 2/4 separation -- add differentiating features
  5. [LOW]       Stabilize feature_7 -- replace with rolling average
================================================================================
```

---

## Comparison: When to Use This Skill vs Algo-Trading-Model-Scorer

| Criterion | This Skill (General ML Eval) | Algo-Trading-Model-Scorer |
|---|---|---|
| Model type | Any ML model | Trading models only |
| Key metrics | Task-dependent (P/R/F1/RMSE/NDCG) | IC, ICIR, Sharpe, Hit Rate |
| Feature health | Distribution drift (KS/PSI) | Drift + Importance decay + Regime fit |
| Edge case coverage | 8 anomaly detectors | Regime mismatch + feature decay focus |
| Business layer | Cost-sensitive eval + fairness | Turnover-adjusted return |
| Iteration suggestions | General ML improvement roadmap | Trading-specific experiments |
| Use when | Evaluating any ML model output | Specifically evaluating trading alphas |

**Rule:** If the model is a trading alpha/signal or execution model, use `algo-trading-model-scorer`.
For everything else, use this skill.

---

## Clarifying Questions to Ask Before Evaluating

If inputs are underspecified, ask these before proceeding:

1. **What type of model is this?** (classification / regression / ranking / time-series)
2. **What metric did you optimize for?** (precision / recall / F1 / RMSE / custom)
3. **What are your minimum acceptable thresholds?**
4. **Do you have a baseline model to compare against?**
5. **What are the costs of false positives vs false negatives?** (if applicable)
6. **Are there protected attributes for fairness analysis?**
7. **What are the production SLAs?** (latency, throughput)
8. **Is this a first deployment or an update to an existing model?**
9. **What is the test set size and class distribution?**
10. **Were hyperparameters tuned on a separate validation set?** (to assess overfitting risk)

Do not proceed if test set size is below minimum thresholds — results are unreliable.

---

## Risks & Failure Modes — Always Check

| Risk | Mitigation |
|---|---|
| Evaluating on training data | Assert test set is strictly held-out; check for data leakage |
| Ignoring class imbalance | Always report AUC-PR and per-class metrics, not just accuracy |
| Default threshold (0.5) masking real performance | Always compute and report optimal threshold |
| Overfitting to test set via repeated evaluation | Track number of evaluations; warn after 5+ on same test set |
| Metric gaming (optimizing one metric at expense of others) | Report ALL metrics; flag if non-target metrics degrade |
| Sample size too small for significance | Enforce minimum sample sizes; report CIs on all metrics |
| Feature drift detected but blamed on model | If >30% features drift, investigate pipeline first |
| Fairness issues ignored | Always ask about protected attributes; run audit if available |
| Calibration ignored for risk-sensitive applications | Always include calibration in Layer 2 for classification |
| Edge cases untested | Run all 8 detectors; note any skipped as "untested" |

---

## Integration Notes

- **MLflow / W&B / Neptune:** Log composite score, all layer scores, active flags, and decision as run metrics
- **CI/CD Gate:** Use composite score + hard flags as automated quality gate:
  `IF decision in (RETRAIN, REJECT) OR MANUAL_REVIEW_REQUIRED: block deployment pipeline`
- **Alerting:** Emit alerts on any hard flag activation or score drop > 10 points
- **Versioning:** Tag each evaluation with model version + test set hash + evaluation date
- **Audit Trail:** Persist full score card JSON for reproducibility and compliance
- **Team Workflow:** Score card should be attached to model PR / review request for team sign-off
