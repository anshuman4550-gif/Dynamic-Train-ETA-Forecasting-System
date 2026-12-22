import { NavLink } from 'react-router-dom'

export function Header() {
  return (
    <header className="border-b border-slate-200 bg-white px-6 py-4">
      <div className="mx-auto flex max-w-7xl items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">SIH26028 — Dynamic Train ETA</h1>
          <p className="text-xs text-slate-500">Indian Railways coaching train delay forecast</p>
        </div>
        <nav className="flex gap-2">
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              `rounded px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'}`
            }
          >
            Predict ETA
          </NavLink>
          <NavLink
            to="/passenger"
            className={({ isActive }) =>
              `rounded px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'}`
            }
          >
            Passenger
          </NavLink>
          <NavLink
            to="/control-room"
            className={({ isActive }) =>
              `rounded px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-slate-800 text-white' : 'text-slate-600 hover:bg-slate-100'}`
            }
          >
            Control Room
          </NavLink>
        </nav>
      </div>
    </header>
  )
}
