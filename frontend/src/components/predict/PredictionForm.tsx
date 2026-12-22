import type { ReactNode } from 'react'
import type { PredictionRequest, TrainDetail } from '../../types'

interface PredictionFormProps {
  trains: { train_id: number; train_name: string }[]
  detail: TrainDetail | null
  values: PredictionRequest
  onChange: (values: PredictionRequest) => void
  onSubmit: () => void
  loading: boolean
  disabled?: boolean
}

export function PredictionForm({
  trains,
  detail,
  values,
  onChange,
  onSubmit,
  loading,
  disabled,
}: PredictionFormProps) {
  const segments =
    detail?.route.slice(0, -1).map((stop, i) => ({
      current: stop.station_code,
      next: detail.route[i + 1].station_code,
      label: `${stop.station_code} → ${detail.route[i + 1].station_code}`,
    })) ?? []

  const setSegment = (label: string) => {
    const [current, next] = label.split(' → ')
    onChange({ ...values, current_station: current, next_station: next })
  }

  const segmentValue = `${values.current_station} → ${values.next_station}`

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="text-sm font-semibold text-slate-800">Operational Inputs</h2>
      <p className="mb-4 text-xs text-slate-500">
        Select train and segment, then set delay and conditions. Predictions use the same
        preprocessing as model training.
      </p>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Field label="Train">
          <select
            className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={values.train_id}
            onChange={(e) => onChange({ ...values, train_id: Number(e.target.value) })}
          >
            {trains.map((t) => (
              <option key={t.train_id} value={t.train_id}>
                {t.train_id} — {t.train_name}
              </option>
            ))}
          </select>
        </Field>

        <Field label="Route segment">
          <select
            className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={segmentValue}
            onChange={(e) => setSegment(e.target.value)}
            disabled={segments.length === 0}
          >
            {segments.map((s) => (
              <option key={s.label} value={s.label}>
                {s.label}
              </option>
            ))}
          </select>
        </Field>

        <Field label="Current delay (min)">
          <input
            type="number"
            min={0}
            max={300}
            step={0.5}
            className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={values.current_delay_minutes}
            onChange={(e) =>
              onChange({ ...values, current_delay_minutes: Number(e.target.value) })
            }
          />
        </Field>

        <Field label="Current speed (km/h)">
          <input
            type="number"
            min={0}
            max={160}
            step={1}
            className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={values.current_speed_kmph}
            onChange={(e) =>
              onChange({ ...values, current_speed_kmph: Number(e.target.value) })
            }
          />
        </Field>

        <Field label="Congestion">
          <select
            className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={values.congestion_level}
            onChange={(e) => onChange({ ...values, congestion_level: e.target.value })}
          >
            <option value="Low">Low</option>
            <option value="Medium">Medium</option>
            <option value="High">High</option>
          </select>
        </Field>

        <Field label="Weather">
          <select
            className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={values.weather_condition}
            onChange={(e) => onChange({ ...values, weather_condition: e.target.value })}
          >
            {['Clear', 'Cloudy', 'Fog', 'Rain', 'Heavy Rain'].map((w) => (
              <option key={w} value={w}>
                {w}
              </option>
            ))}
          </select>
        </Field>
      </div>

      <button
        type="button"
        disabled={disabled || loading}
        onClick={onSubmit}
        className="mt-5 rounded bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-400"
      >
        {loading ? 'Predicting…' : 'Predict ETA'}
      </button>
    </section>
  )
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block font-medium text-slate-700">{label}</span>
      {children}
    </label>
  )
}
