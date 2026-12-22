import { useCallback, useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ErrorAlert } from '../components/common/ErrorAlert'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { EmptyState } from '../components/common/EmptyState'
import { ProjectDescription } from '../components/layout/ProjectDescription'
import { ContributingFactorsList } from '../components/predict/ContributingFactorsList'
import { ModelPerformanceSection } from '../components/predict/ModelPerformanceSection'
import { PredictionForm } from '../components/predict/PredictionForm'
import { PredictionResultCard } from '../components/predict/PredictionResultCard'
import { getHealth, getModelMetrics, getRisk, isWakingUpError, predictEta } from '../services/api'
import { useTrainDetail, useTrains } from '../hooks/useTrains'
import type { Forecast, ModelMetrics, PredictionRequest, RiskAssessment } from '../types'

const DEFAULT_INPUT: PredictionRequest = {
  train_id: 12301,
  current_station: 'PNBE',
  next_station: 'ARA',
  current_delay_minutes: 0,
  current_speed_kmph: 85,
  congestion_level: 'Low',
  weather_condition: 'Clear',
}

export function PredictView() {
  const { trains, loading: trainsLoading, error: trainsError, retry: retryTrains } = useTrains()
  const [inputs, setInputs] = useState<PredictionRequest>(DEFAULT_INPUT)
  const { detail, loading: detailLoading } = useTrainDetail(inputs.train_id)
  const [result, setResult] = useState<(Forecast & { eta_formula?: string }) | null>(null)
  const [risk, setRisk] = useState<RiskAssessment | null>(null)
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null)
  const [metricsLoading, setMetricsLoading] = useState(true)
  const [metricsError, setMetricsError] = useState<string | null>(null)
  const [predictLoading, setPredictLoading] = useState(false)
  const [predictError, setPredictError] = useState<string | null>(null)
  const [backendOk, setBackendOk] = useState<boolean | null>(null)
  const [compareData, setCompareData] = useState<{ label: string; delay: number }[]>([])

  useEffect(() => {
    getHealth()
      .then((h) => setBackendOk(h.status === 'ok' && h.model_loaded))
      .catch(() => setBackendOk(false))
  }, [])

  useEffect(() => {
    getModelMetrics()
      .then(setMetrics)
      .catch((e: Error) => setMetricsError(e.message))
      .finally(() => setMetricsLoading(false))
  }, [])

  useEffect(() => {
    if (!detail?.route || detail.route.length < 2) return
    setInputs((prev) => {
      if (prev.train_id !== detail.train_id) {
        return {
          ...prev,
          train_id: detail.train_id,
          current_station: detail.route[0].station_code,
          next_station: detail.route[1].station_code,
        }
      }
      return prev
    })
  }, [detail])

  const handlePredict = useCallback(async () => {
    setPredictLoading(true)
    setPredictError(null)
    try {
      const forecast = await predictEta(inputs)
      setResult(forecast)
      const riskResult = await getRisk(inputs.train_id)
      setRisk(riskResult)
      setCompareData((prev) => [
        ...prev.slice(-4),
        { label: new Date().toLocaleTimeString(), delay: forecast.predicted_delay_minutes },
      ])
    } catch (e) {
      const message = e instanceof Error ? e.message : 'Prediction failed'
      setPredictError(
        isWakingUpError(e)
          ? `${message} Use Retry once the service has finished starting.`
          : message,
      )
    } finally {
      setPredictLoading(false)
    }
  }, [inputs])

  if (trainsLoading) {
    return (
      <LoadingSpinner label="Loading application… (first request may take up to a minute if the backend is waking up)" />
    )
  }
  if (trainsError) {
    return <ErrorAlert message={trainsError} onRetry={retryTrains} />
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      <ProjectDescription />

      {backendOk === false && (
        <ErrorAlert message="Backend or ML model unavailable. Check that the API is running and reachable." />
      )}

      <PredictionForm
        trains={trains}
        detail={detail}
        values={inputs}
        onChange={setInputs}
        onSubmit={handlePredict}
        loading={predictLoading || detailLoading}
        disabled={backendOk === false}
      />

      {predictError && <ErrorAlert message={predictError} onRetry={handlePredict} />}

      {predictLoading ? (
        <LoadingSpinner label="Running ML prediction…" />
      ) : result ? (
        <>
          <PredictionResultCard result={result} risk={risk} />
          <ContributingFactorsList factors={result.contributing_factors ?? []} />
        </>
      ) : (
        <EmptyState
          title="No prediction yet"
          description="Set operational inputs above and click Predict ETA."
        />
      )}

      <ModelPerformanceSection metrics={metrics} loading={metricsLoading} error={metricsError} />

      {compareData.length > 0 && (
        <section className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-800">Session Predictions</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={compareData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="label" tick={{ fontSize: 10 }} />
              <YAxis unit=" min" tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="delay" name="Predicted delay (min)" fill="#2563eb" />
            </BarChart>
          </ResponsiveContainer>
        </section>
      )}
    </div>
  )
}
