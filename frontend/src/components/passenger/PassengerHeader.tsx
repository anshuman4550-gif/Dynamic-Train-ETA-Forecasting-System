import type { EtaUpdate } from '../../types'
import { trendColor } from '../../utils/demoEvents'

interface PassengerHeaderProps {
  trainId: number
  trainName: string
  update: EtaUpdate | undefined
  stationNames: Record<string, string>
  connectionLabel: string
}

export function PassengerHeader({
  trainId,
  trainName,
  update,
  stationNames,
  connectionLabel,
}: PassengerHeaderProps) {
  const delay = update?.current_delay_minutes ?? 0
  const predictedDelay = update?.predicted_delay_minutes ?? 0
  const status =
    delay <= 1 ? 'On time' : delay <= 10 ? `Running ${Math.round(delay)} min late` : `Running ${Math.round(delay)} min late`

  const nextStation = update?.next_station ?? '—'
  const nextName = stationNames[nextStation] ?? nextStation
  const currentCode = update?.current_station ?? '—'
  const currentName = stationNames[currentCode] ?? currentCode

  const expectedArrival =
    update?.upcoming_stations?.find((s) => s.station_code === nextStation)?.predicted_arrival ??
    update?.predicted_eta_clock ??
    '—'

  const lastUpdated = update
    ? new Date(update.timestamp).toLocaleTimeString()
    : '—'

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Train</p>
          <h1 className="text-2xl font-bold text-slate-900">
            {trainId} — {trainName}
          </h1>
          <p className="mt-1 text-sm text-slate-500">{connectionLabel}</p>
        </div>
        <div className="text-right">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Status</p>
          <p className={`text-lg font-semibold ${delay > 10 ? 'text-red-600' : delay > 0 ? 'text-amber-600' : 'text-emerald-600'}`}>
            {update ? status : 'Awaiting update'}
          </p>
        </div>
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Info label="Current location" value={currentName} sub={currentCode} />
        <Info label="Next station" value={nextName} sub={nextStation} />
        <Info label="Expected arrival" value={expectedArrival} sub="at next stop" highlight />
        <Info
          label="Predicted delay"
          value={update ? `+${predictedDelay.toFixed(0)} min` : '—'}
          sub={update ? `trend: ${update.delay_trend}` : undefined}
          className={trendColor(update?.delay_trend ?? '')}
        />
      </div>

      <p className="mt-4 text-xs text-slate-400">Last updated {lastUpdated}</p>
    </section>
  )
}

function Info({
  label,
  value,
  sub,
  highlight,
  className,
}: {
  label: string
  value: string
  sub?: string
  highlight?: boolean
  className?: string
}) {
  return (
    <div className={`rounded-lg border p-4 ${highlight ? 'border-blue-200 bg-blue-50' : 'border-slate-100 bg-slate-50'}`}>
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-1 text-xl font-semibold ${className ?? 'text-slate-900'}`}>{value}</p>
      {sub && <p className="text-xs text-slate-500">{sub}</p>}
    </div>
  )
}
