import { useState, useEffect } from 'react'
import {
  Box, Card, CardContent, Typography, TextField, Button,
  Stack, Divider, IconButton, Alert, CircularProgress,
} from '@mui/material'
import {
  Add as AddIcon,
  Delete as DeleteIcon,
  Save as SaveIcon,
  CheckCircle as CheckIcon,
} from '@mui/icons-material'
import { useClinic } from '../hooks/useData'
import type { FAQ } from '../types'

export default function ClinicConfig() {
  const { clinic, loading, saving, saved, error, update } = useClinic()

  const [name,       setName]       = useState('')
  const [hours,      setHours]      = useState('')
  const [address,    setAddress]    = useState('')
  const [insurance,  setInsurance]  = useState('')
  const [escalation, setEscalation] = useState('')
  const [faqs,       setFaqs]       = useState<FAQ[]>([])

  useEffect(() => {
    if (clinic) {
      setName(clinic.name)
      setHours(clinic.business_hours)
      setAddress(clinic.address)
      setInsurance(clinic.accepted_insurance)
      setEscalation(clinic.escalation_number ?? '')
      setFaqs(clinic.faqs ?? [])
    }
  }, [clinic])

  if (loading) return <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}><CircularProgress /></Box>

  const handleSave = () => update({ name, business_hours: hours, address, accepted_insurance: insurance, escalation_number: escalation || undefined, faqs })
  const addFaq     = () => setFaqs(f => [...f, { q: '', a: '' }])
  const removeFaq  = (i: number) => setFaqs(f => f.filter((_, idx) => idx !== i))
  const updateFaq  = (i: number, field: 'q' | 'a', val: string) =>
    setFaqs(f => f.map((faq, idx) => idx === i ? { ...faq, [field]: val } : faq))

  return (
    <Box sx={{ maxWidth: 720 }}>
      <Typography variant="h5" gutterBottom>Clinic Config</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        This data is injected into the AI's system prompt on every call
      </Typography>

      <Stack spacing={3}>
        {/* Basic info */}
        <Card>
          <CardContent>
            <Typography variant="subtitle1" fontWeight={700} gutterBottom>
              Basic Information
            </Typography>
            <Stack spacing={2} sx={{ mt: 1 }}>
              <TextField size="small" label="Clinic Name"     value={name}       onChange={e => setName(e.target.value)}       fullWidth />
              <TextField size="small" label="Business Hours"  value={hours}      onChange={e => setHours(e.target.value)}      fullWidth
                helperText="e.g. Monday–Friday 8am–6pm, Saturday 9am–2pm"
              />
              <TextField size="small" label="Address"         value={address}    onChange={e => setAddress(e.target.value)}    fullWidth />
              <TextField size="small" label="Accepted Insurance (comma-separated)" value={insurance}  onChange={e => setInsurance(e.target.value)}  fullWidth />
              <TextField size="small" label="Escalation Phone (human fallback)"    value={escalation} onChange={e => setEscalation(e.target.value)} fullWidth
                helperText="US or India number in E.164 format: +1XXXXXXXXXX or +91XXXXXXXXXX"
              />
            </Stack>
          </CardContent>
        </Card>

        {/* FAQs */}
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
              <Typography variant="subtitle1" fontWeight={700}>FAQs</Typography>
              <Button startIcon={<AddIcon />} size="small" onClick={addFaq} variant="outlined">
                Add FAQ
              </Button>
            </Box>

            {faqs.length === 0 ? (
              <Typography variant="body2" color="text.secondary">
                No FAQs yet. Add common patient questions.
              </Typography>
            ) : (
              <Stack spacing={2}>
                {faqs.map((faq, i) => (
                  <Box key={i} sx={{ bgcolor: 'grey.50', borderRadius: 2, p: 2 }}>
                    <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'flex-start' }}>
                      <Stack spacing={1.5} sx={{ flex: 1 }}>
                        <TextField size="small" placeholder="Question" fullWidth
                          value={faq.q} onChange={e => updateFaq(i, 'q', e.target.value)} />
                        <TextField size="small" placeholder="Answer" fullWidth multiline rows={2}
                          value={faq.a} onChange={e => updateFaq(i, 'a', e.target.value)} />
                      </Stack>
                      <IconButton size="small" onClick={() => removeFaq(i)} color="error" sx={{ mt: 0.5 }}>
                        <DeleteIcon fontSize="small" />
                      </IconButton>
                    </Box>
                  </Box>
                ))}
              </Stack>
            )}
          </CardContent>
        </Card>

        {/* Save */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Button
            variant="contained"
            startIcon={saving ? <CircularProgress size={16} color="inherit" /> : <SaveIcon />}
            onClick={handleSave}
            disabled={saving}
          >
            {saving ? 'Saving…' : 'Save Changes'}
          </Button>
          {saved && (
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, color: 'success.main' }}>
              <CheckIcon fontSize="small" />
              <Typography variant="body2" fontWeight={600}>Saved!</Typography>
            </Box>
          )}
          {error && !saving && (
            <Alert severity="error" sx={{ py: 0 }}>{error}</Alert>
          )}
        </Box>
      </Stack>
    </Box>
  )
}
