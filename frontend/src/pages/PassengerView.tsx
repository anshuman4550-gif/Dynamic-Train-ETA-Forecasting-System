import { useEffect, useMemo, useState } from 'react'
import { useRealtimeConnection, useRealtimeData } from '../context/RealtimeContext'
import { LazyDelayChart } from '../components/charts/LazyDelayChart'
import { ErrorAlert } from '../components/common/ErrorAlert'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { LazyRailwayMap } from '../components/maps/LazyRailwayMap'
import { PassengerHeader } from '../components/passenger/PassengerHeader'
import { UpcomingStationsTable } from '../components/passenger/UpcomingStationsTable'
import { useTrainDetail, useTrains } from '../hooks/useTrains'
import { loadStations } from '../services/api'
import type { StationMeta } from '../types'

export function PassengerView() {
  const { trains, loading, error, retry } = useTrains()
  const { status, statusMessage, passengerTrainId, setPassengerTrainId } = useRealtimeConnection()
  const { getTrainData } = useRealtimeData()
  const [trainId, setTrainId] = useState(passengerTrainId)
  const { detail, error: detailError } = useTrainDetail(trainId)
  const [stations, setStations] = useState<StationMeta[]>([])
  const [stationsError, setStationsError] = useState<string | null>(null)

  useEffect(() => {
    loadStations()
      .then(setStations)
      .catch((e: Error) => setStationsError(e.message))
  }, [])

  useEffect(() => {
    setPassengerTrainId(trainId)
  }, [trainId, setPassengerTrainId])

  const live = getTrainData(trainId)
  const update = live?.update
  const history = live?.history ?? []

  const trainName = trains.find((t) => t.train_id === trainId)?.train_name ?? '—'
  const routeCodes = detail?.route.map((r) => r.station_code) ?? []

  const stationNames = useMemo(() => {
    const map: Record<string, string> = {}
    detail?.route.forEach((r) => {
      map[r.station_code] = r.station_name
    })
    stations.forEach((s) => {
      map[s.station_code] = s.station_name
    })
    return map
  }, [detail, stations])

  const trainPos =
    update?.latitude != null && update.longitude != null
      ? { lat: update.latitude, lng: update.longitude, label: `${trainId} ${trainName}` }
      : undefined

  const connectionLabel =
    status === 'connected'
      ? 'Live ETA feed connected'
      : status === 'connecting'
        ? 'Connecting…'
        : statusMessage ?? 'Disconnected'

  if (loading) return <LoadingSpinner label="Loading trains…" />
  if (error) return <ErrorAlert message={error} onRetry={retry} />

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      <div className="flex flex-wrap items-end gap-4">
        <label className="text-sm">
          <span className="mb-1 block font-medium text-slate-700">Your train</span>
          <select
            value={trainId}
            onChange={(e) => setTrainId(Number(e.target.value))}
            className="rounded border border-slate-300 px-3 py-2 text-sm"
          >
            {trains.map((t) => (
              <option key={t.train_id} value={t.train_id}>
                {t.train_id} — {t.train_name}
              </option>
            ))}
          </select>
        </label>
      </div>

      {(status === 'error' || detailError || stationsError) && (
        <ErrorAlert message={statusMessage ?? detailError ?? stationsError ?? 'Connection error'} />
      )}

      <PassengerHeader
        trainId={trainId}
        trainName={trainName}
        update={update}
        stationNames={stationNames}
        connectionLabel={connectionLabel}
      />

      <div>
        <h2 className="mb-2 text-sm font-semibold text-slate-800">Upcoming stations</h2>
        <UpcomingStationsTable stations={update?.upcoming_stations ?? []} />
      </div>

      <div>
        <h2 className="mb-2 text-sm font-semibold text-slate-800">Route map</h2>
        <LazyRailwayMap
          stations={stations}
          routeCodes={routeCodes}
          currentStation={update?.current_station}
          trainPosition={trainPos}
          mode="route"
        />
      </div>

      <div>
        <h2 className="mb-2 text-sm font-semibold text-slate-800">Delay trend</h2>
        <LazyDelayChart data={history} />
      </div>
    </div>
  )
}
