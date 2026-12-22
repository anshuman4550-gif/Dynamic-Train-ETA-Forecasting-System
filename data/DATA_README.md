# SIH26028 Data Package

IMPORTANT: The files in this package are SYNTHETIC / SIMULATED prototype data.
They are NOT official Indian Railways operational data and must not be represented as such.

## Files

### raw/
- ir_train.csv — synthetic journey-level historical delay records
- ir_test.csv — synthetic feature-only test records
- ir_data_dictionary.csv — schema and feature descriptions
- stations.json — railway station metadata
- trains.json — train metadata
- schedules.json — train-station schedules

### processed/
- eta_training_synthetic.csv — synthetic station-level ETA training data
- realtime_simulation_sample.csv — sample real-time event stream for demo/testing

## Recommended use

Use `eta_training_synthetic.csv` for the first working ETA model.
Use the files under `raw/` to demonstrate the data integration architecture.
Use `realtime_simulation_sample.csv` to test dynamic ETA updates.

Later, replace synthetic data with validated public/authorized railway data.
