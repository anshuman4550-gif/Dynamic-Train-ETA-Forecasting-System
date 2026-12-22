import type {
  ContributingFactor,
  Forecast,
  ModelMetrics,
  PredictionRequest,
  RiskAssessment,
  TrainSummary,
} from '../types'
import { getApiBaseUrl } from '../config/env'

export { getWebSocketUrl } from '../config/env'

/** Default fetch timeout — Render free tier cold starts can take ~30s. */
export const API_FETCH_TIMEOUT_MS = 35_000

export class ApiError extends Error {
  readonly isWakingUp: boolean

  constructor(message: string, isWakingUp = false) {
    super(message)
    this.name = 'ApiError'
    this.isWakingUp = isWakingUp
  }
}

export function isWakingUpError(error: unknown): boolean {
  return error instanceof ApiError && error.isWakingUp
}

let trainsListPromise: Promise<{ trains: TrainSummary[]; count: number }> | null = null

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), API_FETCH_TIMEOUT_MS)

  try {
    const res = await fetch(`${getApiBaseUrl()}${path}`, {
      ...init,
      signal: controller.signal,
    })
    if (!res.ok) {
      let detail = `Request failed: ${res.status}`
      try {
        const body = (await res.json()) as { detail?: string }
        if (body.detail) detail = body.detail
      } catch {
        const text = await res.text()
        if (text) detail = text
      }
      const waking = res.status === 502 || res.status === 503 || res.status === 504
      throw new ApiError(
        waking
          ? 'Backend is starting up. Please wait a moment and try again.'
          : detail,
        waking,
      )
    }
    return res.json() as Promise<T>
  } catch (error) {
    if (error instanceof ApiError) throw error
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiError(
        'Backend is waking up — this can take up to a minute on the first request. Please retry.',
        true,
      )
    }
    if (error instanceof TypeError) {
      throw new ApiError(
        'Unable to reach the backend. It may be starting up — please retry in a moment.',
        true,
      )
    }
    throw error
  } finally {
    clearTimeout(timeoutId)
  }
}

export async function getHealth() {
  return fetchJson<{ status: string; model_loaded: boolean }>('/health')
}

export async function listTrains(options?: { force?: boolean }) {
  if (options?.force) {
    trainsListPromise = null
  }
  if (!trainsListPromise) {
    trainsListPromise = fetchJson<{ trains: TrainSummary[]; count: number }>('/api/v1/trains').catch(
      (err) => {
        trainsListPromise = null
        throw err
      },
    )
  }
  return trainsListPromise
}

export function invalidateTrainsCache() {
  trainsListPromise = null
}

export async function getTrain(trainId: number) {
  return fetchJson<import('../types').TrainDetail>(`/api/v1/trains/${trainId}`)
}

export async function getForecast(trainId: number) {
  return fetchJson<Forecast>(`/api/v1/trains/${trainId}/forecast`)
}

export async function getRisk(trainId: number) {
  return fetchJson<RiskAssessment>(`/api/v1/trains/${trainId}/risk`)
}

export async function predictEta(payload: PredictionRequest) {
  return fetchJson<Forecast & { eta_formula?: string; contributing_factors?: ContributingFactor[] }>(
    '/api/v1/predict',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
  )
}

export async function getModelMetrics() {
  return fetchJson<ModelMetrics>('/api/v1/model/metrics')
}

export async function loadStations(): Promise<import('../types').StationMeta[]> {
  const res = await fetch('/stations.json')
  if (!res.ok) throw new Error('Failed to load station metadata')
  return res.json()
}
