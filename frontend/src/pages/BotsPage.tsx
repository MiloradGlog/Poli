import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { fetchBots, fetchStrategies, createBot, botAction, deleteBot } from '../api/client'
import type { Bot, Strategy } from '../types'

export default function BotsPage() {
  const queryClient = useQueryClient()
  const [showCreate, setShowCreate] = useState(false)
  const [name, setName] = useState('')
  const [strategyId, setStrategyId] = useState('')
  const [interval, setInterval] = useState(5)

  const { data: bots } = useQuery({ queryKey: ['bots'], queryFn: fetchBots, refetchInterval: 5000 })
  const { data: strategies } = useQuery({ queryKey: ['strategies'], queryFn: fetchStrategies })

  const createMutation = useMutation({
    mutationFn: () => createBot({ name, strategy_id: strategyId, interval_minutes: interval }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['bots'] })
      setShowCreate(false)
      setName('')
      setStrategyId('')
    },
  })

  const actionMutation = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) => botAction(id, action),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['bots'] }),
  })

  const deleteMutation = useMutation({
    mutationFn: deleteBot,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['bots'] }),
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Bots</h1>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors"
        >
          {showCreate ? 'Cancel' : 'New Bot'}
        </button>
      </div>

      {showCreate && (
        <div className="bg-gray-900 rounded-lg p-4 border border-gray-800 space-y-3">
          <input
            type="text"
            placeholder="Bot name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <select
            value={strategyId}
            onChange={(e) => setStrategyId(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">Select a strategy...</option>
            {((strategies || []) as Strategy[]).map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
          <div className="flex items-center gap-2">
            <label className="text-sm text-gray-400">Interval (min):</label>
            <input
              type="number"
              value={interval}
              onChange={(e) => setInterval(Number(e.target.value))}
              min={1}
              max={1440}
              className="w-24 bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <button
            onClick={() => createMutation.mutate()}
            disabled={!name || !strategyId || createMutation.isPending}
            className="bg-green-600 hover:bg-green-700 disabled:bg-gray-700 disabled:text-gray-500 text-white px-4 py-2 rounded-lg font-medium transition-colors"
          >
            Create Bot
          </button>
        </div>
      )}

      <div className="space-y-3">
        {((bots || []) as Bot[]).map((bot) => (
          <div key={bot.id} className="bg-gray-900 border border-gray-800 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div>
                <Link to={`/bots/${bot.id}`} className="font-medium text-white hover:text-blue-400 transition-colors">
                  {bot.name}
                </Link>
                <StatusBadge status={bot.status} />
                <p className="text-sm text-gray-400 mt-0.5">
                  Strategy: {bot.strategy?.name || bot.strategy_id}
                  {' · '}Every {bot.interval_minutes}m
                  {bot.last_run_at && ` · Last run: ${new Date(bot.last_run_at).toLocaleTimeString()}`}
                </p>
                {bot.error_message && (
                  <p className="text-sm text-red-400 mt-1">{bot.error_message}</p>
                )}
              </div>
              <div className="flex gap-2">
                {bot.status !== 'running' && (
                  <button
                    onClick={() => actionMutation.mutate({ id: bot.id, action: 'start' })}
                    className="bg-green-600 hover:bg-green-700 text-white px-3 py-1 rounded text-sm"
                  >
                    Start
                  </button>
                )}
                {bot.status === 'running' && (
                  <button
                    onClick={() => actionMutation.mutate({ id: bot.id, action: 'stop' })}
                    className="bg-yellow-600 hover:bg-yellow-700 text-white px-3 py-1 rounded text-sm"
                  >
                    Stop
                  </button>
                )}
                <button
                  onClick={() => deleteMutation.mutate(bot.id)}
                  className="bg-red-600 hover:bg-red-700 text-white px-3 py-1 rounded text-sm"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        ))}
        {bots && bots.length === 0 && (
          <p className="text-gray-500">No bots yet. Create one to get started.</p>
        )}
      </div>
    </div>
  )
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    running: 'bg-green-500/20 text-green-400',
    stopped: 'bg-gray-500/20 text-gray-400',
    paused: 'bg-yellow-500/20 text-yellow-400',
    error: 'bg-red-500/20 text-red-400',
  }
  return (
    <span className={`ml-2 px-2 py-0.5 rounded-full text-xs font-medium ${colors[status] || colors.stopped}`}>
      {status}
    </span>
  )
}
