import { memo, useCallback, useEffect, useMemo, useState } from 'react'
import { useRealtimeConnection, useRealtimeData } from '../context/RealtimeContext'
import { getModelMetrics, loadStations } from '../services/api'
import { useTrains } from '../hooks/useTrains'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { ErrorAlert } from '../components/common/ErrorAlert'
import { EventSimulationPanel } from '../components/demo/EventSimulationPanel'
import { EventLogPanel, ModelInfoPanel } from '../components/control-room/ControlRoomExtras'
import { LazyRailwayMap } from '../components/maps/LazyRailwayMap'
import { LazyDelayChart } from '../components/charts/LazyDelayChart'
import { StationForecastList, TrainStatusGrid } from '../components/control-room/ControlRoomPanels'
import type { ModelMetrics, StationMeta, TrainSnapshot, TrainSummary } from '../types'

const ControlRoomHeader = memo(function ControlRoomHeader({
  trainCount,
  activeTrainId,
  status,
}: {
  trainCount: number
  activeTrainId: number
  status: string
}) {
  return (
    <div className="rounded-lg border border-slate-700 bg-slate-900 p-4 text-slate-100">
      <h2 className="text-lg font-semibold">Railway Control Room</h2>
      <p className="text-sm text-slate-400">
        Fleet overview — {trainCount} trains · active demo train {activeTrainId} ·{' '}
        <span className={status === 'connected' ? 'text-emerald-400' : 'text-amber-400'}>
          {status === 'connected' ? 'CONNECTED' : status.toUpperCase()}
        </span>
      </p>
    </div>
  )
})

const FleetLivePanel = memo(function FleetLivePanel({
  trains,
  activeTrainId,
  onSelectTrain,
}: {
  trains: TrainSummary[]
  activeTrainId: number
  onSelectTrain: (id: number) => void
}) {
  const { getTrainData, trainData, eventLog } = useRealtimeData()

  const snapshots: TrainSnapshot[] = useMemo(
    () =>
      trains.map((train) => {
        const live = getTrainData(train.train_id)
        return {
          train,
          etaUpdate: live?.update,
          forecast: live?.update
            ? {
                train_id: live.update.train_id,
                current_station: live.update.current_station,
                next_station: live.update.next_station,
                predicted_eta_minutes_from_now: live.update.predicted_eta_minutes_from_now,
                predicted_delay_minutes: live.update.predicted_delay_minutes,
                delay_trend: live.update.delay_trend,
                model_version: live.update.model_version,
                current_delay_minutes: live.update.current_delay_minutes,
                congestion_level: live.update.congestion_level,
              }
            : undefined,
          risk: live?.update
            ? {
                train_id: live.update.train_id,
                risk_level: live.update.risk_level,
                delay_trend: live.update.delay_trend,
                summary: '',
                congestion_level: live.update.congestion_level,
                predicted_delay_minutes: live.update.predicted_delay_minutes,
                current_delay_minutes: live.update.current_delay_minutes,
              }
            : undefined,
        }
      }),
    [trains, trainData, getTrainData],
  )

  const activeLive = getTrainData(activeTrainId)
  const history = activeLive?.history ?? []
  const upcoming = activeLive?.update?.upcoming_stations ?? []

  return (
    <>
      <TrainStatusGrid snapshots={snapshots} activeTrainId={activeTrainId} onSelect={onSelectTrain} />
      <div className="grid gap-6 lg:grid-cols-2">
        <LazyDelayChart
          data={history}
          title={`Train ${activeTrainId} — current vs predicted delay`}
        />
        <StationForecastList upcoming={upcoming} />
      </div>
      <EventLogPanel entries={eventLog.map((e) => ({ time: e.time, message: e.message }))} />
    </>
  )
})

export function ControlRoomView() {
  const { trains, loading, error, retry } = useTrains()
  const {
    status,
    activeTrainId,
    setActiveTrainId,
    simulating,
    applyDemoEvent,
    toggleSimulation,
    startDemoScenario,
    stopSimulation,
  } = useRealtimeConnection()

  const [stations, setStations] = useState<StationMeta[]>([])
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null)
  const [stationsError, setStationsError] = useState<string | null>(null)
  const [metricsLoading, setMetricsLoading] = useState(true)
  const [metricsError, setMetricsError] = useState<string | null>(null)

  const loadStationsData = useCallback(() => {
    setStationsError(null)
    loadStations()
      .then(setStations)
      .catch(() => setStationsError('Unable to load station map data.'))
  }, [])

  const loadMetricsData = useCallback(() => {
    setMetricsLoading(true)
    setMetricsError(null)
    getModelMetrics()
      .then(setMetrics)
      .catch(() => setMetricsError('Unable to load model evaluation metrics.'))
      .finally(() => setMetricsLoading(false))
  }, [])

  useEffect(() => {
    loadStationsData()
    loadMetricsData()
  }, [loadStationsData, loadMetricsData])

  const { getTrainData, trainData } = useRealtimeData()

  const allRouteCodes = useMemo(() => {
    const codes = new Set<string>()
    trains.forEach((train) => {
      const live = getTrainData(train.train_id)
      live?.update?.upcoming_stations.forEach((u) => codes.add(u.station_code))
    })
    return Array.from(codes)
  }, [trains, trainData, getTrainData])

  const trainMarkers = useMemo(
    () =>
      trains
        .map((train) => {
          const etaUpdate = getTrainData(train.train_id)?.update
          if (!etaUpdate?.latitude || !etaUpdate.longitude) {
            const st = stations.find((s) => s.station_code === etaUpdate?.current_station)
            if (!st) return null
            return {
              trainId: train.train_id,
              lat: st.latitude,
              lng: st.longitude,
              label: `${train.train_id} ${train.train_name}`,
            }
          }
          return {
            trainId: train.train_id,
            lat: etaUpdate.latitude,
            lng: etaUpdate.longitude,
            label: `${train.train_id} ${train.train_name}`,
          }
        })
        .filter(Boolean) as { trainId: number; lat: number; lng: number; label: string }[],
    [trains, stations, trainData, getTrainData],
  )

  const activeLive = getTrainData(activeTrainId)
  const activePos =
    activeLive?.update?.latitude != null && activeLive.update.longitude != null
      ? {
          lat: activeLive.update.latitude,
          lng: activeLive.update.longitude,
          label: `Active ${activeTrainId}`,
        }
      : undefined

  if (loading) return <LoadingSpinner label="Loading control room…" />
  if (error) return <ErrorAlert message={error} onRetry={retry} />

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-6">
      {(stationsError || metricsError) && (
        <div className="space-y-3">
          {stationsError && (
            <ErrorAlert message={stationsError} onRetry={loadStationsData} />
          )}
          {metricsError && (
            <ErrorAlert message={metricsError} onRetry={loadMetricsData} />
          )}
        </div>
      )}

      <ControlRoomHeader trainCount={trains.length} activeTrainId={activeTrainId} status={status} />

      <FleetLivePanel trains={trains} activeTrainId={activeTrainId} onSelectTrain={setActiveTrainId} />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <h3 className="mb-2 text-sm font-semibold">Network Map</h3>
          <LazyRailwayMap
            stations={stations}
            routeCodes={allRouteCodes.length ? allRouteCodes : ['PNBE', 'ARA', 'BXR']}
            trainPosition={activePos}
            trainMarkers={trainMarkers}
            heightClass="h-96"
            mode="network"
          />
        </div>
        <div className="space-y-4">
          <ModelInfoPanel
            metrics={metrics}
            metricsLoading={metricsLoading}
            metricsError={metricsError}
            onRetryMetrics={loadMetricsData}
          />
        </div>
      </div>

      <EventSimulationPanel
        connected={status === 'connected'}
        simulating={simulating}
        onToggleSimulation={toggleSimulation}
        onStartDemoScenario={startDemoScenario}
        onStopSimulation={stopSimulation}
        onEvent={applyDemoEvent}
      />
    </div>
  )
}
