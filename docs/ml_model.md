# ML ETA Model — SIH26028 (XGBoost v1)

> **SYNTHETIC data** — metrics and model trained on simulated prototype data, not official Indian Railways operations.

## Problem formulation

Predict **future delay at the next station** (`future_delay_minutes`) using only information available at prediction time. Derive ETA:

```
predicted_eta_minutes_from_now = remaining_scheduled_minutes + predicted_future_delay
```

This supports dynamic station-wise ETA forecasting for the SIH26028 prototype.

## Target

| Field | Role |
|-------|------|
| `future_delay_minutes` | Primary regression target |
| `predicted_eta_minutes_from_now` | Derived ETA (evaluation vs synthetic label) |

## Feature engineering

### Numeric features (11)

| Feature | Why valid at prediction time |
|---------|------------------------------|
| `station_sequence` | Route progress from timetable/GPS |
| `current_delay_minutes` | Observed delay at current station |
| `current_speed_kmph` | Current operational speed |
| `distance_to_next_station_km` | Route distance to next stop |
| `historical_section_delay_minutes` | Historical section delay pattern |
| `historical_average_speed_kmph` | Historical section speed |
| `station_dwell_minutes` | Dwell at current station |
| `speed_restriction` | Active restriction flag |
| `unscheduled_stop` | Disruption indicator |
| `preceding_train_delay_minutes` | Upstream delay propagation |
| `remaining_scheduled_minutes` | Schedule context (not the ETA outcome) |

### Categorical features (7) — one-hot encoded

| Feature | Source | Why valid |
|---------|--------|-----------|
| `train_number` | Ready CSV | Train identity metadata |
| `current_station` | Ready CSV | Location context |
| `next_station` | Ready CSV | Section destination |
| `congestion_level` | Ready CSV | Operational state |
| `weather_condition` | Ready CSV | External factor |
| `train_type` | `trains.json` merge | Train category metadata |
| `railway_zone` | `stations.json` merge | Zone metadata |

**Not used:** `train_name` (redundant), station name text fields, `record_id`.

No temporal timestamp exists in the dataset — `station_sequence` proxies route progress.

### Excluded (leakage prevention)

- `future_delay_minutes` — target
- `predicted_eta_minutes_from_now` — outcome derived from target + schedule
- Any actual future arrival/departure fields

See `ml/models/xgboost_eta_v1_metadata.json` for the full encoded feature list.

## Train/test strategy

- **Split:** Train-number holdout (same as Phase 3 baseline)
- **Train:** 23,944 rows (8 trains)
- **Test:** 6,056 rows (trains `12701`, `12801`)
- **Rationale:** No timestamp in processed data; holding out entire trains avoids train-level leakage

## Model

| Property | Value |
|----------|-------|
| Algorithm | XGBRegressor |
| Version | `xgboost_eta_v1` |
| Saved artifact | `ml/models/xgboost_eta_v1.joblib` |
| Metadata | `ml/models/xgboost_eta_v1_metadata.json` |

### Hyperparameters (initial, no extensive tuning)

```
n_estimators=200, max_depth=6, learning_rate=0.1,
subsample=0.8, colsample_bytree=0.8, random_state=42
```

## Evaluation (test set)

| Model | Delay MAE | Delay RMSE | Delay R² | ETA MAE | ETA RMSE |
|-------|-----------|------------|----------|---------|----------|
| Schedule Only | 19.58 | 21.59 | — | 23.63 | 25.39 |
| Current Delay | 12.25 | 14.76 | — | 15.90 | 18.25 |
| **XGBoost v1** | **2.84** | **3.58** | **0.846** | **4.72** | **5.72** |

**Result:** XGBoost beats the current-delay baseline by **9.41 min** delay MAE on the test split.

Full results: `ml/evaluation/model_results.json`

## Limitations

- **Synthetic data** — strong performance may reflect synthetic data generation patterns, not real railway operations.
- **Train-number split** — not a true temporal forecast evaluation.
- **No hyperparameter tuning** — further gains may be possible with careful tuning and cross-validation.
- **One-hot encoding** — high cardinality if scaled to national station sets; consider target encoding or embeddings later.
- **Model artifact** — `*.joblib` is gitignored; retrain via `python -m ml.training.train_xgboost`.
- **Generalization** — test covers only 2 of 10 trains; performance on unseen routes may differ.

## How to train

```bash
PYTHONPATH=/workspace python -m ml.training.train_xgboost
```

Notebook: `ml/notebooks/03_xgboost_eta.ipynb`
