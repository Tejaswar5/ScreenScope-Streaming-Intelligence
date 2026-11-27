import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Film, Search, LogIn, LogOut, UserRound, ChevronDown, Database, Settings, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { useAuth } from '../context/AuthContext'

// Keep the primary navigation deliberately small; secondary tools remain available in context.
const links = [
  { to: '/', label: 'Home', end: true },
  { to: '/discover', label: 'Discover' },
  { to: '/watchlist', label: 'My List' },
  { to: '/analytics', label: 'Analytics' },
  { to: '/ai-analyst', label: 'AI Analyst' },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const [accountOpen, setAccountOpen] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const title = links.find((item) => item.to === location.pathname)?.label || (location.pathname.startsWith('/title') ? 'Title details' : 'ScreenScope')

  return <div className="app-shell screenscope-shell">
    <header className="site-header">
      <div className="site-header-inner">
        <NavLink to="/" className="brand-wordmark" aria-label="ScreenScope home">
          <span className="brand-symbol"><Film size={19} strokeWidth={2.2}/></span>
          <span>Screen<span>Scope</span></span>
        </NavLink>
        <nav className="primary-nav" aria-label="Main navigation">
          {links.map(({ to, label, end }) => <NavLink key={to} to={to} end={end} className={({ isActive }) => `primary-nav-link ${isActive ? 'active' : ''}`}>{label}</NavLink>)}
        </nav>
        <div className="header-actions">
          <button className="header-icon" aria-label="Search titles" title="Search titles" onClick={() => navigate('/discover')}><Search size={19}/></button>
          <div className="account-wrap">
            <button className={`account-trigger ${accountOpen ? 'is-open' : ''}`} onClick={() => setAccountOpen((value) => !value)} aria-expanded={accountOpen} aria-label="Account menu">
              <span className="account-avatar"><UserRound size={16}/></span>
              <span className="account-name">{user?.display_name?.split(' ')[0] || 'Account'}</span>
              <ChevronDown size={14}/>
            </button>
            {accountOpen && <div className="account-menu">
              <div className="account-menu-user"><b>{user?.display_name || 'Guest explorer'}</b><small>{user?.email || 'Sign in to sync your list'}</small></div>
              <button onClick={() => { setAccountOpen(false); navigate('/recommendations') }}><Sparkles size={15}/> Recommendations</button>
              <button onClick={() => { setAccountOpen(false); navigate('/dataset') }}><Database size={15}/> Dataset Studio</button>
              <button onClick={() => { setAccountOpen(false); navigate('/settings') }}><Settings size={15}/> Settings</button>
              {user ? <button onClick={() => { logout(); setAccountOpen(false); navigate('/') }}><LogOut size={15}/> Sign out</button> : <button onClick={() => { setAccountOpen(false); navigate('/login') }}><LogIn size={15}/> Sign in</button>}
            </div>}
          </div>
        </div>
      </div>
      <div className="mobile-nav-scroll"><nav className="mobile-primary-nav" aria-label="Mobile navigation">
        {links.map(({ to, label, end }) => <NavLink key={to} to={to} end={end} className={({ isActive }) => `primary-nav-link ${isActive ? 'active' : ''}`}>{label}</NavLink>)}
      </nav></div>
    </header>
    <main className="main-area">
      <div className="page-wrap"><div className="sr-only" aria-live="polite">{title}</div><Outlet/></div>
      <footer className="footer screenscope-footer"><span>SCREENSCOPE</span><span>Independent catalog exploration · Dataset snapshot, not live availability data</span></footer>
    </main>
  </div>
}
