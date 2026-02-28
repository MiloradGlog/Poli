import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchBot, fetchTrades, botAction, deleteBot } from '../api/client'
import type { Bot, Trade } from '../types'

export default function BotDetailPage() {
  const { botId } = useParams<{ botId: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const { data: bot, isLoading } = useQuery({
    queryKey: ['bot', botId],
    queryFn: () => fetchBot(botId!),
    refetchInterval: 5000,
    enabled: !!botId,
  })

  const { data: trades } = useQuery({
    queryKey: ['trades', botId],
    queryFn: () => fetchTrades({ bot_id: botId! }),
    refetchInterval: 10000,
    enabled: !!botId,
  })

  const actionMutation = useMutation({
    mutationFn: (action: string) => botAction(botId!, action),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['bot', botId] })
      queryClient.invalidateQueries({ queryKey: ['bots'] })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: () => deleteBot(botId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['bots'] })
      navigate('/bots')
    },
  })

  if (isLoading) return <p className="text-gray-400">Loading...</p>
  if (!bot) return <p className="text-red-400">Bot not found</p>

  const b = bot as Bot

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">{b.name}</h1>
          <p className="text-gray-400 text-sm mt-1">
            Strategy: {b.strategy?.name || b.strategy_id}
            {' · '}Interval: {b.interval_minutes}m
            {' · '}Status: <span className={b.status === 'running' ? 'text-green-400' : 'text-gray-400'}>{b.status}</span>
          </p>
          {b.error_message && <p className="text-red-400 text-sm mt-1">{b.error_message}</p>}
        </div>
        <div className="flex gap-2">
          {b.status !== 'running' ? (
            <button onClick={() => actionMutation.mutate('start')} className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-lg">Start</button>
          ) : (
            <button onClick={() => actionMutation.mutate('stop')} className="bg-yellow-600 hover:bg-yellow-700 text-white px-4 py-2 rounded-lg">Stop</button>
          )}
          <button onClick={() => deleteMutation.mutate()} className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg">Delete</button>
        </div>
      </div>

      {/* Strategy DSL */}
      {b.strategy && (
        <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
          <h2 className="text-lg font-semibold mb-2">Strategy DSL</h2>
          <pre className="bg-gray-800 rounded-lg p-4 text-green-400 text-sm font-mono overflow-x-auto">
            {JSON.stringify(b.strategy.dsl, null, 2)}
          </pre>
        </div>
      )}

      {/* Trade Log */}
      <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
        <h2 className="text-lg font-semibold mb-3">Trade Log</h2>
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
                {((trades || []) as Trade[]).map((trade) => (
                  <tr key={trade.id} className="border-b border-gray-800/50">
                    <td className="py-2 max-w-xs truncate">{trade.market_title || trade.market_id}</td>
                    <td className={`py-2 ${trade.side === 'buy' ? 'text-green-400' : 'text-red-400'}`}>
                      {trade.side.toUpperCase()} {trade.outcome}
                    </td>
                    <td className="py-2 text-right">{trade.size.toFixed(2)}</td>
                    <td className="py-2 text-right">${trade.price.toFixed(4)}</td>
                    <td className="py-2 text-right">${trade.cost.toFixed(2)}</td>
                    <td className="py-2 text-right text-gray-400">
                      {new Date(trade.executed_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
