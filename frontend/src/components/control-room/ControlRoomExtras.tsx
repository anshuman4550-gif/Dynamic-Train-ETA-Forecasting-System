import type { ModelMetrics } from '../../types'

export function ModelInfoPanel({
  metrics,
  metricsLoading,
  metricsError,
  onRetryMetrics,
}: {
  metrics: ModelMetrics | null
  metricsLoading?: boolean
  metricsError?: string | null
  onRetryMetrics?: () => void
}) {
  const xgb = metrics?.comparison?.xgboost

  let statusLabel = 'Model metrics pending'
  let statusClass = 'text-slate-500'
  if (metricsLoading) {
    statusLabel = 'Loading metrics…'
    statusClass = 'text-slate-500'
  } else if (metricsError) {
    statusLabel = 'Metrics unavailable'
    statusClass = 'text-amber-700'
  } else if (metrics) {
    statusLabel = 'MODEL READY'
    statusClass = 'text-emerald-700'
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <h3 className="text-sm font-semibold text-slate-800">Prediction Engine</h3>
      <dl className="mt-3 space-y-2 text-sm">
        <div className="flex justify-between gap-4">
          <dt className="text-slate-500">Model</dt>
          <dd className="font-medium text-slate-900">XGBoost ETA/Delay Model</dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-slate-500">Metrics status</dt>
          <dd className={`font-medium ${statusClass}`}>{statusLabel}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Input features</dt>
          <dd className="mt-1 text-xs leading-relaxed text-slate-700">
            Current delay, speed, distance, historical section delay, congestion, weather, speed
            restriction, unscheduled stop, remaining scheduled time, train/station metadata
          </dd>
        </div>
        {xgb && (
          <div className="border-t border-slate-100 pt-2">
            <dt className="text-slate-500">Held-out test metrics</dt>
            <dd className="mt-1 text-xs text-slate-700">
              MAE: {xgb.delay_mae_minutes?.toFixed(2)} min · RMSE: {xgb.delay_rmse_minutes?.toFixed(2)} min
              {xgb.delay_r2 != null && ` · R²: ${xgb.delay_r2.toFixed(3)}`}
            </dd>
          </div>
        )}
        {metricsError && onRetryMetrics && (
          <div className="border-t border-slate-100 pt-2">
            <p className="text-xs text-amber-800">Could not load evaluation metrics.</p>
            <button
              type="button"
              onClick={onRetryMetrics}
              className="mt-2 rounded bg-slate-800 px-2 py-1 text-xs text-white hover:bg-slate-900"
            >
              Retry
            </button>
          </div>
        )}
      </dl>
    </div>
  )
}

export function EventLogPanel({
  entries,
}: {
  entries: { time: string; message: string }[]
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <h3 className="text-sm font-semibold text-slate-800">Event History</h3>
      {entries.length === 0 ? (
        <p className="mt-2 text-sm text-slate-500">No simulated events yet.</p>
      ) : (
        <ul className="mt-2 max-h-48 space-y-1 overflow-y-auto text-xs">
          {entries.map((e, i) => (
            <li key={`${e.time}-${i}`} className="border-b border-slate-50 py-1 text-slate-700">
              <span className="font-mono text-slate-400">{e.time}</span> {e.message}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
