import { lazy, Suspense, type ComponentProps } from 'react'
import type { DelayChart } from './DelayChart'

const DelayChartLazy = lazy(() =>
  import('./DelayChart').then((m) => ({ default: m.DelayChart })),
)

export function LazyDelayChart(props: ComponentProps<typeof DelayChart>) {
  return (
    <Suspense
      fallback={
        <div className="flex h-64 items-center justify-center rounded-lg border border-slate-200 bg-white text-sm text-slate-500">
          Loading chart…
        </div>
      }
    >
      <DelayChartLazy {...props} />
    </Suspense>
  )
}
