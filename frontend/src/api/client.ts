const API_BASE = '/api'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  })
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(error.detail || res.statusText)
  }
  return res.json()
}

// Markets
export const fetchMarkets = (params?: Record<string, string>) => {
  const qs = params ? '?' + new URLSearchParams(params).toString() : ''
  return request<any[]>(`/markets${qs}`)
}

export const fetchMarket = (conditionId: string) =>
  request<any>(`/markets/${conditionId}`)

export const fetchOrderbook = (conditionId: string, tokenId: string) =>
  request<any>(`/markets/${conditionId}/orderbook?token_id=${tokenId}`)

// Strategies
export const parseStrategy = (naturalLanguage: string) =>
  request<{ dsl: any; warnings: string[] }>('/strategies/parse', {
    method: 'POST',
    body: JSON.stringify({ natural_language: naturalLanguage }),
  })

export const createStrategy = (data: any) =>
  request<any>('/strategies', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const fetchStrategies = () => request<any[]>('/strategies')

export const fetchStrategy = (id: string) => request<any>(`/strategies/${id}`)

export const updateStrategy = (id: string, data: any) =>
  request<any>(`/strategies/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  })

export const deleteStrategy = (id: string) =>
  request<any>(`/strategies/${id}`, { method: 'DELETE' })

// Bots
export const createBot = (data: { name: string; strategy_id: string; interval_minutes: number }) =>
  request<any>('/bots', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const fetchBots = () => request<any[]>('/bots')

export const fetchBot = (id: string) => request<any>(`/bots/${id}`)

export const botAction = (id: string, action: string) =>
  request<any>(`/bots/${id}/action`, {
    method: 'POST',
    body: JSON.stringify({ action }),
  })

export const deleteBot = (id: string) =>
  request<any>(`/bots/${id}`, { method: 'DELETE' })

// Portfolio
export const fetchPortfolio = () => request<any>('/portfolio')

export const fetchTrades = (params?: Record<string, string>) => {
  const qs = params ? '?' + new URLSearchParams(params).toString() : ''
  return request<any[]>(`/portfolio/trades${qs}`)
}

export const fetchSnapshots = () => request<any[]>('/portfolio/snapshots')
