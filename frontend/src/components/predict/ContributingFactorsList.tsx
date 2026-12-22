import type { ContributingFactor } from '../../types'

export function ContributingFactorsList({ factors }: { factors: ContributingFactor[] }) {
  if (factors.length === 0) return null

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="text-sm font-semibold text-slate-800">Model Inputs Used</h2>
      <p className="mb-3 text-xs text-slate-500">
        Features passed to XGBoost for this prediction (not causal attribution).
      </p>
      <ul className="divide-y divide-slate-100 text-sm">
        {factors.map((f) => (
          <li key={f.factor} className="flex justify-between py-2">
            <span className="font-medium text-slate-700">{f.factor.replace(/_/g, ' ')}</span>
            <span className="text-slate-600">
              {f.value}{' '}
              <span className="text-xs text-slate-400">({f.impact})</span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}
