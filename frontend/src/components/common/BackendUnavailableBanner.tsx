import { isBackendConfigured, getApiBaseUrl } from '../../config/env'

export function BackendUnavailableBanner() {
  if (isBackendConfigured()) return null

  return (
    <div className="border-b border-red-200 bg-red-50 px-4 py-3 text-center text-sm text-red-900">
      <strong>Backend not configured.</strong> This Vercel site is frontend-only. Deploy the FastAPI
      backend (Render/Railway) and set{' '}
      <code className="rounded bg-white px-1">VITE_API_BASE_URL</code> in Vercel environment
      variables, then redeploy. See <code className="rounded bg-white px-1">docs/DEPLOY.md</code>.
      {getApiBaseUrl() && (
        <span className="mt-1 block text-xs">Current API base: {getApiBaseUrl()}</span>
      )}
    </div>
  )
}
