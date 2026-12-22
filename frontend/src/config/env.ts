/**
 * API / WebSocket URLs for deployment.
 *
 * Local dev: leave VITE_* unset — Vite proxy handles /api and /health.
 * Vercel/production: set VITE_API_BASE_URL to your Render/Railway backend URL.
 */
export function getApiBaseUrl(): string {
  return (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') ?? ''
}

export function isBackendConfigured(): boolean {
  if (!import.meta.env.PROD) return true
  return getApiBaseUrl().length > 0
}

export function getWebSocketUrl(): string {
  const explicit = import.meta.env.VITE_WS_URL as string | undefined
  if (explicit) return explicit

  const apiBase = getApiBaseUrl()
  if (apiBase) {
    const url = new URL(apiBase)
    url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
    url.pathname = '/api/v1/realtime'
    url.search = ''
    url.hash = ''
    return url.toString()
  }

  if (!import.meta.env.PROD) {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    return `${protocol}//${window.location.host}/api/v1/realtime`
  }

  return ''
}
