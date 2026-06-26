import { Outlet, Link, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import './Layout.css'

const navItems = [
  { path: '/', label: 'Home' },
  { path: '/dashboard', label: 'Dashboard' },
  { path: '/upload', label: 'Upload' },
  { path: '/clips', label: 'Clips' },
  { path: '/pricing', label: 'Pricing' },
]

export default function Layout() {
  const location = useLocation()
  const { user, loading, logout } = useAuth()

  return (
    <div className="layout">
      <header className="header">
        <div className="container header-inner">
          <Link to="/" className="logo">
            <span className="logo-icon">✦</span>
            <span className="logo-text">Cliplynne</span>
          </Link>
          <nav className="nav">
            {navItems.map((item) => (
              <Link
                key={item.path}
                to={item.path}
                className={`nav-link ${location.pathname === item.path ? 'active' : ''}`}
              >
                {item.label}
              </Link>
            ))}
            {!loading && (
              user ? (
                <div className="nav-user">
                  <span className="nav-user-name">{user.display_name || user.email}</span>
                  <span className="nav-tier">{user.subscription_tier}</span>
                  <button onClick={logout} className="nav-link logout-btn">Logout</button>
                </div>
              ) : (
                <Link to="/login" className="nav-link">Sign In</Link>
              )
            )}
          </nav>
        </div>
      </header>
      <main className="main">
        <Outlet />
      </main>
      <footer className="footer">
        <div className="container">
          <p>&copy; {new Date().getFullYear()} Cliplynne. AI-powered clipping for creators.</p>
        </div>
      </footer>
    </div>
  )
}