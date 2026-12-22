import type { TrainSnapshot } from '../../types'
import { trendColor } from '../../utils/demoEvents'

interface TrainStatusGridProps {
  snapshots: TrainSnapshot[]
  activeTrainId: number | null
  onSelect: (trainId: number) => void
}

function riskBadge(level?: string) {
  switch (level?.toUpperCase()) {
    case 'HIGH':
      return 'bg-red-100 text-red-800'
    case 'MEDIUM':
      return 'bg-amber-100 text-amber-800'
    default:
      return 'bg-emerald-100 text-emerald-800'
  }
}

export function TrainStatusGrid({ snapshots, activeTrainId, onSelect }: TrainStatusGridProps) {
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="min-w-full text-sm">
        <thead className="bg-slate-800 text-left text-xs uppercase text-slate-300">
          <tr>
            <th className="px-3 py-2">Train</th>
            <th className="px-3 py-2">Current delay</th>
            <th className="px-3 py-2">Predicted delay</th>
            <th className="px-3 py-2">Next station</th>
            <th className="px-3 py-2">ETA</th>
            <th className="px-3 py-2">Trend</th>
            <th className="px-3 py-2">Congestion</th>
            <th className="px-3 py-2">Risk</th>
          </tr>
        </thead>
        <tbody>
          {snapshots.map(({ train, etaUpdate, forecast, risk }) => {
            const live = etaUpdate
            const f = live ?? forecast
            const delay = live?.current_delay_minutes ?? forecast?.current_delay_minutes ?? 0
            const pred = f?.predicted_delay_minutes
            const next = live?.next_station ?? forecast?.next_station ?? '—'
            const eta = live?.predicted_eta_clock ?? (f ? formatClock(f.predicted_eta_minutes_from_now) : '—')
            const congestion = live?.congestion_level ?? forecast?.congestion_level ?? '—'
            const riskLevel = live?.risk_level ?? risk?.risk_level ?? 'LOW'
            const trend = live?.delay_trend ?? forecast?.delay_trend ?? '—'

            return (
              <tr
                key={train.train_id}
                onClick={() => onSelect(train.train_id)}
                className={`cursor-pointer border-t border-slate-100 hover:bg-slate-50 ${activeTrainId === train.train_id ? 'bg-blue-50' : ''}`}
              >
                <td className="px-3 py-2 font-medium">
                  {train.train_id}
                  <span className="block text-xs text-slate-500">{train.train_name}</span>
                </td>
                <td className="px-3 py-2">{delay.toFixed(1)} min</td>
                <td className="px-3 py-2 font-semibold">{pred != null ? `${pred.toFixed(1)} min` : '—'}</td>
                <td className="px-3 py-2">{next}</td>
                <td className="px-3 py-2 font-medium">{eta}</td>
                <td className={`px-3 py-2 capitalize ${trendColor(trend)}`}>{trend}</td>
                <td className="px-3 py-2">{congestion}</td>
                <td className="px-3 py-2">
                  <span className={`rounded px-2 py-0.5 text-xs font-medium ${riskBadge(riskLevel)}`}>
                    {riskLevel}
                  </span>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function formatClock(minutesFromNow: number): string {
  const now = new Date()
  const total = now.getHours() * 60 + now.getMinutes() + Math.round(minutesFromNow)
  const h = Math.floor((total % (24 * 60)) / 60)
  const m = total % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`
}

export function StationForecastList({
  upcoming,
}: {
  upcoming: {
    station_code: string
    station_name: string
    scheduled_arrival: string
    predicted_arrival?: string
    predicted_delay_minutes?: number
  }[]
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <h3 className="mb-2 text-sm font-semibold">Upcoming Station Forecast</h3>
      {upcoming.length === 0 ? (
        <p className="text-sm text-slate-500">Waiting for route forecast from ETA engine…</p>
      ) : (
        <ul className="space-y-1 text-sm">
          {upcoming.slice(0, 8).map((s) => (
            <li key={s.station_code} className="flex justify-between border-b border-slate-50 py-1">
              <span>
                {s.station_code} {s.station_name}
              </span>
              <span className="font-medium">
                {s.predicted_arrival ?? '—'}{' '}
                <span className="text-slate-400">
                  (+{s.predicted_delay_minutes?.toFixed(0) ?? '—'} min)
                </span>
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
