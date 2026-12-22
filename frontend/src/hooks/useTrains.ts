import { useCallback, useEffect, useState } from 'react'
import { getForecast, getRisk, getTrain } from '../services/api'
import type { Forecast, RiskAssessment, TrainDetail } from '../types'
import { useTrainsContext } from '../context/TrainsContext'

export function useTrains() {
  return useTrainsContext()
}

export function useTrainDetail(trainId: number | null) {
  const [detail, setDetail] = useState<TrainDetail | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!trainId) {
      setDetail(null)
      setError(null)
      setLoading(false)
      return
    }

    let active = true

    setLoading(true)
    setError(null)

    getTrain(trainId)
      .then((data) => {
        if (active) {
          setDetail(data)
        }
      })
      .catch((e: Error) => {
        if (active) {
          setError(e.message)
          setDetail(null)
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false)
        }
      })

    return () => {
      active = false
    }
  }, [trainId])

  return { detail, loading, error }
}

export function useForecastRisk(trainId: number | null, refreshKey = 0) {
  const [forecast, setForecast] = useState<Forecast | null>(null)
  const [risk, setRisk] = useState<RiskAssessment | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const refresh = useCallback(() => {
    if (!trainId) return
    setLoading(true)
    setError(null)
    Promise.all([getForecast(trainId), getRisk(trainId)])
      .then(([f, r]) => {
        setForecast(f)
        setRisk(r)
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [trainId])

  useEffect(() => {
    refresh()
  }, [refresh, refreshKey])

  return { forecast, risk, loading, error, refresh }
}
