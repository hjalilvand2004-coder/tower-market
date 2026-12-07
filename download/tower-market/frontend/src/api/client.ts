/** کلاینت API — مدیریت توکن، تازه‌سازی خودکار، خطای یکپارچه و Idempotency-Key */
const BASE = (import.meta.env.VITE_API_BASE as string | undefined) || '/api/v1'
const TOKENS_KEY = 'tower_market_tokens'
const MARKET_KEY = 'tower_market_active_market'

export interface Tokens {
  access_token: string
  refresh_token: string
}

export class ApiError extends Error {
  code: string
  status: number
  details?: unknown
  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

export function getTokens(): Tokens | null {
  try {
    const raw = localStorage.getItem(TOKENS_KEY)
    return raw ? (JSON.parse(raw) as Tokens) : null
  } catch {
    return null
  }
}

export function setTokens(t: Tokens | null) {
  if (t) localStorage.setItem(TOKENS_KEY, JSON.stringify(t))
  else localStorage.removeItem(TOKENS_KEY)
}

export function getActiveMarketId(): number | null {
  const v = localStorage.getItem(MARKET_KEY)
  return v ? Number(v) : null
}

export function setActiveMarketId(id: number | null) {
  if (id) localStorage.setItem(MARKET_KEY, String(id))
  else localStorage.removeItem(MARKET_KEY)
}

interface ApiOptions {
  method?: string
  body?: unknown
  idempotencyKey?: string
}

let refreshing: Promise<Tokens | null> | null = null

async function refreshTokens(): Promise<Tokens | null> {
  const current = getTokens()
  if (!current) return null
  refreshing ??= (async () => {
    try {
      const resp = await fetch(`${BASE}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: current.refresh_token }),
      })
      if (!resp.ok) return null
      const data = (await resp.json()) as Tokens
      setTokens(data)
      return data
    } catch {
      return null
    } finally {
      refreshing = null
    }
  })()
  return refreshing
}

async function raw(path: string, opts: ApiOptions, token: string | null): Promise<Response> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (token) headers.Authorization = `Bearer ${token}`
  const isForm = opts.body instanceof FormData
  if (opts.body !== undefined && !isForm) headers['Content-Type'] = 'application/json'
  if (opts.idempotencyKey) headers['Idempotency-Key'] = opts.idempotencyKey
  return fetch(`${BASE}${path}`, {
    method: opts.method ?? (opts.body !== undefined ? 'POST' : 'GET'),
    headers,
    body: opts.body === undefined ? undefined
      : isForm ? (opts.body as FormData) : JSON.stringify(opts.body),
  })
}

export async function api<T = unknown>(path: string, opts: ApiOptions = {}): Promise<T> {
  const tokens = getTokens()
  let resp = await raw(path, opts, tokens?.access_token ?? null)

  if (resp.status === 401 && tokens) {
    const fresh = await refreshTokens()
    if (fresh) resp = await raw(path, opts, fresh.access_token)
  }

  const contentType = resp.headers.get('content-type') || ''
  const data = contentType.includes('json') ? await resp.json() : null

  if (!resp.ok) {
    const err = (data?.error as { code?: string; message?: string; details?: unknown }) ?? {}
    if (resp.status === 401) setTokens(null)
    throw new ApiError(resp.status, err.code ?? 'error', err.message ?? 'خطای نامشخص', err.details)
  }
  return data as T
}
