import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { listTrains as fetchTrainsApi, invalidateTrainsCache } from '../services/api'
import type { TrainSummary } from '../types'

interface TrainsContextValue {
  trains: TrainSummary[]
  loading: boolean
  error: string | null
  retry: () => void
}

const TrainsContext = createContext<TrainsContextValue | null>(null)

export function TrainsProvider({ children }: { children: ReactNode }) {
  const [trains, setTrains] = useState<TrainSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [fetchKey, setFetchKey] = useState(0)

  const retry = useCallback(() => {
    invalidateTrainsCache()
    setFetchKey((k) => k + 1)
  }, [])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError(null)

    fetchTrainsApi()
      .then((data) => {
        if (active) setTrains(data.trains)
      })
      .catch((e: Error) => {
        if (active) setError(e.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [fetchKey])

  const value = useMemo(
    () => ({ trains, loading, error, retry }),
    [trains, loading, error, retry],
  )

  return <TrainsContext.Provider value={value}>{children}</TrainsContext.Provider>
}

export function useTrainsContext() {
  const ctx = useContext(TrainsContext)
  if (!ctx) throw new Error('useTrainsContext must be used within TrainsProvider')
  return ctx
}
