import { useState, useEffect, useCallback, useRef } from 'react'
import { api } from '../lib/api'
import type {
  Call,
  CallListResponse,
  Clinic,
  ClinicUpdate,
  LiveCallsResponse,
  Stats,
} from '../types'

// ─── useCalls ─────────────────────────────────────────────────────────────────
export function useCalls(page = 1, status?: string) {
  const [data, setData]       = useState<CallListResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState<string | null>(null)

  const fetchCalls = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params: Record<string, string | number> = { page, limit: 20 }
      if (status) params.status = status
      const res = await api.get<CallListResponse>('/api/calls', { params })
      setData(res.data)
    } catch {
      setError('Failed to load calls')
    } finally {
      setLoading(false)
    }
  }, [page, status])

  useEffect(() => { fetchCalls() }, [fetchCalls])

  return { data, loading, error, refetch: fetchCalls }
}

// ─── useCall ──────────────────────────────────────────────────────────────────
export function useCall(id: string) {
  const [call, setCall]       = useState<Call | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    setLoading(true)
    api.get<Call>(`/api/calls/${id}`)
      .then(r => setCall(r.data))
      .catch(() => setError('Call not found'))
      .finally(() => setLoading(false))
  }, [id])

  return { call, loading, error }
}

// ─── useLiveCalls ─────────────────────────────────────────────────────────────
// Polls every 3 seconds — simple polling beats SSE/WS for a demo
export function useLiveCalls(pollMs = 3000) {
  const [data, setData]   = useState<LiveCallsResponse>({ active_count: 0, calls: [] })
  const [error, setError] = useState<string | null>(null)
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const fetch = useCallback(async () => {
    try {
      const res = await api.get<LiveCallsResponse>('/api/calls/live/active')
      setData(res.data)
      setError(null)
    } catch {
      setError('Backend unreachable')
    }
  }, [])

  useEffect(() => {
    fetch()
    timerRef.current = setInterval(fetch, pollMs)
    return () => { if (timerRef.current) clearInterval(timerRef.current) }
  }, [fetch, pollMs])

  return { data, error }
}

// ─── useClinic ────────────────────────────────────────────────────────────────
export function useClinic() {
  const [clinic, setClinic]   = useState<Clinic | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving]   = useState(false)
  const [error, setError]     = useState<string | null>(null)
  const [saved, setSaved]     = useState(false)

  useEffect(() => {
    api.get<Clinic>('/api/clinic')
      .then(r => setClinic(r.data))
      .catch(() => setError('Failed to load clinic config'))
      .finally(() => setLoading(false))
  }, [])

  const update = useCallback(async (payload: ClinicUpdate) => {
    setSaving(true)
    setSaved(false)
    try {
      const res = await api.patch<Clinic>('/api/clinic', payload)
      setClinic(res.data)
      setSaved(true)
      setTimeout(() => setSaved(false), 2500)
    } catch {
      setError('Failed to save — check your API connection')
    } finally {
      setSaving(false)
    }
  }, [])

  return { clinic, loading, saving, saved, error, update }
}

// ─── useStats ─────────────────────────────────────────────────────────────────
export function useStats() {
  const [stats, setStats]     = useState<Stats | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get<Stats>('/api/stats')
      .then(r => setStats(r.data))
      .catch(() => {/* silent fail on stats */})
      .finally(() => setLoading(false))
  }, [])

  return { stats, loading }
}
