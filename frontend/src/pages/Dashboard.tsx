import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api'
import './Dashboard.css'

interface Stats {
  total_streams: number
  total_clips: number
  total_imported: number
  total_uploaded: number
  storage_used_mb: number
}

interface Video {
  id: string
  original_filename: string
  platform: string
  status: string
  created_at: string
  file_size_bytes: number
}

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null)
  const [recentVideos, setRecentVideos] = useState<Video[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      api.get('/api/stats').catch(() => null),
      api.get('/api/videos').catch(() => null),
    ])
      .then(([statsRes, videosRes]) => {
        if (statsRes?.data) setStats(statsRes.data)
        else setStats({
          total_streams: 0,
          total_clips: 0,
          total_imported: 0,
          total_uploaded: 0,
          storage_used_mb: 0,
        })
        if (videosRes?.data) setRecentVideos(videosRes.data.slice(0, 5))
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="container"><p className="loading-text">Loading dashboard...</p></div>

  return (
    <div className="dashboard container">
      <div className="dashboard-header">
        <h2>Dashboard</h2>
        <Link to="/upload" className="btn btn-primary">Add Content</Link>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-value">{stats?.total_streams ?? 0}</div>
          <div className="stat-label">Total Streams</div>
          <div className="stat-sub">Uploaded: {stats?.total_uploaded ?? 0} | Imported: {stats?.total_imported ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats?.total_clips ?? 0}</div>
          <div className="stat-label">Clips Generated</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats?.storage_used_mb ?? 0} MB</div>
          <div className="stat-label">Storage Used</div>
        </div>
      </div>

      <div className="recent-section">
        <h3>Recent Content</h3>
        {recentVideos.length === 0 ? (
          <div className="empty-state">
            <p>No content yet. Upload a video or import a stream to get started.</p>
            <Link to="/upload" className="btn btn-secondary">Get Started</Link>
          </div>
        ) : (
          <div className="video-list">
            {recentVideos.map((video) => (
              <div key={video.id} className="video-item">
                <div className="video-icon">🎬</div>
                <div className="video-info">
                  <div className="video-name">{video.original_filename}</div>
                  <div className="video-meta">
                    <span className="video-platform">{video.platform}</span>
                    <span className={`video-status status-${video.status}`}>{video.status}</span>
                    <span className="video-date">
                      {new Date(video.created_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}