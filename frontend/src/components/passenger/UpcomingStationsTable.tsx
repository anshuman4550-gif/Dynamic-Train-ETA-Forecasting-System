import type { UpcomingStationEta } from '../../types'
import { EmptyState } from '../common/EmptyState'

interface UpcomingStationsTableProps {
  stations: UpcomingStationEta[]
}

export function UpcomingStationsTable({ stations }: UpcomingStationsTableProps) {
  const upcoming = stations.filter((s) => s.status !== 'current')

  if (upcoming.length === 0) {
    return (
      <EmptyState
        title="Upcoming stations loading"
        description="Station forecasts arrive with the next WebSocket ETA update."
      />
    )
  }

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
      <table className="min-w-full text-sm">
        <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
          <tr>
            <th className="px-4 py-3">Station</th>
            <th className="px-4 py-3">Scheduled</th>
            <th className="px-4 py-3">Predicted</th>
            <th className="px-4 py-3">Delay</th>
          </tr>
        </thead>
        <tbody>
          {upcoming.map((s) => (
            <tr key={s.station_code} className="border-t border-slate-100">
              <td className="px-4 py-2 font-medium">
                {s.station_name}
                <span className="ml-2 text-slate-400">{s.station_code}</span>
              </td>
              <td className="px-4 py-2">{s.scheduled_arrival}</td>
              <td className="px-4 py-2 font-semibold text-blue-700">
                {s.predicted_arrival ?? '—'}
              </td>
              <td className="px-4 py-2">
                {s.predicted_delay_minutes != null
                  ? `+${s.predicted_delay_minutes.toFixed(0)} min`
                  : '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
