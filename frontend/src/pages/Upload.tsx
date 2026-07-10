import { useState, useEffect } from 'react'
import api from '../api'
import './Upload.css'

const CHUNK_SIZE = 5 * 1024 * 1024  // 5MB
const CHUNKED_THRESHOLD = 20 * 1024 * 1024  // 20MB

interface Platform {
  name: string
  slug: string
  status: string
  description: string
}

interface ChunkUploadState {
  uploadId: string
  totalChunks: number
  completedChunks: number
  filename: string
  platform: string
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

  // Chunked upload state
  const [chunkState, setChunkState] = useState<ChunkUploadState | null>(null)
  const [progressPercent, setProgressPercent] = useState(0)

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

  const uploadChunked = async (uploadFile: File, platform: string) => {
    const totalChunks = Math.ceil(uploadFile.size / CHUNK_SIZE)

    // Step 1: Initialize
    setMessage('🔄 Initializing chunked upload...')
    const initRes = await api.post('/api/upload/init', {
      filename: uploadFile.name,
      file_size: uploadFile.size,
      total_chunks: totalChunks,
      platform: platform,
    })

    const { upload_id } = initRes.data
    setChunkState({
      uploadId: upload_id,
      totalChunks,
      completedChunks: 0,
      filename: uploadFile.name,
      platform,
    })
    setProgressPercent(0)

    // Step 2: Upload each chunk
    for (let i = 0; i < totalChunks; i++) {
      const start = i * CHUNK_SIZE
      const end = Math.min(start + CHUNK_SIZE, uploadFile.size)
      const blob = uploadFile.slice(start, end)

      const formData = new FormData()
      formData.append('file', blob, `chunk_${i}`)

      await api.post(`/api/upload/${upload_id}/chunk?chunk_index=${i}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000,
      })

      const completed = i + 1
      setChunkState(prev => prev ? { ...prev, completedChunks: completed } : null)
      setProgressPercent(Math.round((completed / totalChunks) * 100))
    }

    // Step 3: Complete
    setMessage('🔄 Reassembling file...')
    const completeRes = await api.post(`/api/upload/${upload_id}/complete?platform=${platform}`)

    setMessage(`✅ Upload successful! Video ID: ${completeRes.data.id}. Status: ${completeRes.data.status}`)
    setFile(null)
    setChunkState(null)
    setProgressPercent(100)
  }

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return

    setUploading(true)
    setMessage('')

    try {
      // For small files, use direct upload
      if (file.size < CHUNKED_THRESHOLD) {
        const formData = new FormData()
        formData.append('file', file)
        formData.append('platform', selectedPlatform)

        const res = await api.post('/api/upload', formData, {
          timeout: 300000,
        })
        setMessage(`✅ Upload successful! Video ID: ${res.data.id}. Status: ${res.data.status}`)
        setFile(null)
      } else {
        // For large files, use chunked upload
        await uploadChunked(file, selectedPlatform)
      }
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || 'Upload failed. Check connection.'
      setMessage(`❌ ${detail}`)
      setChunkState(null)
      setProgressPercent(0)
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

  const formatSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
    return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`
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
                disabled={uploading}
              />
              {!file && <p className="drop-hint">Click to browse or drop a video file</p>}
            </div>
          </div>

          {file && (
            <div className="file-info">
              <span>{file.name}</span>
              <span>{formatSize(file.size)}</span>
            </div>
          )}

          {file && file.size >= CHUNKED_THRESHOLD && (
            <div className="chunk-notice">
              📦 Large file ({formatSize(file.size)}) — will be uploaded in chunks of {formatSize(CHUNK_SIZE)}
            </div>
          )}

          {/* Progress bar for chunked uploads */}
          {chunkState && (
            <div className="chunk-progress">
              <div className="progress-bar-container">
                <div
                  className="progress-bar-fill"
                  style={{ width: `${progressPercent}%` }}
                />
              </div>
              <div className="progress-info">
                <span>Uploading chunks...</span>
                <span>{chunkState.completedChunks} / {chunkState.totalChunks} chunks ({progressPercent}%)</span>
              </div>
            </div>
          )}

          <button type="submit" disabled={!file || uploading} className="btn btn-primary">
            {uploading ? 'Uploading...' : file && file.size >= CHUNKED_THRESHOLD ? 'Upload (Chunked)' : 'Upload & Analyze'}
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