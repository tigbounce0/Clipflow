// Shared types used by both frontend and backend.
// Keep in sync with backend's shared/types.py

export type Platform = 'tiktok' | 'instagram' | 'facebook'

export type ClipStatus = 'queued' | 'processing' | 'ready' | 'failed'

export interface Clip {
  id: string
  title: string
  duration: string
  platform: Platform
  created_at: string
  status: ClipStatus
  download_url?: string
}

export interface Stats {
  total_streams: number
  total_clips: number
  clips_this_month: number
  storage_used_mb: number
}
