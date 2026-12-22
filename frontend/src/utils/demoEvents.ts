import type { DemoEventType, RealtimeState, RouteStop, UpcomingStationEta } from '../types'

export function buildStateUpdateFromDemoEvent(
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
    event_type: 'demo_event',
  }

  switch (event) {
    case 'congestion':
      return {
        ...base,
        congestion_level: 'High',
        current_delay_minutes: base.current_delay_minutes + 8,
        current_speed_kmph: Math.max(40, base.current_speed_kmph * 0.7),
        event_type: 'congestion',
      }
    case 'speed_restriction':
      return {
        ...base,
        speed_restriction: 1,
        current_speed_kmph: Math.max(35, base.current_speed_kmph * 0.55),
        current_delay_minutes: base.current_delay_minutes + 5,
        event_type: 'speed_restriction',
      }
    case 'unscheduled_stop':
      return {
        ...base,
        unscheduled_stop: 1,
        current_speed_kmph: 0,
        current_delay_minutes: base.current_delay_minutes + 12,
        event_type: 'unscheduled_stop',
      }
    case 'clear_congestion':
      return {
        ...base,
        congestion_level: 'Low',
        current_speed_kmph: Math.min(110, base.current_speed_kmph * 1.1),
        event_type: 'congestion_cleared',
      }
    case 'normal':
    default:
      return {
        ...base,
        congestion_level: 'Low',
        speed_restriction: 0,
        unscheduled_stop: 0,
        event_type: 'normal',
      }
  }
}

export function computeUpcomingEtas(
  route: RouteStop[],
  currentStation: string,
  predictedDelayMinutes: number,
): UpcomingStationEta[] {
  const idx = route.findIndex((s) => s.station_code === currentStation)
  if (idx < 0) return []

  const current = route[idx]
  const depParts = current.departure.split(':').map(Number)
  const depMinutes = depParts[0] * 60 + depParts[1]

  return route.slice(idx + 1).map((stop) => {
    const arrParts = stop.arrival.split(':').map(Number)
    const arrMinutes = arrParts[0] * 60 + arrParts[1]
    let delta = arrMinutes - depMinutes
    if (delta < 0) delta += 24 * 60
    return {
      station_code: stop.station_code,
      station_name: stop.station_name,
      station_sequence: stop.station_sequence,
      scheduled_arrival: stop.arrival,
      predicted_eta_minutes: Math.round(delta + predictedDelayMinutes),
    }
  })
}

export function formatMinutes(m: number): string {
  const h = Math.floor(m / 60)
  const min = Math.round(m % 60)
  if (h === 0) return `${min} min`
  return `${h}h ${min}m`
}

export function trendColor(trend: string): string {
  switch (trend) {
    case 'increasing':
      return 'text-red-600'
    case 'decreasing':
      return 'text-emerald-600'
    default:
      return 'text-slate-600'
  }
}

export function alertBadge(level: string): string {
  switch (level) {
    case 'critical':
      return 'bg-red-100 text-red-800'
    case 'high':
      return 'bg-orange-100 text-orange-800'
    case 'medium':
      return 'bg-amber-100 text-amber-800'
    default:
      return 'bg-emerald-100 text-emerald-800'
  }
}
