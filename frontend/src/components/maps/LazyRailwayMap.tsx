import { lazy, Suspense, type ComponentProps } from 'react'
import type { RailwayMap } from './RailwayMap'

const RailwayMapLazy = lazy(() =>
  import('./RailwayMap').then((m) => ({ default: m.RailwayMap })),
)

export function LazyRailwayMap(props: ComponentProps<typeof RailwayMap>) {
  return (
    <Suspense
      fallback={
        <div
          className={`flex items-center justify-center rounded-lg border border-slate-200 bg-slate-50 ${props.heightClass ?? 'h-80'}`}
        >
          <p className="text-sm text-slate-500">Loading map…</p>
        </div>
      }
    >
      <RailwayMapLazy {...props} />
    </Suspense>
  )
}
