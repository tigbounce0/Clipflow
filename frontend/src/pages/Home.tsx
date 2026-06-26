import { Link } from 'react-router-dom'
import './Home.css'

export default function Home() {
  return (
    <div className="home">
      <section className="hero">
        <div className="container">
          <h1>Turn live streams into viral clips — automatically.</h1>
          <p className="hero-subtitle">
            Cliplynne uses AI to find the best moments from your TikTok, Instagram, and Facebook live streams
            and generates platform-ready short clips. No editing required.
          </p>
          <div className="hero-actions">
            <Link to="/upload" className="btn btn-primary">Get Started</Link>
            <Link to="/dashboard" className="btn btn-secondary">View Dashboard</Link>
          </div>
        </div>
      </section>

      <section className="features">
        <div className="container">
          <h2>How it works</h2>
          <div className="feature-grid">
            <div className="feature-card">
              <div className="feature-icon">📡</div>
              <h3>Connect Live Streams</h3>
              <p>Link your TikTok, Instagram, or Facebook account. We'll ingest your live streams automatically.</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">🤖</div>
              <h3>AI Analysis</h3>
              <p>Our AI analyzes your stream for the most engaging moments — highlights, key reactions, and peak action.</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">✂️</div>
              <h3>Auto-Clip & Export</h3>
              <p>Clips are generated with smart cropping, auto-captions, and optimal timing for Reels, Stories, and feed posts.</p>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}