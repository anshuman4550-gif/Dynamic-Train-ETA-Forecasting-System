# ETA Baseline — SIH26028

> **SYNTHETIC data** — results below are on simulated prototype data, not official Indian Railways operations.

## Purpose

Before training ML models (Phase 4), we establish **conventional ETA baselines** to objectively compare against later XGBoost and other models.

The baselines predict **future delay at the next station** and derive **ETA minutes from now** using only information available at prediction time.

## Data

| Item | Value |
|------|-------|
| Source | `data/processed/eta_training_ready.csv` (30,000 rows) |
| ETA ground truth | `predicted_eta_minutes_from_now` from `eta_training_synthetic.csv` (evaluation only) |
| Target (delay) | `future_delay_minutes` |
| Train rows | 23,944 |
| Test rows | 6,056 |
| Split | **Train-number holdout** — test trains `12701`, `12801` |

**No timestamp** exists in the processed dataset, so a chronological split is not possible. Holding out entire trains avoids mixing the same train across train/test splits.

## Leakage prevention

**Not used as inputs:**

- `future_delay_minutes` (target)
- `predicted_eta_minutes_from_now` (outcome / target-derived)
- `record_id`, station name text fields

**Used at prediction time:**

- `remaining_scheduled_minutes`
- `current_delay_minutes`
- `historical_section_delay_minutes` (Baseline 3 only)

Recovery blend weight `alpha` is fit **on the training split only** via grid search minimizing delay MAE.

## Methodology

### Baseline 1 — Schedule Only

Assumes the train recovers to timetable — no delay propagation.

```
predicted_future_delay = 0
predicted_eta_minutes_from_now = remaining_scheduled_minutes
```

### Baseline 2 — Current Delay

Assumes current delay fully persists to the next station.

```
predicted_future_delay = current_delay_minutes
predicted_eta_minutes_from_now = remaining_scheduled_minutes + current_delay_minutes
```

### Baseline 3 — Delay + Historical Recovery

Blends current delay with historical section delay. Weight `alpha` is **data-driven** (grid search on train split, 101 points in [0, 1]):

```
predicted_future_delay = alpha * current_delay_minutes + (1 - alpha) * historical_section_delay_minutes
predicted_eta_minutes_from_now = remaining_scheduled_minutes + predicted_future_delay
```

On the synthetic test split, **alpha = 1.0**, so Baseline 3 equals Baseline 2 — current delay dominates historical section delay for this dataset.

## Evaluation metrics

Computed on the **held-out test trains** only:

| Metric | Description |
|--------|-------------|
| Delay MAE | Mean absolute error of predicted vs actual `future_delay_minutes` (minutes) |
| Delay RMSE | Root mean squared error of future delay (minutes) |
| ETA MAE | Mean absolute error of predicted vs actual ETA (minutes) |
| ETA RMSE | Root mean squared error of ETA (minutes) |

## Actual results

Generated: see `ml/evaluation/baseline_results.json`

| Baseline | Delay MAE | Delay RMSE | ETA MAE | ETA RMSE | Parameters |
|----------|-----------|------------|---------|----------|------------|
| Schedule Only | **19.58** | **21.59** | **23.63** | **25.39** | — |
| Current Delay | **12.25** | **14.76** | **15.90** | **18.25** | — |
| Delay + Historical Recovery | **12.25** | **14.76** | **15.90** | **18.25** | alpha = 1.0 |

**Observations (synthetic test split):**

- Propagating **current delay** reduces delay MAE by ~7.3 minutes vs schedule-only (19.58 → 12.25).
- Schedule-only ETA error is high (~23.6 min MAE) because synthetic records carry non-zero future delays on average (~19.7 min).
- Historical recovery **does not improve** over current-delay persistence on this data — fitted alpha = 1.0.

These metrics define the **bar for Phase 4 ML** — any model must beat ~12.25 min delay MAE on the same split to add value.

## Limitations

- Synthetic data — patterns may not reflect real Indian Railways delay dynamics.
- No timestamp — train-number holdout is a proxy, not true temporal forecasting evaluation.
- Baseline 3 alpha fit on train may not generalize; alpha = 1.0 here means historical section delay adds no value on top of current delay for this synthetic set.
- ETA ground truth uses synthetic `predicted_eta_minutes_from_now`; computed ETA from baselines uses `remaining + predicted_delay` (consistent formulation).
- Baselines ignore speed, congestion, weather, and other features available in the dataset — ML can leverage these in Phase 4.

## How to run

```bash
cd /workspace
PYTHONPATH=/workspace python -m ml.baseline.evaluate_baseline
```

Notebook: `ml/notebooks/02_baseline_eta.ipynb`

## Code layout

```
ml/baseline/
├── baseline_eta.py      # Predictor implementations
├── evaluate_baseline.py # Metrics and JSON export
└── __init__.py
```
