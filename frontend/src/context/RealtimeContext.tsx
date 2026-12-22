import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react'
import {
  applyDemoEventToState,
  RealtimeClient,
  type ConnectionStatus,
} from '../services/websocket'
import type { DemoEventType, EtaUpdate } from '../types'

interface TrainLiveData {
  update: EtaUpdate
  history: { time: string; actual: number; predicted: number; event?: string }[]
}

interface EventLogEntry {
  time: string
  trainId: number
  event: string
  message: string
}

interface RealtimeConnectionValue {
  status: ConnectionStatus
  statusMessage: string | null
  activeTrainId: number
  setActiveTrainId: (id: number) => void
  passengerTrainId: number
  setPassengerTrainId: (id: number) => void
  simulating: boolean
  applyDemoEvent: (event: DemoEventType) => void
  toggleSimulation: () => void
  startDemoScenario: () => void
  stopSimulation: () => void
}

interface RealtimeDataValue {
  getTrainData: (trainId: number) => TrainLiveData | undefined
  trainData: Record<number, TrainLiveData>
  eventLog: EventLogEntry[]
}

const RealtimeConnectionContext = createContext<RealtimeConnectionValue | null>(null)
const RealtimeDataContext = createContext<RealtimeDataValue | null>(null)

export function RealtimeProvider({ children }: { children: ReactNode }) {
  const clientRef = useRef<RealtimeClient | null>(null)
  const [status, setStatus] = useState<ConnectionStatus>('connecting')
  const [statusMessage, setStatusMessage] = useState<string | null>(null)
  const [activeTrainId, setActiveTrainId] = useState(12301)
  const [passengerTrainId, setPassengerTrainId] = useState(12301)
  const passengerTrainIdRef = useRef(passengerTrainId)
  const activeTrainIdRef = useRef(activeTrainId)
  passengerTrainIdRef.current = passengerTrainId
  activeTrainIdRef.current = activeTrainId
  const [trainData, setTrainData] = useState<Record<number, TrainLiveData>>({})
  const [eventLog, setEventLog] = useState<EventLogEntry[]>([])
  const [simulating, setSimulating] = useState(false)
  const stateRef = useRef<Record<number, EtaUpdate['state']>>({})

  useEffect(() => {
    const client = new RealtimeClient()
    clientRef.current = client

    const unsubscribe = client.addListener((event) => {
      if (event.type === 'connection') {
        setStatus(event.status ?? 'disconnected')
        if (event.status === 'connected') {
          setStatusMessage(null)
          client.subscribe(passengerTrainIdRef.current)
          client.subscribe(activeTrainIdRef.current)
          client.subscribeFleet()
        }
        if (event.status === 'disconnected') setStatusMessage('Reconnecting…')
        return
      }

      if (event.type === 'error') {
        setStatus('error')
        setStatusMessage(event.message ?? 'WebSocket error')
        return
      }

      if (event.type === 'eta_update' && event.update) {
        const update = event.update
        stateRef.current[update.train_id] = update.state
        setStatus('connected')
        setStatusMessage(null)
        setTrainData((prev) => {
          const existing = prev[update.train_id]
          const history = [
            ...(existing?.history ?? []),
            {
              time: new Date(update.timestamp).toLocaleTimeString(),
              actual: update.current_delay_minutes,
              predicted: update.predicted_delay_minutes,
              event: update.event_type,
            },
          ].slice(-40)
          return { ...prev, [update.train_id]: { update, history } }
        })

        if (update.event_type && update.event_type !== 'NORMAL') {
          setEventLog((prev) =>
            [
              {
                time: new Date(update.timestamp).toLocaleTimeString(),
                trainId: update.train_id,
                event: update.event_type ?? 'EVENT',
                message: `DEMO/SIMULATED: ${(update.event_type ?? '').replace(/_/g, ' ')} — delay ${update.current_delay_minutes.toFixed(0)} min → predicted ${update.predicted_delay_minutes.toFixed(0)} min`,
              },
              ...prev,
            ].slice(0, 30),
          )
        }
      }
    })

    client.connect()

    return () => {
      unsubscribe()
      client.disconnect()
      clientRef.current = null
    }
  }, [])

  useEffect(() => {
    clientRef.current?.subscribe(passengerTrainId)
  }, [passengerTrainId])

  useEffect(() => {
    clientRef.current?.subscribe(activeTrainId)
  }, [activeTrainId])

  const getTrainData = useCallback((trainId: number) => trainData[trainId], [trainData])

  const applyDemoEvent = useCallback(
    (event: DemoEventType) => {
      const current = stateRef.current[activeTrainId]
      if (!current) {
        setStatusMessage('Waiting for train state from backend…')
        return
      }
      const updated = applyDemoEventToState(current, activeTrainId, event)
      clientRef.current?.sendStateUpdate(updated)
    },
    [activeTrainId],
  )

  const toggleSimulation = useCallback(() => {
    if (!clientRef.current) return
    if (simulating) {
      clientRef.current.stopSimulation()
      setSimulating(false)
    } else {
      clientRef.current.startSimulation(activeTrainId, 5)
      setSimulating(true)
    }
  }, [activeTrainId, simulating])

  const startDemoScenario = useCallback(() => {
    clientRef.current?.startDemoScenario(activeTrainId)
    setSimulating(true)
    setEventLog((prev) =>
      [
        {
          time: new Date().toLocaleTimeString(),
          trainId: activeTrainId,
          event: 'DEMO_SCENARIO',
          message:
            'DEMO/SIMULATED: Starting scripted scenario (Normal → Congestion → Restriction → Stop → Clear)',
        },
        ...prev,
      ].slice(0, 30),
    )
  }, [activeTrainId])

  const stopSimulation = useCallback(() => {
    clientRef.current?.stopSimulation()
    setSimulating(false)
  }, [])

  const connectionValue = useMemo(
    () => ({
      status,
      statusMessage,
      activeTrainId,
      setActiveTrainId,
      passengerTrainId,
      setPassengerTrainId,
      simulating,
      applyDemoEvent,
      toggleSimulation,
      startDemoScenario,
      stopSimulation,
    }),
    [
      status,
      statusMessage,
      activeTrainId,
      passengerTrainId,
      simulating,
      applyDemoEvent,
      toggleSimulation,
      startDemoScenario,
      stopSimulation,
    ],
  )

  const dataValue = useMemo(
    () => ({
      getTrainData,
      trainData,
      eventLog,
    }),
    [getTrainData, trainData, eventLog],
  )

  return (
    <RealtimeConnectionContext.Provider value={connectionValue}>
      <RealtimeDataContext.Provider value={dataValue}>{children}</RealtimeDataContext.Provider>
    </RealtimeConnectionContext.Provider>
  )
}

export function useRealtimeConnection() {
  const ctx = useContext(RealtimeConnectionContext)
  if (!ctx) throw new Error('useRealtimeConnection must be used within RealtimeProvider')
  return ctx
}

export function useRealtimeData() {
  const ctx = useContext(RealtimeDataContext)
  if (!ctx) throw new Error('useRealtimeData must be used within RealtimeProvider')
  return ctx
}

/** Combined hook — prefer useRealtimeConnection / useRealtimeData when possible. */
export function useRealtime() {
  return { ...useRealtimeConnection(), ...useRealtimeData() }
}
