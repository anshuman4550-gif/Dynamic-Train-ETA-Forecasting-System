import type {
  DemoEventType,
  EtaUpdate,
  RealtimeForecast,
  RealtimeState,
  UpcomingStationEta,
} from '../types'
import { getWebSocketUrl } from './api'

export type ConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'error'

export type RealtimeListener = (event: {
  type: 'connection' | 'eta_update' | 'error'
  status?: ConnectionStatus
  message?: string
  update?: EtaUpdate
}) => void

export class RealtimeClient {
  private ws: WebSocket | null = null
  private listeners = new Set<RealtimeListener>()
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private pendingActions: object[] = []
  private subscribedTrainId: number | null = null
  private fleetSubscribed = false
  private intentionalClose = false

  addListener(listener: RealtimeListener) {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  private emit(event: Parameters<RealtimeListener>[0]) {
    this.listeners.forEach((l) => l(event))
  }

  connect() {
    if (this.ws?.readyState === WebSocket.OPEN || this.ws?.readyState === WebSocket.CONNECTING) {
      return
    }

    const wsUrl = getWebSocketUrl()
    if (!wsUrl) {
      this.emit({
        type: 'error',
        status: 'error',
        message: 'WebSocket URL not configured. Set VITE_API_BASE_URL in Vercel.',
      })
      return
    }

    this.intentionalClose = false
    this.emit({ type: 'connection', status: 'connecting' })
    this.ws = new WebSocket(wsUrl)

    this.ws.onopen = () => {
      this.emit({ type: 'connection', status: 'connected' })
      const queue = [...this.pendingActions]
      this.pendingActions = []
      queue.forEach((payload) => this.send(payload))
    }

    this.ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data) as Record<string, unknown>
        if (data.type === 'connection') {
          this.emit({ type: 'connection', status: 'connected', message: String(data.message ?? '') })
          return
        }
        if (data.type === 'error') {
          this.emit({ type: 'error', status: 'error', message: String(data.message ?? 'Unknown error') })
          return
        }
        if (data.type === 'eta_update') {
          this.emit({ type: 'eta_update', update: data as unknown as EtaUpdate })
          return
        }
        // Backward compatibility
        if (data.type === 'eta_prediction') {
          const forecast = data.forecast as RealtimeForecast
          const state = data.state as RealtimeState
          this.emit({
            type: 'eta_update',
            update: {
              type: 'eta_update',
              timestamp: String(state.timestamp ?? new Date().toISOString()),
              train_id: Number(data.train_id),
              current_station: String(state.current_station),
              next_station: String(state.next_station),
              latitude: state.latitude,
              longitude: state.longitude,
              current_delay_minutes: Number(state.current_delay_minutes ?? 0),
              predicted_delay_minutes: forecast.predicted_delay_minutes,
              predicted_eta_minutes_from_now: forecast.predicted_eta_minutes_from_now,
              predicted_eta_clock: null,
              delay_trend: forecast.delay_trend,
              model_version: forecast.model_version,
              congestion_level: String(state.congestion_level ?? 'Low'),
              weather_condition: String(state.weather_condition ?? 'Clear'),
              event_type: state.event_type as string | undefined,
              risk_level: 'LOW',
              upcoming_stations: [],
              state,
              forecast,
            },
          })
        }
      } catch {
        this.emit({ type: 'error', status: 'error', message: 'Invalid WebSocket payload' })
      }
    }

    this.ws.onerror = () => {
      this.emit({ type: 'error', status: 'error', message: 'WebSocket connection error' })
    }

    this.ws.onclose = () => {
      this.ws = null
      if (!this.intentionalClose) {
        this.emit({ type: 'connection', status: 'disconnected' })
        this.reconnectTimer = setTimeout(() => this.connect(), 3000)
      }
    }
  }

  disconnect() {
    this.intentionalClose = true
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer)
    this.ws?.close()
    this.ws = null
    this.emit({ type: 'connection', status: 'disconnected' })
  }

  private send(payload: object) {
    if (this.ws?.readyState !== WebSocket.OPEN) {
      this.pendingActions.push(payload)
      this.connect()
      return
    }
    this.ws.send(JSON.stringify(payload))
  }

  subscribe(trainId: number) {
    this.subscribedTrainId = trainId
    this.send({ action: 'subscribe', train_id: trainId })
  }

  subscribeFleet() {
    this.fleetSubscribed = true
    this.send({ action: 'subscribe_fleet' })
  }

  startSimulation(trainId: number, intervalSeconds = 5) {
    this.send({
      action: 'start_simulation',
      train_id: trainId,
      update_interval_seconds: intervalSeconds,
    })
  }

  startDemoScenario(trainId: number) {
    this.send({ action: 'start_demo_scenario', train_id: trainId })
  }

  stopSimulation() {
    this.send({ action: 'stop_simulation' })
  }

  sendStateUpdate(state: RealtimeState & Record<string, unknown>) {
    this.send({ action: 'state_update', state })
  }

  resubscribe() {
    if (this.subscribedTrainId != null) this.subscribe(this.subscribedTrainId)
    if (this.fleetSubscribed) this.subscribeFleet()
  }
}

export function applyDemoEventToState(
  current: RealtimeState,
  trainId: number,
  event: DemoEventType,
): RealtimeState & Record<string, unknown> {
  const base = {
    train_id: trainId,
    current_station: current.current_station,
    next_station: current.next_station,
    current_delay_minutes: current.current_delay_minutes ?? 0,
    current_speed_kmph: current.current_speed_kmph ?? current.speed ?? 85,
    distance_to_next_station_km: current.distance_to_next_station_km ?? 100,
    historical_section_delay_minutes: 3,
    station_dwell_minutes: 4,
    congestion_level: current.congestion_level ?? 'Low',
    weather_condition: current.weather_condition ?? 'Clear',
    speed_restriction: 0,
    unscheduled_stop: 0,
    preceding_train_delay_minutes: 0,
    remaining_scheduled_minutes: current.remaining_scheduled_minutes ?? 300,
    latitude: current.latitude,
    longitude: current.longitude,
    timestamp: new Date().toISOString(),
  }

  switch (event) {
    case 'congestion':
      return {
        ...base,
        congestion_level: 'High',
        current_delay_minutes: base.current_delay_minutes + 8,
        current_speed_kmph: Math.max(40, base.current_speed_kmph * 0.7),
        event_type: 'CONGESTION',
      }
    case 'speed_restriction':
      return {
        ...base,
        speed_restriction: 1,
        current_speed_kmph: Math.max(35, base.current_speed_kmph * 0.55),
        current_delay_minutes: base.current_delay_minutes + 5,
        event_type: 'SPEED_RESTRICTION',
      }
    case 'unscheduled_stop':
      return {
        ...base,
        unscheduled_stop: 1,
        current_speed_kmph: 0,
        current_delay_minutes: base.current_delay_minutes + 12,
        event_type: 'UNSCHEDULED_STOP',
      }
    case 'clear_congestion':
      return {
        ...base,
        congestion_level: 'Low',
        current_speed_kmph: Math.min(110, base.current_speed_kmph * 1.1 || 85),
        speed_restriction: 0,
        unscheduled_stop: 0,
        event_type: 'CONGESTION_CLEARED',
      }
    case 'normal':
    default:
      return {
        ...base,
        congestion_level: 'Low',
        speed_restriction: 0,
        unscheduled_stop: 0,
        event_type: 'NORMAL',
      }
  }
}

export function mapUpcoming(stations: EtaUpdate['upcoming_stations']): UpcomingStationEta[] {
  return stations.map((s) => ({
    station_code: s.station_code,
    station_name: s.station_name,
    station_sequence: s.station_sequence,
    scheduled_arrival: s.scheduled_arrival,
    predicted_arrival: s.predicted_arrival,
    predicted_delay_minutes: s.predicted_delay_minutes,
    status: s.status,
  }))
}
