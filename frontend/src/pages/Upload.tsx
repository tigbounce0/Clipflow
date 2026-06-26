import { useState, useEffect } from 'react'
import api from '../api'
import './Upload.css'

interface Platform {
  name: string
  slug: string
  status: string
  description: string
}

export default function Upload() {
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState('')
  const [platforms, setPlatforms] = useState<Platform[]>([])
  const [selectedPlatform, setSelectedPlatform] = useState('tiktok')
  const [importUrl, setImportUrl] = useState('')
  const [importing, setImporting] = useState(false)
  const [activeTab, setActiveTab] = useState<'upload' | 'import'>('upload')

  useEffect(() => {
    api.get('/api/platforms')
      .then(res => setPlatforms(res.data.platforms))
      .catch(() => {
        setPlatforms([
          { name: 'TikTok', slug: 'tiktok', status: 'stub', description: 'Import TikTok live streams' },
          { name: 'Instagram', slug: 'instagram', status: 'stub', description: 'Import Instagram Live streams' },
          { name: 'Facebook', slug: 'facebook', status: 'stub', description: 'Import Facebook Live streams' },
        ])
      })
  }, [])

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return

    setUploading(true)
    setMessage('')

    const formData = new FormData()
    formData.append('file', file)
    formData.append('platform', selectedPlatform)

    try {
      const res = await api.post('/api/upload', formData)
      setMessage(`✅ Upload successful! Video ID: ${res.data.id}. Status: ${res.data.status}`)
      setFile(null)
    } catch (err: any) {
      const detail = err?.response?.data?.detail || 'Upload failed. Check connection.'
      setMessage(`❌ ${detail}`)
    } finally {
      setUploading(false)
    }
  }

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!importUrl.trim()) return

    setImporting(true)
    setMessage('')

    try {
      const res = await api.post('/api/import', {
        platform: selectedPlatform,
        source_url: importUrl,
      })
      setMessage(`✅ Stream imported! ID: ${res.data.id}. Status: ${res.data.status}`)
      setImportUrl('')
    } catch (err: any) {
      const detail = err?.response?.data?.detail || 'Import failed.'
      setMessage(`❌ ${detail}`)
    } finally {
      setImporting(false)
    }
  }

  return (
    <div className="upload container">
      <h2>Add Content to Cliplynne</h2>
      <p className="upload-subtitle">
        Upload a recorded stream or paste a live stream URL to import.
      </p>

      <div className="tab-bar">
        <button
          className={`tab ${activeTab === 'upload' ? 'active' : ''}`}
          onClick={() => setActiveTab('upload')}
        >
          📁 Upload File
        </button>
        <button
          className={`tab ${activeTab === 'import' ? 'active' : ''}`}
          onClick={() => setActiveTab('import')}
        >
          🔗 Import from URL
        </button>
      </div>

      {activeTab === 'upload' ? (
        <form className="upload-form" onSubmit={handleUpload}>
          <div className="form-group">
            <label>Platform</label>
            <div className="platform-selector">
              {platforms.map(p => (
                <button
                  key={p.slug}
                  type="button"
                  className={`platform-btn ${selectedPlatform === p.slug ? 'active' : ''}`}
                  onClick={() => setSelectedPlatform(p.slug)}
                >
                  {p.name}
                </button>
              ))}
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="file">Video File</label>
            <div className="drop-zone">
              <input
                id="file"
                type="file"
                accept="video/mp4,video/quicktime,video/webm,video/x-msvideo"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
              {!file && <p className="drop-hint">Click to browse or drop a video file</p>}
            </div>
          </div>

          {file && (
            <div className="file-info">
              <span>{file.name}</span>
              <span>{(file.size / (1024 * 1024)).toFixed(1)} MB</span>
            </div>
          )}

          <button type="submit" disabled={!file || uploading} className="btn btn-primary">
            {uploading ? 'Uploading...' : 'Upload & Analyze'}
          </button>

          {message && <p className="upload-message">{message}</p>}
        </form>
      ) : (
        <form className="upload-form" onSubmit={handleImport}>
          <div className="form-group">
            <label>Platform</label>
            <div className="platform-selector">
              {platforms.map(p => (
                <button
                  key={p.slug}
                  type="button"
                  className={`platform-btn ${selectedPlatform === p.slug ? 'active' : ''}`}
                  onClick={() => setSelectedPlatform(p.slug)}
                >
                  {p.name}
                </button>
              ))}
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="importUrl">Live Stream URL</label>
            <input
              id="importUrl"
              type="url"
              placeholder="https://tiktok.com/@username/live/..."
              value={importUrl}
              onChange={(e) => setImportUrl(e.target.value)}
            />
          </div>

          <button type="submit" disabled={!importUrl.trim() || importing} className="btn btn-primary">
            {importing ? 'Importing...' : 'Import Stream'}
          </button>

          {message && <p className="upload-message">{message}</p>}
        </form>
      )}
    </div>
  )
}