export function ProjectDescription() {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="text-base font-semibold text-slate-900">Dynamic Train ETA Prediction</h2>
      <p className="mt-2 text-sm leading-relaxed text-slate-600">
        This system predicts coaching train delay and expected time of arrival (ETA) using an
        XGBoost model trained on synthetic Indian Railways journey records. The model forecasts{' '}
        <strong>future delay in minutes</strong>; ETA is computed as{' '}
        <strong>remaining scheduled minutes + predicted delay</strong>.
      </p>
      <p className="mt-2 text-xs text-amber-800">
        Demo data only — not official Indian Railways live operational feed.
      </p>
    </section>
  )
}
