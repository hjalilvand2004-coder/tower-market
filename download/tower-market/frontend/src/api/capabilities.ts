/** قابلیت‌های مؤثر کاربر — کارت‌ها و مسیرها از وضعیت مؤثر بک‌اند تغذیه می‌شوند (v1.16) */
import { api } from './client'

export interface FeatureOp {
  key: string
  title: string
  status: string
  status_fa: string
  allowed: boolean
  reason: string | null
}

export interface FeatureBlock {
  key: string
  title: string
  description: string
  ops: FeatureOp[]
}

export interface Capabilities {
  market_id: number
  role: string
  features: FeatureBlock[]
  templates: { key: string; title: string }[]
}

export async function fetchCapabilities(marketId: number): Promise<Capabilities> {
  return api<Capabilities>(`/me/capabilities?market_id=${marketId}`)
}

export async function fetchSuperFeatures(): Promise<{
  features: { key: string; title: string; description: string | null }[]
  constraints: { id: number; feature_key: string; status: string; reason: string }[]
  status_fa: Record<string, string>
} | null> {
  try {
    return await api('/superadmin/features')
  } catch {
    return null // غیر ابرمدیر
  }
}
