import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchMarkets } from '../api/client'
import type { Market } from '../types'

export default function MarketsPage() {
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')

  const { data: markets, isLoading, error } = useQuery({
    queryKey: ['markets', debouncedSearch],
    queryFn: () => fetchMarkets(debouncedSearch ? { search: debouncedSearch } : undefined),
    refetchInterval: 30000,
  })

  const handleSearch = (value: string) => {
    setSearch(value)
    // Simple debounce
    setTimeout(() => setDebouncedSearch(value), 300)
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Markets</h1>
      </div>

      <input
        type="text"
        placeholder="Search markets..."
        value={search}
        onChange={(e) => handleSearch(e.target.value)}
        className="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
      />

      {isLoading && <p className="text-gray-400">Loading markets...</p>}
      {error && <p className="text-red-400">Failed to load markets: {(error as Error).message}</p>}

      <div className="grid gap-3">
        {((markets || []) as Market[]).map((market) => (
          <MarketCard key={market.conditionId || market.id} market={market} />
        ))}
        {markets && markets.length === 0 && (
          <p className="text-gray-500">No markets found</p>
        )}
      </div>
    </div>
  )
}

function MarketCard({ market }: { market: Market }) {
  const prices = market.outcomePrices || []
  const yesPrice = prices[0] ? (parseFloat(prices[0]) * 100).toFixed(1) : '—'
  const noPrice = prices[1] ? (parseFloat(prices[1]) * 100).toFixed(1) : '—'

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 hover:border-gray-700 transition-colors">
      <div className="flex items-start gap-3">
        {market.icon && (
          <img src={market.icon} alt="" className="w-10 h-10 rounded-lg object-cover flex-shrink-0" />
        )}
        <div className="flex-1 min-w-0">
          <h3 className="font-medium text-white leading-snug">{market.question}</h3>
          <div className="flex items-center gap-4 mt-2 text-sm">
            <span className="text-green-400 font-mono">YES {yesPrice}¢</span>
            <span className="text-red-400 font-mono">NO {noPrice}¢</span>
            <span className="text-gray-500">
              Vol: ${(market.volume24hr || 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}
            </span>
            <span className="text-gray-500">
              Liq: ${(market.liquidityNum || 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}
