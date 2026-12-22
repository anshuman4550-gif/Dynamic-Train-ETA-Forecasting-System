import { lazy, Suspense } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { RealtimeProvider } from './context/RealtimeContext'
import { TrainsProvider } from './context/TrainsContext'
import { DisclaimerBanner } from './components/layout/DisclaimerBanner'
import { BackendUnavailableBanner } from './components/common/BackendUnavailableBanner'
import { Header } from './components/layout/Header'
import { LoadingSpinner } from './components/common/LoadingSpinner'

const PredictView = lazy(() =>
  import('./pages/PredictView').then((m) => ({ default: m.PredictView })),
)
const PassengerView = lazy(() =>
  import('./pages/PassengerView').then((m) => ({ default: m.PassengerView })),
)
const ControlRoomView = lazy(() =>
  import('./pages/ControlRoomView').then((m) => ({ default: m.ControlRoomView })),
)

function PageFallback() {
  return <LoadingSpinner label="Loading page…" />
}

export default function App() {
  return (
    <BrowserRouter>
      <TrainsProvider>
        <RealtimeProvider>
          <DisclaimerBanner />
          <BackendUnavailableBanner />
          <Header />
          <main>
            <Suspense fallback={<PageFallback />}>
              <Routes>
                <Route path="/" element={<PredictView />} />
                <Route path="/passenger" element={<PassengerView />} />
                <Route path="/control-room" element={<ControlRoomView />} />
              </Routes>
            </Suspense>
          </main>
        </RealtimeProvider>
      </TrainsProvider>
    </BrowserRouter>
  )
}
