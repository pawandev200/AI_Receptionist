import { useState } from 'react'
import {
  Box, Card, CardContent, Typography, Table, TableBody, TableCell,
  TableContainer, TableHead, TableRow, Chip, CircularProgress,
  Drawer, IconButton, Divider, Stack, Pagination, TextField,
  MenuItem, Select, FormControl, InputLabel,
} from '@mui/material'
import { Close as CloseIcon } from '@mui/icons-material'
import { formatDistanceToNow, format } from 'date-fns'
import { useCalls, useCall } from '../hooks/useData'
import type { Call } from '../types'

const STATUS_COLOR: Record<string, 'success' | 'error' | 'warning' | 'info' | 'default'> = {
  completed: 'success',
  active:    'info',
  initiated: 'warning',
  failed:    'error',
}

function TranscriptDrawer({ callId, onClose }: { callId: string; onClose: () => void }) {
  const { call, loading } = useCall(callId)

  return (
    <Drawer anchor="right" open onClose={onClose} PaperProps={{ sx: { width: 480 } }}>
      <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
        {/* Header */}
        <Box sx={{ px: 3, py: 2, display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: 1, borderColor: 'divider' }}>
          <Box>
            <Typography variant="h6">Call Detail</Typography>
            {call && (
              <Typography variant="caption" color="text.secondary" fontFamily="monospace">
                {call.twilio_call_sid}
              </Typography>
            )}
          </Box>
          <IconButton onClick={onClose} size="small"><CloseIcon /></IconButton>
        </Box>

        {loading ? (
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <CircularProgress />
          </Box>
        ) : !call ? (
          <Typography color="error" sx={{ p: 3 }}>Failed to load call</Typography>
        ) : (
          <Box sx={{ flex: 1, overflowY: 'auto', p: 3 }}>
            {/* Meta grid */}
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.5, mb: 3 }}>
              {[
                { label: 'Caller',   value: call.caller_number ?? 'Unknown' },
                { label: 'Status',   value: call.status, isChip: true },
                { label: 'Duration', value: call.duration_s != null ? `${Math.floor(call.duration_s/60)}m ${call.duration_s%60}s` : 'N/A' },
                { label: 'Date',     value: format(new Date(call.started_at), 'MMM d, yyyy h:mm a') },
              ].map(({ label, value, isChip }) => (
                <Box key={label} sx={{ bgcolor: 'grey.50', borderRadius: 2, p: 1.5 }}>
                  <Typography variant="caption" color="text.secondary">{label}</Typography>
                  {isChip ? (
                    <Box sx={{ mt: 0.5 }}>
                      <Chip label={value} size="small" color={STATUS_COLOR[value as string] ?? 'default'} />
                    </Box>
                  ) : (
                    <Typography variant="body2" fontWeight={600}>{value}</Typography>
                  )}
                </Box>
              ))}
            </Box>

            {/* Structured output */}
            {call.structured_output && (
              <Box sx={{ mb: 3 }}>
                <Typography variant="subtitle2" gutterBottom>Captured Information</Typography>
                <Box sx={{ bgcolor: 'grey.50', borderRadius: 2, p: 2 }}>
                  {Object.entries(call.structured_output).map(([k, v]) => {
                    if (v === null || v === '' || v === undefined) return null
                    return (
                      <Box key={k} sx={{ display: 'flex', gap: 1, mb: 0.5 }}>
                        <Typography variant="caption" color="text.secondary" sx={{ width: 130, flexShrink: 0, textTransform: 'capitalize' }}>
                          {k.replace(/_/g, ' ')}
                        </Typography>
                        <Typography variant="caption" fontWeight={600}>
                          {typeof v === 'boolean' ? (v ? 'Yes' : 'No') : String(v)}
                        </Typography>
                      </Box>
                    )
                  })}
                </Box>
              </Box>
            )}

            {/* Transcript */}
            {call.transcript && (
              <Box>
                <Typography variant="subtitle2" gutterBottom>Transcript</Typography>
                <Stack spacing={1}>
                  {call.transcript.split('\n').filter(Boolean).map((line, i) => {
                    const isAgent = line.startsWith('Agent:')
                    return (
                      <Box key={i} sx={{ display: 'flex', justifyContent: isAgent ? 'flex-start' : 'flex-end' }}>
                        <Box sx={{
                          maxWidth: '85%',
                          bgcolor: isAgent ? 'primary.50' : 'grey.100',
                          border: isAgent ? '1px solid' : 'none',
                          borderColor: 'primary.100',
                          borderRadius: 2,
                          px: 2, py: 1,
                        }}>
                          <Typography variant="caption" color={isAgent ? 'primary.main' : 'text.secondary'} fontWeight={700} display="block">
                            {isAgent ? '🤖 Agent' : '👤 Patient'}
                          </Typography>
                          <Typography variant="body2">
                            {line.replace(/^(Agent:|Patient:)\s*/, '')}
                          </Typography>
                        </Box>
                      </Box>
                    )
                  })}
                </Stack>
              </Box>
            )}
          </Box>
        )}
      </Box>
    </Drawer>
  )
}

export default function CallHistory() {
  const [page, setPage]             = useState(1)
  const [statusFilter, setStatus]   = useState('')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const { data, loading, refetch }  = useCalls(page, statusFilter || undefined)

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
        <Typography variant="h5">Call History</Typography>
        <Typography
          variant="body2"
          color="primary"
          sx={{ cursor: 'pointer', '&:hover': { textDecoration: 'underline' } }}
          onClick={refetch}
        >
          Refresh
        </Typography>
      </Box>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        All inbound calls handled by the AI Receptionist
      </Typography>

      {/* Filter */}
      <Box sx={{ mb: 2 }}>
        <FormControl size="small" sx={{ minWidth: 160 }}>
          <InputLabel>Status</InputLabel>
          <Select
            value={statusFilter}
            label="Status"
            onChange={e => { setStatus(e.target.value); setPage(1) }}
          >
            <MenuItem value="">All</MenuItem>
            <MenuItem value="completed">Completed</MenuItem>
            <MenuItem value="active">Active</MenuItem>
            <MenuItem value="failed">Failed</MenuItem>
          </Select>
        </FormControl>
      </Box>

      <Card>
        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}><CircularProgress /></Box>
        ) : !data?.calls.length ? (
          <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', py: 8 }}>
            No calls yet. Call your Twilio number to get started.
          </Typography>
        ) : (
          <>
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow sx={{ '& th': { fontWeight: 700, bgcolor: 'grey.50', fontSize: 12 } }}>
                    <TableCell>Caller</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Duration</TableCell>
                    <TableCell>Intent</TableCell>
                    <TableCell>When</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.calls.map(call => (
                    <TableRow
                      key={call.id}
                      hover
                      sx={{ cursor: 'pointer' }}
                      onClick={() => setSelectedId(call.id)}
                    >
                      <TableCell>
                        <Typography variant="body2" fontFamily="monospace">
                          {call.caller_number ?? '—'}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={call.status}
                          size="small"
                          color={STATUS_COLOR[call.status] ?? 'default'}
                        />
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {call.duration_s != null
                            ? `${Math.floor(call.duration_s / 60)}m ${call.duration_s % 60}s`
                            : '—'}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" color="text.secondary">
                          {call.structured_output?.intent ?? '—'}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" color="text.secondary">
                          {/* {formatDistanceToNow(new Date(call.started_at), { addSuffix: true })} */}
                          {formatDistanceToNow(new Date(call.started_at + 'Z'), { addSuffix: true })}
                        </Typography>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>

            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', px: 2, py: 1.5, borderTop: 1, borderColor: 'divider' }}>
              <Typography variant="caption" color="text.secondary">
                {data.total} total calls
              </Typography>
              <Pagination
                count={Math.ceil(data.total / 20)}
                page={page}
                onChange={(_, p) => setPage(p)}
                size="small"
                color="primary"
              />
            </Box>
          </>
        )}
      </Card>

      {selectedId && (
        <TranscriptDrawer callId={selectedId} onClose={() => setSelectedId(null)} />
      )}
    </Box>
  )
}
