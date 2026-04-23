import {
  Box, Card, CardContent, Typography, Grid, Chip,
  Stack, CircularProgress, Divider,
} from '@mui/material'
import {
  Phone, CheckCircle, CalendarMonth, GraphicEq,
} from '@mui/icons-material'
import { useStats, useLiveCalls } from '../hooks/useData'
import { formatDistanceToNow } from 'date-fns'

function StatCard({
  label, value, Icon, color,
}: {
  label: string; value: number | string; Icon: React.ElementType; color: string
}) {
  return (
    <Card>
      <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, p: 2.5 }}>
        <Box sx={{ bgcolor: color + '18', p: 1.5, borderRadius: 2, display: 'flex' }}>
          <Icon sx={{ color, fontSize: 24 }} />
        </Box>
        <Box>
          <Typography variant="caption" color="text.secondary" fontWeight={500}>
            {label}
          </Typography>
          <Typography variant="h5" fontWeight={700}>{value}</Typography>
        </Box>
      </CardContent>
    </Card>
  )
}

export default function Overview() {
  const { stats, loading } = useStats()
  const { data: live }     = useLiveCalls(4000)

  return (
    <Box>
      <Typography variant="h5" gutterBottom>Overview</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Real-time snapshot of your AI Receptionist
      </Typography>

      {loading || !stats ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
          <CircularProgress />
        </Box>
      ) : (
        <Grid container spacing={2} sx={{ mb: 4 }}>
          <Grid item xs={12} sm={6} md={3}>
            <StatCard label="Total Calls"            value={stats.total_calls}         Icon={Phone}         color="#1565C0" />
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <StatCard label="Completed"              value={stats.completed_calls}      Icon={CheckCircle}   color="#2E7D32" />
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <StatCard label="Appointments Captured"  value={stats.total_appointments}   Icon={CalendarMonth} color="#6A1B9A" />
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <StatCard label="Active Right Now"        value={stats.active_calls}         Icon={GraphicEq}     color="#E65100" />
          </Grid>
        </Grid>
      )}

      {/* Live calls */}
      <Card>
        <CardContent sx={{ p: 0 }}>
          <Box sx={{ px: 3, py: 2, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Typography variant="h6">Active Calls</Typography>
            <Chip
              label="Live"
              size="small"
              color="success"
              sx={{ fontWeight: 600, fontSize: 11 }}
            />
          </Box>
          <Divider />
          {live.active_count === 0 ? (
            <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', py: 6 }}>
              No active calls right now
            </Typography>
          ) : (
            <Stack divider={<Divider />}>
              {live.calls.map(c => (
                <Box key={c.call_sid} sx={{ px: 3, py: 2, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <Box>
                    <Typography variant="body2" fontWeight={600}>{c.caller_number}</Typography>
                    <Typography variant="caption" color="text.secondary" noWrap sx={{ maxWidth: 300, display: 'block' }}>
                      {c.transcript_preview || 'Connecting…'}
                    </Typography>
                  </Box>
                  <Box sx={{ textAlign: 'right' }}>
                    <Typography variant="body2" fontWeight={700} color="primary.main" fontFamily="monospace">
                      {Math.floor(c.duration_s / 60)}:{String(c.duration_s % 60).padStart(2, '0')}
                    </Typography>
                    {c.is_speaking && (
                      <Typography variant="caption" color="success.main">speaking</Typography>
                    )}
                  </Box>
                </Box>
              ))}
            </Stack>
          )}
        </CardContent>
      </Card>
    </Box>
  )
}
