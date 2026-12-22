import type { Forecast, RiskAssessment, UpcomingStationEta } from '../../types'
import { formatMinutes, trendColor } from '../../utils/demoEvents'
import { UpcomingStationsTable } from '../passenger/UpcomingStationsTable'

interface PredictionResultCardProps {
  result: Forecast & { eta_formula?: string; upcoming_stations?: UpcomingStationEta[] }
  risk: RiskAssessment | null
}

export function PredictionResultCard({ result, risk }: PredictionResultCardProps) {
  return (
    <section className="space-y-4">
      <div className="rounded-lg border border-blue-200 bg-blue-50 p-5">
        <h2 className="text-sm font-semibold text-blue-900">Prediction Result</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Stat label="Predicted ETA" value={formatMinutes(result.predicted_eta_minutes_from_now)} primary />
          <Stat label="Predicted delay" value={`${result.predicted_delay_minutes.toFixed(1)} min`} />
          <Stat label="Current delay" value={`${(result.current_delay_minutes ?? 0).toFixed(1)} min`} />
          <Stat label="Delay trend" value={result.delay_trend} className={trendColor(result.delay_trend)} />
          <Stat label="Current location" value={result.current_station} />
          <Stat label="Next station" value={result.next_station} />
          <Stat label="Congestion" value={result.congestion_level ?? '—'} />
          {risk && <Stat label="Risk" value={risk.risk_level} />}
        </div>
        {result.eta_formula && (
          <p className="mt-4 text-xs text-blue-800">
            Formula: <code className="rounded bg-white px-1">{result.eta_formula}</code>
          </p>
        )}
      </div>
      {result.upcoming_stations && result.upcoming_stations.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-slate-800">Upcoming station forecast</h3>
          <UpcomingStationsTable stations={result.upcoming_stations} />
        </div>
      )}
    </section>
  )
}

function Stat({
  label,
  value,
  primary,
  className,
}: {
  label: string
  value: string
  primary?: boolean
  className?: string
}) {
  return (
    <div className={`rounded-lg border p-3 ${primary ? 'border-blue-300 bg-white' : 'border-blue-100 bg-white/70'}`}>
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-1 text-lg font-semibold capitalize ${className ?? 'text-slate-900'}`}>{value}</p>
    </div>
  )
}
