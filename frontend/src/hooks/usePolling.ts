import { useQuery } from '@tanstack/react-query'
import { fetchPortfolio, fetchBots, fetchTrades, fetchSnapshots } from '../api/client'

export function usePortfolio(interval = 10000) {
  return useQuery({
    queryKey: ['portfolio'],
    queryFn: fetchPortfolio,
    refetchInterval: interval,
  })
}

export function useBots(interval = 10000) {
  return useQuery({
    queryKey: ['bots'],
    queryFn: fetchBots,
    refetchInterval: interval,
  })
}

export function useTrades(botId?: string, interval = 15000) {
  return useQuery({
    queryKey: ['trades', botId],
    queryFn: () => fetchTrades(botId ? { bot_id: botId } : undefined),
    refetchInterval: interval,
  })
}

export function useSnapshots(interval = 30000) {
  return useQuery({
    queryKey: ['snapshots'],
    queryFn: fetchSnapshots,
    refetchInterval: interval,
  })
}
