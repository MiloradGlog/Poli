import { usePortfolio, useBots, useTrades, useSnapshots } from '../hooks/usePolling'
import PnLChart from '../components/dashboard/PnLChart'
import type { Portfolio, Bot, Trade, Snapshot } from '../types'

export default function DashboardPage() {
  const { data: portfolio } = usePortfolio()
  const { data: bots } = useBots()
  const { data: trades } = useTrades()
  const { data: snapshots } = useSnapshots()

  const p = portfolio as Portfolio | undefined
  const activeBots = ((bots || []) as Bot[]).filter((b) => b.status === 'running')

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      {/* Portfolio Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard label="Total Value" value={fmt(p?.total_value)} />
        <StatCard label="Cash" value={fmt(p?.cash_balance)} />
        <StatCard label="Positions" value={fmt(p?.positions_value)} />
        <StatCard
          label="P&L"
          value={fmt(p?.pnl)}
          sub={p ? `${p.pnl_pct >= 0 ? '+' : ''}${p.pnl_pct.toFixed(2)}%` : ''}
          color={p && p.pnl >= 0 ? 'text-green-400' : 'text-red-400'}
        />
      </div>

      {/* P&L Chart */}
      <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
        <h2 className="text-lg font-semibold mb-4">Portfolio Value</h2>
        <PnLChart snapshots={(snapshots || []) as Snapshot[]} />
      </div>

      {/* Active Bots */}
      <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
        <h2 className="text-lg font-semibold mb-3">Active Bots ({activeBots.length})</h2>
        {activeBots.length === 0 ? (
          <p className="text-gray-500 text-sm">No active bots</p>
        ) : (
          <div className="space-y-2">
            {activeBots.map((bot) => (
              <div key={bot.id} className="flex items-center justify-between p-3 bg-gray-800 rounded">
                <div>
                  <span className="font-medium">{bot.name}</span>
                  <span className="ml-2 text-xs text-green-400">Running</span>
                </div>
                <span className="text-sm text-gray-400">
                  Every {bot.interval_minutes}m
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Recent Trades */}
      <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
        <h2 className="text-lg font-semibold mb-3">Recent Trades</h2>
        {!trades || trades.length === 0 ? (
          <p className="text-gray-500 text-sm">No trades yet</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-400 border-b border-gray-800">
                  <th className="text-left py-2">Market</th>
                  <th className="text-left py-2">Side</th>
                  <th className="text-right py-2">Size</th>
                  <th className="text-right py-2">Price</th>
                  <th className="text-right py-2">Cost</th>
                  <th className="text-right py-2">Time</th>
                </tr>
              </thead>
              <tbody>
                {((trades || []) as Trade[]).slice(0, 10).map((trade) => (
                  <tr key={trade.id} className="border-b border-gray-800/50">
                    <td className="py-2 max-w-xs truncate">{trade.market_title || trade.market_id}</td>
                    <td className={`py-2 ${trade.side === 'buy' ? 'text-green-400' : 'text-red-400'}`}>
                      {trade.side.toUpperCase()} {trade.outcome}
                    </td>
                    <td className="py-2 text-right">{trade.size.toFixed(2)}</td>
                    <td className="py-2 text-right">${trade.price.toFixed(4)}</td>
                    <td className="py-2 text-right">${trade.cost.toFixed(2)}</td>
                    <td className="py-2 text-right text-gray-400">
                      {new Date(trade.executed_at).toLocaleTimeString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Positions */}
      {p && p.positions.length > 0 && (
        <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
          <h2 className="text-lg font-semibold mb-3">Open Positions ({p.positions.length})</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-400 border-b border-gray-800">
                  <th className="text-left py-2">Market</th>
                  <th className="text-left py-2">Side</th>
                  <th className="text-right py-2">Size</th>
                  <th className="text-right py-2">Avg Price</th>
                  <th className="text-right py-2">Current</th>
                  <th className="text-right py-2">P&L</th>
                </tr>
              </thead>
              <tbody>
                {p.positions.map((pos) => (
                  <tr key={pos.id} className="border-b border-gray-800/50">
                    <td className="py-2 max-w-xs truncate">{pos.market_title || pos.market_id}</td>
                    <td className="py-2">{pos.outcome}</td>
                    <td className="py-2 text-right">{pos.size.toFixed(2)}</td>
                    <td className="py-2 text-right">${pos.avg_price.toFixed(4)}</td>
                    <td className="py-2 text-right">${pos.current_price.toFixed(4)}</td>
                    <td className={`py-2 text-right ${pos.unrealized_pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                      ${pos.unrealized_pnl.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

function StatCard({ label, value, sub, color }: { label: string; value: string; sub?: string; color?: string }) {
  return (
    <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
      <p className="text-sm text-gray-400">{label}</p>
      <p className={`text-2xl font-bold mt-1 ${color || 'text-white'}`}>{value}</p>
      {sub && <p className={`text-sm mt-0.5 ${color || 'text-gray-400'}`}>{sub}</p>}
    </div>
  )
}

function fmt(n: number | undefined): string {
  if (n === undefined) return '--'
  return '$' + n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}
