import { useEffect, useState } from 'react'
import api from '../api'
import './Clips.css'

interface Clip {
  id: string
  title: string
  duration: string
  platform: string
  created_at: string
  status: 'ready' | 'processing' | 'failed'
}

export default function Clips() {
  const [clips, setClips] = useState<Clip[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/api/clips')
      .then(res => setClips(res.data))
      .catch(() => {
        // Demo data
        setClips([
          { id: 'clip-1', title: 'Epic Reaction Highlights', duration: '0:45', platform: 'tiktok', created_at: '2026-06-22', status: 'ready' },
          { id: 'clip-2', title: 'Best Q&A Moments', duration: '1:20', platform: 'instagram', created_at: '2026-06-21', status: 'ready' },
          { id: 'clip-3', title: 'Stream Intro - Reel Cut', duration: '0:30', platform: 'facebook', created_at: '2026-06-20', status: 'processing' },
        ])
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="container"><p>Loading clips...</p></div>

  return (
    <div className="clips container">
      <div className="clips-header">
        <h2>Your Clips</h2>
        <button className="btn btn-primary" disabled>Generate New (Coming Soon)</button>
      </div>

      {clips.length === 0 ? (
        <div className="empty-state">
          <p>No clips yet. Upload a stream to get started.</p>
        </div>
      ) : (
        <div className="clips-grid">
          {clips.map((clip) => (
            <div key={clip.id} className="clip-card">
              <div className="clip-thumbnail">
                <div className="clip-duration">{clip.duration}</div>
                <div className={`clip-status status-${clip.status}`}>
                  {clip.status === 'ready' ? 'Ready' : clip.status === 'processing' ? 'Processing' : 'Failed'}
                </div>
              </div>
              <div className="clip-info">
                <h4>{clip.title}</h4>
                <div className="clip-meta">
                  <span className="clip-platform">{clip.platform}</span>
                  <span className="clip-date">{clip.created_at}</span>
                </div>
              </div>
              <div className="clip-actions">
                <button className="btn btn-small" disabled={clip.status !== 'ready'}>Export</button>
                <button className="btn btn-small" disabled={clip.status !== 'ready'}>Edit</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}