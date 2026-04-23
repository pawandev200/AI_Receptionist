import {
  Box, Card, CardContent, Typography, Chip, Stack,
  LinearProgress, Grid,
} from '@mui/material'
import { Phone, Mic, MicOff } from '@mui/icons-material'
import { useLiveCalls } from '../hooks/useData'
import type { LiveCall } from '../types'

function LiveCallCard({ call }: { call: LiveCall }) {
  const mins = Math.floor(call.duration_s / 60)
  const secs = String(call.duration_s % 60).padStart(2, '0')

  return (
    <Card sx={{ border: '1px solid', borderColor: call.is_speaking ? 'primary.light' : 'divider' }}>
      <CardContent>
        {/* Header row */}
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
          <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center' }}>
            <Box sx={{ bgcolor: 'primary.50', p: 1.2, borderRadius: '50%', display: 'flex' }}>
              <Phone sx={{ color: 'primary.main', fontSize: 20 }} />
            </Box>
            <Box>
              <Typography variant="body2" fontWeight={700}>{call.caller_number}</Typography>
              <Typography variant="caption" color="text.secondary">AI Receptionist</Typography>
            </Box>
          </Box>
          <Box sx={{ textAlign: 'right' }}>
            <Typography variant="h6" fontFamily="monospace" color="primary.main">
              {mins}:{secs}
            </Typography>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, justifyContent: 'flex-end' }}>
              {call.is_speaking ? (
                <>
                  <Mic sx={{ fontSize: 13, color: 'success.main' }} />
                  <Typography variant="caption" color="success.main">speaking</Typography>
                </>
              ) : (
                <>
                  <MicOff sx={{ fontSize: 13, color: 'text.disabled' }} />
                  <Typography variant="caption" color="text.disabled">listening</Typography>
                </>
              )}
            </Box>
          </Box>
        </Box>

        {/* Audio activity bar */}
        {call.is_speaking && (
          <LinearProgress
            variant="indeterminate"
            sx={{ mb: 2, height: 4, borderRadius: 2 }}
          />
        )}

        {/* Last transcript */}
        <Box sx={{ bgcolor: 'grey.50', borderRadius: 2, p: 1.5 }}>
          <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
            Last transcript
          </Typography>
          <Typography variant="body2">
            {call.transcript_preview || 'Waiting for speech…'}
          </Typography>
        </Box>
      </CardContent>
    </Card>
  )
}

export default function LiveMonitor() {
  const { data, error } = useLiveCalls(3000)

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
        <Typography variant="h5">Live Monitor</Typography>
        <Chip
          label={`${data.active_count} active`}
          color="success"
          size="small"
          sx={{ fontWeight: 600 }}
        />
      </Box>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Active calls — updates every 3 seconds
      </Typography>

      {error && (
        <Typography color="error" variant="body2" sx={{ mb: 2 }}>{error}</Typography>
      )}

      {data.active_count === 0 ? (
        <Card>
          <CardContent sx={{ textAlign: 'center', py: 8 }}>
            <Phone sx={{ fontSize: 48, color: 'grey.300', mb: 2 }} />
            <Typography variant="body1" color="text.secondary">No active calls right now</Typography>
            <Typography variant="body2" color="text.disabled" sx={{ mt: 0.5 }}>
              Call your Twilio number (+1 US or international) to see it appear here
            </Typography>
          </CardContent>
        </Card>
      ) : (
        <Grid container spacing={2}>
          {data.calls.map(c => (
            <Grid item xs={12} md={6} key={c.call_sid}>
              <LiveCallCard call={c} />
            </Grid>
          ))}
        </Grid>
      )}
    </Box>
  )
}
