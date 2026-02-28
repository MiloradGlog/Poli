import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchStrategies, parseStrategy, createStrategy, deleteStrategy } from '../api/client'
import type { Strategy, StrategyDSL } from '../types'

export default function StrategiesPage() {
  const queryClient = useQueryClient()
  const [nlInput, setNlInput] = useState('')
  const [parsedDSL, setParsedDSL] = useState<StrategyDSL | null>(null)
  const [warnings, setWarnings] = useState<string[]>([])
  const [editMode, setEditMode] = useState(false)
  const [dslEdit, setDslEdit] = useState('')

  const { data: strategies, isLoading } = useQuery({
    queryKey: ['strategies'],
    queryFn: fetchStrategies,
  })

  const parseMutation = useMutation({
    mutationFn: (nl: string) => parseStrategy(nl),
    onSuccess: (data) => {
      setParsedDSL(data.dsl)
      setWarnings(data.warnings)
      setDslEdit(JSON.stringify(data.dsl, null, 2))
    },
  })

  const saveMutation = useMutation({
    mutationFn: (dsl: StrategyDSL) =>
      createStrategy({
        name: dsl.name,
        description: dsl.description,
        natural_language: nlInput,
        dsl,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['strategies'] })
      setParsedDSL(null)
      setNlInput('')
      setWarnings([])
    },
  })

  const deleteMutation = useMutation({
    mutationFn: deleteStrategy,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['strategies'] }),
  })

  const handleParse = () => {
    if (nlInput.trim().length < 10) return
    parseMutation.mutate(nlInput)
  }

  const handleSave = () => {
    try {
      const dsl = editMode ? JSON.parse(dslEdit) : parsedDSL
      if (dsl) saveMutation.mutate(dsl)
    } catch {
      alert('Invalid JSON in DSL editor')
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Strategies</h1>

      {/* NL Input */}
      <div className="bg-gray-900 rounded-lg p-4 border border-gray-800 space-y-3">
        <h2 className="text-lg font-semibold">Create Strategy</h2>
        <textarea
          value={nlInput}
          onChange={(e) => setNlInput(e.target.value)}
          placeholder='Describe your strategy in plain English, e.g. "Buy YES on markets where the price is below 10 cents and 24h volume is over $50,000"'
          className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 min-h-[100px] resize-y"
        />
        <button
          onClick={handleParse}
          disabled={parseMutation.isPending || nlInput.trim().length < 10}
          className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:text-gray-500 text-white px-4 py-2 rounded-lg font-medium transition-colors"
        >
          {parseMutation.isPending ? 'Parsing...' : 'Parse Strategy'}
        </button>
        {parseMutation.isError && (
          <p className="text-red-400 text-sm">Error: {(parseMutation.error as Error).message}</p>
        )}
      </div>

      {/* Parsed DSL Preview */}
      {parsedDSL && (
        <div className="bg-gray-900 rounded-lg p-4 border border-gray-800 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold">Parsed Strategy: {parsedDSL.name}</h2>
            <button
              onClick={() => setEditMode(!editMode)}
              className="text-sm text-blue-400 hover:text-blue-300"
            >
              {editMode ? 'Preview' : 'Edit JSON'}
            </button>
          </div>

          {warnings.length > 0 && (
            <div className="bg-yellow-900/30 border border-yellow-700 rounded p-3">
              {warnings.map((w, i) => (
                <p key={i} className="text-yellow-400 text-sm">{w}</p>
              ))}
            </div>
          )}

          {editMode ? (
            <textarea
              value={dslEdit}
              onChange={(e) => setDslEdit(e.target.value)}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-green-400 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 min-h-[300px] resize-y"
            />
          ) : (
            <pre className="bg-gray-800 rounded-lg p-4 text-green-400 text-sm font-mono overflow-x-auto">
              {JSON.stringify(parsedDSL, null, 2)}
            </pre>
          )}

          <div className="flex gap-2">
            <button
              onClick={handleSave}
              disabled={saveMutation.isPending}
              className="bg-green-600 hover:bg-green-700 disabled:bg-gray-700 text-white px-4 py-2 rounded-lg font-medium transition-colors"
            >
              {saveMutation.isPending ? 'Saving...' : 'Save Strategy'}
            </button>
            <button
              onClick={() => { setParsedDSL(null); setWarnings([]) }}
              className="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded-lg font-medium transition-colors"
            >
              Discard
            </button>
          </div>
        </div>
      )}

      {/* Saved Strategies */}
      <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
        <h2 className="text-lg font-semibold mb-3">Saved Strategies</h2>
        {isLoading && <p className="text-gray-400">Loading...</p>}
        {strategies && strategies.length === 0 && (
          <p className="text-gray-500 text-sm">No strategies yet</p>
        )}
        <div className="space-y-2">
          {((strategies || []) as Strategy[]).map((strategy) => (
            <div key={strategy.id} className="flex items-center justify-between p-3 bg-gray-800 rounded-lg">
              <div>
                <span className="font-medium">{strategy.name}</span>
                <span className="ml-2 text-xs text-gray-400">{strategy.status}</span>
                <p className="text-sm text-gray-400 mt-0.5">{strategy.description}</p>
              </div>
              <button
                onClick={() => deleteMutation.mutate(strategy.id)}
                className="text-red-400 hover:text-red-300 text-sm"
              >
                Delete
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
