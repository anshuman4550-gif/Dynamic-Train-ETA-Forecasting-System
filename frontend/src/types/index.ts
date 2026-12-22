export interface TrainSummary {
  train_id: number
  train_name: string
  train_type: string
  source: string
  destination: string
  station_count: number
}

export interface RouteStop {
  station_code: string
  station_name: string
  station_sequence: number
  arrival: string
  departure: string
  distance_from_source_km: number
}

export interface TrainDetail extends TrainSummary {
  route: RouteStop[]
  data_source?: string
}

export interface ContributingFactor {
  factor: string
  value: string
  impact: string
}

export interface Forecast {
  train_id: number
  current_station: string
  next_station: string
  predicted_eta_minutes_from_now: number
  predicted_delay_minutes: number
  delay_trend: string
  model_version: string
  data_source?: string
  contributing_factors?: ContributingFactor[]
  current_delay_minutes?: number
  congestion_level?: string
  weather_condition?: string
}

export interface RiskAssessment {
  train_id: number
  risk_level: string
  delay_trend: string
  summary: string
  congestion_level: string
  predicted_delay_minutes: number
  current_delay_minutes: number
  data_source?: string
}

export interface UpcomingStationEta {
  station_code: string
  station_name: string
  station_sequence: number
  scheduled_arrival: string
  predicted_arrival?: string
  predicted_delay_minutes?: number
  predicted_eta_minutes?: number
  status?: string
}

export interface RealtimeState {
  train_id: number
  current_station: string
  next_station: string
  current_delay_minutes?: number
  current_speed_kmph?: number
  speed?: number
  latitude?: number
  longitude?: number
  congestion_level?: string
  weather_condition?: string
  event_type?: string
  timestamp?: string
  distance_to_next_station_km?: number
  remaining_scheduled_minutes?: number
  [key: string]: unknown
}

export interface RealtimeForecast {
  predicted_eta_minutes_from_now: number
  predicted_delay_minutes: number
  delay_trend: string
  model_version: string
}

export interface EtaUpdate {
  type: 'eta_update'
  timestamp: string
  train_id: number
  current_station: string
  next_station: string
  latitude?: number
  longitude?: number
  current_delay_minutes: number
  predicted_delay_minutes: number
  predicted_eta_minutes_from_now: number
  predicted_eta_clock: string | null
  delay_trend: string
  model_version: string
  congestion_level: string
  weather_condition: string
  event_type?: string
  risk_level: string
  upcoming_stations: UpcomingStationEta[]
  state: RealtimeState
  forecast: RealtimeForecast
}

export interface RealtimeMessage {
  type: 'eta_update' | 'eta_prediction' | 'connection' | 'error'
  train_id?: number
  state?: RealtimeState
  forecast?: RealtimeForecast
  data_source?: string
  message?: string
  status?: string
}

export interface PredictionRequest {
  train_id: number
  current_station: string
  next_station: string
  current_delay_minutes: number
  current_speed_kmph: number
  congestion_level: string
  weather_condition: string
  speed_restriction?: number
  unscheduled_stop?: number
  preceding_train_delay_minutes?: number
}

export interface ModelMetricsEntry {
  delay_mae_minutes?: number | null
  delay_rmse_minutes?: number | null
  delay_r2?: number | null
  eta_mae_minutes?: number | null
  eta_rmse_minutes?: number | null
}

export interface ModelMetrics {
  model_version: string
  target_variable: string
  eta_formula: string
  train_test_strategy: string
  test_train_numbers: number[]
  test_rows: number
  feature_count?: number | null
  disclaimer: string
  comparison: Record<string, ModelMetricsEntry>
  selected_model: string
  analysis?: string | null
  data_source?: string
}

export interface StationMeta {
  station_code: string
  station_name: string
  latitude: number
  longitude: number
  railway_zone: string
}

export type DemoEventType =
  | 'normal'
  | 'congestion'
  | 'speed_restriction'
  | 'unscheduled_stop'
  | 'clear_congestion'

export interface TrainSnapshot {
  train: TrainSummary
  forecast?: Forecast
  risk?: RiskAssessment
  state?: RealtimeState
  etaUpdate?: EtaUpdate
}
