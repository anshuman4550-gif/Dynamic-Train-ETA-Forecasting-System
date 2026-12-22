import type { DemoEventType } from '../../types'

const EVENTS: { id: DemoEventType; label: string; description: string }[] = [
  { id: 'normal', label: 'Normal', description: 'Clear simulated disruptions' },
  { id: 'congestion', label: 'Add Congestion', description: 'DEMO: High congestion event' },
  { id: 'speed_restriction', label: 'Speed Restriction', description: 'DEMO: Temporary speed limit' },
  { id: 'unscheduled_stop', label: 'Unscheduled Stop', description: 'DEMO: Unplanned stoppage' },
  { id: 'clear_congestion', label: 'Clear Congestion', description: 'DEMO: Congestion cleared' },
]

interface EventSimulationPanelProps {
  onEvent: (event: DemoEventType) => void
  simulating: boolean
  onToggleSimulation: () => void
  onStartDemoScenario: () => void
  onStopSimulation: () => void
  connected: boolean
}

export function EventSimulationPanel({
  onEvent,
  simulating,
  onToggleSimulation,
  onStartDemoScenario,
  onStopSimulation,
  connected,
}: EventSimulationPanelProps) {
  return (
    <div className="rounded-lg border border-violet-200 bg-violet-50 p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-violet-900">DEMO Event Simulation</h3>
          <p className="text-xs text-violet-700">
            Simulated operational events for SIH demonstration — not live railway telemetry
          </p>
        </div>
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-semibold uppercase tracking-wide ${
            connected ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'
          }`}
        >
          {connected ? 'CONNECTED' : 'CONNECTING…'}
        </span>
      </div>
      <div className="flex flex-wrap gap-2">
        {EVENTS.map((ev) => (
          <button
            key={ev.id}
            type="button"
            title={ev.description}
            onClick={() => onEvent(ev.id)}
            className="rounded border border-violet-300 bg-white px-3 py-1.5 text-xs font-medium text-violet-900 hover:bg-violet-100"
          >
            {ev.label}
          </button>
        ))}
        <button
          type="button"
          onClick={onStartDemoScenario}
          className="rounded bg-violet-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-violet-800"
        >
          Start Auto-Sim
        </button>
        <button
          type="button"
          onClick={onToggleSimulation}
          className={`rounded px-3 py-1.5 text-xs font-medium ${simulating ? 'bg-amber-600 text-white' : 'bg-slate-700 text-white hover:bg-slate-800'}`}
        >
          {simulating ? 'Pause Movement Sim' : 'Start Movement Sim'}
        </button>
        {simulating && (
          <button
            type="button"
            onClick={onStopSimulation}
            className="rounded bg-red-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-red-700"
          >
            Stop All
          </button>
        )}
      </div>
    </div>
  )
}
