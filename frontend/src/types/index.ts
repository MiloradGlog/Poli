export interface StrategyDSL {
  name: string
  description: string
  market_filter: {
    tags?: string[] | null
    min_volume_24h?: number | null
    min_liquidity?: number | null
    active: boolean
    search_query?: string | null
  }
  entry_conditions: {
    field: string
    operator: string
    value: number
  }[]
  exit_conditions: {
    type: string
    value: number
  }[]
  action: {
    side: 'YES' | 'NO'
    amount_usd: number
  }
  risk: {
    max_position_per_market_usd: number
    max_total_exposure_usd: number
    max_markets: number
  }
  schedule: {
    interval_minutes: number
  }
}

export interface Strategy {
  id: string
  name: string
  description: string
  natural_language: string
  dsl: StrategyDSL
  status: string
  created_at: string
  updated_at: string
}

export interface Bot {
  id: string
  name: string
  strategy_id: string
  status: 'running' | 'stopped' | 'paused' | 'error'
  interval_minutes: number
  last_run_at: string | null
  error_message: string | null
  created_at: string
  strategy?: Strategy
}

export interface Position {
  id: string
  market_id: string
  condition_id: string
  token_id: string
  outcome: string
  size: number
  avg_price: number
  current_price: number
  value: number
  unrealized_pnl: number
  market_title: string
}

export interface Portfolio {
  total_value: number
  cash_balance: number
  positions_value: number
  pnl: number
  pnl_pct: number
  positions: Position[]
}

export interface Trade {
  id: string
  bot_id: string | null
  market_id: string
  condition_id: string
  outcome: string
  side: string
  size: number
  price: number
  cost: number
  market_title: string
  executed_at: string
}

export interface Snapshot {
  id: string
  total_value: number
  cash_balance: number
  positions_value: number
  pnl: number
  timestamp: string
}

export interface Market {
  id: string
  question: string
  conditionId: string
  slug: string
  outcomes: string[]
  outcomePrices: string[]
  volume: string
  volume24hr: number
  volumeNum: number
  liquidityNum: number
  active: boolean
  closed: boolean
  clobTokenIds: string[]
  image?: string
  icon?: string
  description?: string
  endDate?: string
}
