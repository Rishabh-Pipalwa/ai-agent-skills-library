---
name: algo-trading-model-scorer
description: >
  End-to-end ML model scoring, health monitoring, and iteration suggestion system
  for algorithmic trading (alpha/signal + execution models). Use this skill whenever
  the user wants to evaluate a trading model, assess feature decay, detect regime
  mismatch, generate a composite model health score, recommend next experiments,
  or decide whether a model should be deployed, flagged, retrained, or retired.
  Trigger on phrases like: "score my model", "evaluate signal quality", "check feature
  drift", "should I retrain", "model degradation", "what features are decaying",
  "suggest next iteration", "model health check", or any request to assess live vs
  backtest performance gap. Also trigger when user mentions IC, ICIR, regime mismatch,
  feature importance, or permutation importance in a trading context.
---

# Algo Trading Model Scorer

A structured skill for scoring ML trading models (alpha/signal + execution),
detecting degradation, and generating data-driven iteration suggestions.

---

## Scope & Assumptions

- **Model types covered:** Alpha/signal models, execution/order routing models
- **Model frameworks:** Tree-based (XGBoost, LightGBM) — primary; extendable to others
- **Stack:** Python (pandas, numpy, scipy, sklearn, shap)
- **Feature store:** Assumed present with snapshot retrieval capability
- **Retraining cadence:** Designed for daily retrain pipelines
- **Primary concern:** Feature importance decay + regime generalization

---

## Scoring Architecture

Three layers compose the final composite score (0–100):

```
Daily Retrain Output
        │
        ▼
┌─────────────────────────────────────────┐
│           MODEL SCORER                  │
│  ├── Layer 1: Performance Scores  (40%) │
│  ├── Layer 2: Feature Health      (40%) │
│  └── Layer 3: Regime Fit          (20%) │
└─────────────────────────────────────────┘
        │
        ▼
  Composite Score (0–100)
        │
        ▼
  Decision Engine → [DEPLOY | FLAG | RETRAIN | RETIRE]
        │
        ▼
  Iteration Suggester → Ranked experiment candidates
```

**Weight rationale:** Feature health weighted equally with performance because
feature decay is the leading indicator — performance degrades after features decay.

---

## Layer 1 — Performance Scoring

### Metrics (each scored 0–10, then averaged)

| Metric | Formula | Threshold (score=10) |
|---|---|---|
| IC (Information Coefficient) | Rolling 20d Spearman(pred, returns) | IC ≥ 0.03 |
| ICIR | mean(IC) / std(IC) | ICIR ≥ 0.5 |
| Hit Rate | % correct directional calls | ≥ 60% |
| Sharpe (OOS) | Annualized on live predictions | ≥ 2.0 |
| Turnover-adjusted return | Net of estimated transaction cost | Positive |

### Hard Flags (bypass composite score)
- `IC_CRITICAL` — IC < 0.015 (50% of threshold) → force RETRAIN
- `UNSTABLE_SIGNAL` — ICIR < 0 → flag for review
- `NEGATIVE_OOS_SHARPE` → force FLAG_MONITOR

### Implementation Reference
```python
class AlphaPerformanceScorer:
    def score(self, predictions, returns, window=20) -> PerformanceScore:
        ic_series = predictions.rolling(window).corr(returns)
        ic_mean   = ic_series.mean()
        icir      = ic_mean / (ic_series.std() + 1e-9)
        hit_rate  = (np.sign(predictions) == np.sign(returns)).mean()
        sharpe    = (returns.mean() / (returns.std() + 1e-9)) * np.sqrt(252)
        # Score each 0–10, flag hard failures, return PerformanceScore dataclass
```

---

## Layer 2 — Feature Health Scoring (Primary)

Three decay signals per feature, each scored 0–10:

### 2a. Distribution Drift — KS Test
- Compare live feature distribution vs training snapshot
- `ks_stat > 0.10` → feature flagged as drifted
- Score: `max(0, 10 - (ks_stat / 0.10) * 10)`

### 2b. Importance Decay — Permutation Importance
- Compute permutation importance on live OOS window
- Compare vs training-time LightGBM/XGBoost native importance
- `decay_ratio = (train_imp - live_imp) / (train_imp + 1e-9)`
- Flag if `decay_ratio > 0.5` (feature lost >50% of its predictive power)

### 2c. Feature-Target Rank Correlation Stability
- Rolling Spearman correlation between feature and forward return
- Alert if rolling corr crosses zero or reverses sign

### Feature Health Aggregate Score
```
feature_health_score = mean(drift_score, importance_score, corr_stability_score)
                       weighted by feature's training importance rank
```

### Output: Feature Decay Report
Sorted DataFrame with columns:
`feature | train_importance | live_importance | decay_ratio | ks_stat | drifted | decay_flag`

### Hard Flags
- `TOP_FEATURE_DECAY` — top-3 importance features all show decay_ratio > 0.4
- `MASS_DRIFT` — >40% of features flagged as drifted → likely data pipeline issue

---

## Layer 3 — Regime Fit Scoring

### Regime Detection (4 regimes)
```python
def detect_regime(market_returns, vol_window=20):
    vol       = rolling_std(window=20)
    vol_long  = rolling_std(window=60)
    autocorr  = returns.autocorr(lag=1)

    if   vol > vol_long * 1.3:   return "HIGH_VOL"
    elif autocorr > 0.10:        return "TRENDING"
    elif autocorr < -0.10:       return "MEAN_REVERTING"
    else:                        return "NEUTRAL"
```
**Important:** Use 5-day smoothed regime label to avoid daily whipsawing.

### Regime Fit Score
- Maintain a `regime_ic_map` — model's historical IC per regime
- Score = `min(10, (current_regime_ic / 0.05) * 10)`
- Flag `REGIME_MISMATCH` if current regime ≠ regime model was primarily trained on

### Hard Flag
- `REGIME_MISMATCH` + composite < 60 → force FLAG_MONITOR, do not deploy

---

## Decision Engine

### Composite Score
```
composite = (perf_score * 0.40 + feature_health * 0.40 + regime_fit * 0.20) * 10
```

### Decision Thresholds

| Score Range | Decision | Action |
|---|---|---|
| 75–100 | DEPLOY | Promote model to production |
| 55–75 | FLAG_MONITOR | Deploy with enhanced monitoring, daily review |
| 35–55 | TRIGGER_RETRAIN | Do not deploy; queue retrain with expanded data |
| 0–35 | RETIRE | Remove from rotation; archive |

### Hard Override Priority (checked before score thresholds)
1. `IC_CRITICAL` → TRIGGER_RETRAIN (always)
2. `TOP_FEATURE_DECAY` → TRIGGER_RETRAIN
3. `MASS_DRIFT` → investigate data pipeline before any action
4. `REGIME_MISMATCH` + score < 60 → FLAG_MONITOR

---

## Iteration Suggester

Given score breakdown + decay report → generate ranked experiment candidates.

### Decision → Experiment Mapping

| Trigger Condition | Suggested Experiment |
|---|---|
| Momentum/return features decaying | Extend lookback windows (e.g. 21d → 63d); test multi-horizon features |
| Volume features drifting | Re-engineer with VWAP normalization; add relative volume vs 30d avg |
| Order book / spread features decaying | Increase snapshot frequency; add bid-ask imbalance features |
| Low ICIR (unstable signal) | Feature selection — drop bottom 20% importance features |
| Regime mismatch repeating | Train separate regime-conditional models; add regime as conditioning feature |
| IC drops in HIGH_VOL regime | Add realized vol, VIX term structure as explicit features |
| Hit rate degrading | Re-examine label: test horizon shift (1d → 3d), or use risk-adjusted returns as target |
| Execution model decaying | Re-engineer order flow features with fresher snapshots; add time-of-day encoding |
| TRIGGER_RETRAIN decision | Expand training window to include last 2 full regime cycles |
| Any retrain | Run Walk-Forward validation before promoting; do not use simple train/test split |

### Iteration Output Format
Return ranked list:
```
1. [HIGH IMPACT] Extend momentum lookback — `return_5d` decay_ratio=0.71
2. [MEDIUM] Add VWAP normalization to `volume_rel` — ks_stat=0.18
3. [MEDIUM] Drop bottom 5 features by live importance — stabilize ICIR
4. [LOW] Test regime-conditional model for HIGH_VOL — current mismatch flag
```

---

## Execution / Order Routing Model — Specific Notes

Score separately from alpha model. Key differences:

| Dimension | Alpha Model | Execution Model |
|---|---|---|
| Primary metric | IC / ICIR | Fill rate, slippage vs benchmark |
| Feature concern | Return predictors | Order book depth, time-of-day, venue state |
| Retraining trigger | IC decay | Latency distribution shift |
| Regime concern | Market direction | Liquidity regime (thin vs deep book) |

Run dedicated scorer instance per model class — do not mix composite scores.

---

## Scoring Workflow (Step-by-Step)

When asked to score a model, follow this sequence:

1. **Collect inputs** — model object, predictions, realized returns, feature snapshots
   (training date + evaluation date), market returns series
2. **Run Layer 1** — compute performance metrics, assign scores, check hard flags
3. **Run Layer 2** — compute KS drift per feature, permutation importance,
   build decay report DataFrame
4. **Run Layer 3** — detect current regime, look up regime_ic_map, score fit
5. **Check hard flags** — if any present, apply overrides before computing composite
6. **Compute composite** — weighted average → 0–100 score
7. **Run decision engine** — map score + flags → DEPLOY/FLAG/RETRAIN/RETIRE
8. **Run iteration suggester** — map decay patterns + decision → ranked experiments
9. **Output** — score card + decay report + decision + ranked experiment list

---

## Output Format

Always return a structured score card:

```
═══════════════════════════════════════
MODEL SCORE CARD — [model_name] — [date]
═══════════════════════════════════════
COMPOSITE SCORE:      74.3 / 100
DECISION:             FLAG_MONITOR

LAYER BREAKDOWN:
  Performance Score:  7.2 / 10
  Feature Health:     6.8 / 10
  Regime Fit:         8.1 / 10

ACTIVE FLAGS:         UNSTABLE_SIGNAL

TOP DECAYED FEATURES:
  return_5d     decay_ratio=0.71  ks_stat=0.14  ⚠ FLAGGED
  volume_rel    decay_ratio=0.48  ks_stat=0.18  ⚠ FLAGGED
  spread_norm   decay_ratio=0.22  ks_stat=0.06

CURRENT REGIME:       MEAN_REVERTING
TRAINED PRIMARILY ON: NEUTRAL
REGIME MISMATCH:      Yes (minor — score not overridden)

SUGGESTED EXPERIMENTS (ranked):
  1. [HIGH]   Extend lookback on `return_5d` — test 21d → 63d
  2. [MEDIUM] VWAP-normalize `volume_rel`
  3. [MEDIUM] Drop bottom 5 features to stabilize ICIR
  4. [LOW]    Regime-conditional model for MEAN_REVERTING
═══════════════════════════════════════
```

---

## Risks & Failure Modes — Always Check

| Risk | Mitigation |
|---|---|
| Scoring in-sample | Assert OOS window only — never score on training data |
| Feature store snapshot lag | Assert snapshot timestamp ≤ eval_date before scoring |
| Regime detector whipsawing | Enforce 5-day smoothed regime — not raw daily |
| Composite masking hard flags | Hard flags checked before score, always override |
| Execution model mixed with alpha | Separate scorer instances, separate score cards |
| Permutation importance on small OOS | Require minimum 60 observations for Layer 2 |
| MASS_DRIFT misread as model failure | If >40% features drift simultaneously, suspect data pipeline first |

---

## Clarifying Questions to Ask Before Scoring

If inputs are underspecified, ask:

1. What date range is the OOS evaluation window?
2. Is the feature store snapshot aligned to the training cutoff date?
3. Has the model been retrained since the last evaluation, or is this the same checkpoint?
4. Is this the alpha model, execution model, or both?
5. Do you have a `regime_ic_map` from prior scoring runs, or should we build one now?

Do not proceed with scoring if OOS window < 20 trading days — insufficient for IC stability.

---

## Integration Notes

- **MLflow:** Log composite score, per-layer scores, decay report, and decision as run metrics
- **Alerting:** Emit alerts on TRIGGER_RETRAIN or RETIRE decisions and any hard flag activation
- **Versioning:** Tag each score card with model version hash + feature store snapshot date
- **Audit trail:** Persist full score card JSON alongside model artifact for reproducibility
