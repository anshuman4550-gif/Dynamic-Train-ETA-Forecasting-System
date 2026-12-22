import { useEffect, useMemo } from 'react'
import { MapContainer, Marker, Polyline, Popup, TileLayer, useMap } from 'react-leaflet'
import L from 'leaflet'
import type { StationMeta } from '../../types'
import 'leaflet/dist/leaflet.css'

import iconRetina from 'leaflet/dist/images/marker-icon-2x.png'
import icon from 'leaflet/dist/images/marker-icon.png'
import shadow from 'leaflet/dist/images/marker-shadow.png'

// eslint-disable-next-line @typescript-eslint/no-explicit-any
delete (L.Icon.Default.prototype as any)._getIconUrl
L.Icon.Default.mergeOptions({ iconRetinaUrl: iconRetina, iconUrl: icon, shadowUrl: shadow })

const trainIcon = new L.Icon({
  iconUrl: icon,
  iconRetinaUrl: iconRetina,
  shadowUrl: shadow,
  iconSize: [28, 44],
  iconAnchor: [14, 44],
})

const passedIcon = new L.Icon({
  iconUrl: icon,
  iconRetinaUrl: iconRetina,
  shadowUrl: shadow,
  iconSize: [18, 30],
  iconAnchor: [9, 30],
})

function FitRouteBounds({ boundsKey, positions }: { boundsKey: string; positions: [number, number][] }) {
  const map = useMap()
  useEffect(() => {
    if (positions.length === 0) return
    if (positions.length === 1) {
      map.setView(positions[0], 8)
      return
    }
    map.fitBounds(L.latLngBounds(positions), { padding: [40, 40], maxZoom: 9 })
  }, [map, boundsKey])
  return null
}

interface RailwayMapProps {
  stations: StationMeta[]
  routeCodes: string[]
  currentStation?: string
  trainPosition?: { lat: number; lng: number; label: string }
  trainMarkers?: { lat: number; lng: number; label: string; trainId: number }[]
  heightClass?: string
  mode?: 'route' | 'network'
}

export function RailwayMap({
  stations,
  routeCodes,
  currentStation,
  trainPosition,
  trainMarkers = [],
  heightClass = 'h-80',
  mode = 'route',
}: RailwayMapProps) {
  if (routeCodes.length === 0 || stations.length === 0) {
    return (
      <div className={`flex items-center justify-center rounded-lg border border-slate-200 bg-slate-50 ${heightClass}`}>
        <p className="text-sm text-slate-500">Route data unavailable</p>
      </div>
    )
  }

  const routeStations = useMemo(
    () =>
      routeCodes
        .map((code) => stations.find((s) => s.station_code === code))
        .filter(Boolean) as StationMeta[],
    [routeCodes, stations],
  )

  const currentIdx = currentStation
    ? routeStations.findIndex((s) => s.station_code === currentStation)
    : -1

  const positions = useMemo(
    () => routeStations.map((s) => [s.latitude, s.longitude] as [number, number]),
    [routeStations],
  )
  const boundsKey = useMemo(() => routeCodes.join('|'), [routeCodes])
  const center: [number, number] = trainPosition
    ? [trainPosition.lat, trainPosition.lng]
    : positions[0] ?? [23.5, 82.0]

  return (
    <div className={`overflow-hidden rounded-lg border border-slate-200 ${heightClass}`}>
      <MapContainer center={center} zoom={mode === 'network' ? 5 : 7} scrollWheelZoom className="h-full w-full">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitRouteBounds boundsKey={boundsKey} positions={positions} />
        {positions.length > 1 && (
          <Polyline positions={positions} color="#2563eb" weight={4} opacity={0.75} />
        )}
        {routeStations.map((s, idx) => {
          const isPassed = currentIdx >= 0 && idx < currentIdx
          const isCurrent = s.station_code === currentStation
          return (
            <Marker
              key={s.station_code}
              position={[s.latitude, s.longitude]}
              icon={isPassed ? passedIcon : trainIcon}
              opacity={isPassed ? 0.55 : 1}
            >
              <Popup>
                {s.station_code} — {s.station_name}
                {isCurrent && ' (current segment)'}
                {isPassed && ' (passed)'}
              </Popup>
            </Marker>
          )
        })}
        {trainPosition && (
          <Marker position={[trainPosition.lat, trainPosition.lng]} icon={trainIcon}>
            <Popup>{trainPosition.label}</Popup>
          </Marker>
        )}
        {trainMarkers.map((m) => (
          <Marker key={m.trainId} position={[m.lat, m.lng]} icon={trainIcon}>
            <Popup>{m.label}</Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  )
}
