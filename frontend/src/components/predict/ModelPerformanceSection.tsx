import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { ModelMetrics } from '../../types'
import { LoadingSpinner } from '../common/LoadingSpinner'
import { ErrorAlert } from '../common/ErrorAlert'

interface ModelPerformanceSectionProps {
  metrics: ModelMetrics | null
  loading: boolean
  error: string | null
}

export function ModelPerformanceSection({ metrics, loading, error }: ModelPerformanceSectionProps) {
  if (loading) return <LoadingSpinner label="Loading model metrics…" />
  if (error) return <ErrorAlert message={error} />
  if (!metrics) return null

  const chartData = Object.entries(metrics.comparison).map(([name, m]) => ({
    name: name.replace(/_/g, ' '),
    delay_mae: m.delay_mae_minutes ?? 0,
    eta_mae: m.eta_mae_minutes ?? 0,
  }))

  const xgb = metrics.comparison.xgboost

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="text-sm font-semibold text-slate-800">Model Performance (Held-Out Test Set)</h2>
      <p className="mt-1 text-xs text-slate-500">{metrics.train_test_strategy}</p>
      <p className="text-xs text-slate-500">
        Test trains: {metrics.test_train_numbers.join(', ')} · {metrics.test_rows} rows
      </p>

      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        <MetricCard label="Delay MAE" value={`${xgb?.delay_mae_minutes?.toFixed(2) ?? '—'} min`} />
        <MetricCard label="Delay RMSE" value={`${xgb?.delay_rmse_minutes?.toFixed(2) ?? '—'} min`} />
        <MetricCard label="Delay R²" value={xgb?.delay_r2?.toFixed(3) ?? '—'} />
      </div>

      {metrics.analysis && (
        <p className="mt-3 rounded bg-slate-50 p-3 text-xs text-slate-700">{metrics.analysis}</p>
      )}

      <div className="mt-4 h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 10 }} />
            <YAxis unit=" min" tick={{ fontSize: 11 }} />
            <Tooltip />
            <Legend />
            <Bar dataKey="delay_mae" name="Delay MAE (min)" fill="#2563eb" />
            <Bar dataKey="eta_mae" name="ETA MAE (min)" fill="#64748b" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <p className="mt-3 text-[10px] text-slate-500">{metrics.disclaimer}</p>
    </section>
  )
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-slate-100 bg-slate-50 p-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-lg font-semibold text-slate-900">{value}</p>
    </div>
  )
}
