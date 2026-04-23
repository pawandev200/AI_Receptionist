// ─── API response shapes matching backend Pydantic schemas ──────────────────

export interface Call {
  id: string
  clinic_id: string
  patient_id: string | null
  twilio_call_sid: string
  caller_number: string | null
  agent_type: string
  status: 'initiated' | 'active' | 'completed' | 'failed'
  duration_s: number | null
  transcript: string | null
  structured_output: StructuredOutput | null
  started_at: string   // ISO 8601
  ended_at: string | null
}

export interface StructuredOutput {
  patient_name: string | null
  phone: string | null
  dob: string | null
  reason: string | null
  preferred_time: string | null
  insurance_name: string | null
  intent: string
  needs_human: boolean
  is_emergency: boolean
}

export interface CallListResponse {
  calls: Call[]
  total: number
}

export interface Clinic {
  id: string
  name: string
  twilio_number: string
  business_hours: string
  address: string
  accepted_insurance: string
  escalation_number: string | null
  faqs: FAQ[]
  is_active: boolean
  created_at: string
}

export interface FAQ {
  q: string
  a: string
}

export interface LiveCall {
  call_sid: string
  clinic_id: string
  caller_number: string
  duration_s: number
  is_speaking: boolean
  transcript_preview: string
}

export interface LiveCallsResponse {
  active_count: number
  calls: LiveCall[]
}

export interface Stats {
  total_calls: number
  completed_calls: number
  total_appointments: number
  active_calls: number
}

export interface ClinicUpdate {
  name?: string
  business_hours?: string
  address?: string
  accepted_insurance?: string
  escalation_number?: string
  faqs?: FAQ[]
}
