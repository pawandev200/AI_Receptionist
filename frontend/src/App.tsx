import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { ThemeProvider, createTheme, CssBaseline } from '@mui/material'
import Layout from './components/Layout'
import Overview from './pages/Overview'
import CallHistory from './pages/CallHistory'
import LiveMonitor from './pages/LiveMonitor'
import ClinicConfig from './pages/ClinicConfig'

const theme = createTheme({
  palette: {
    primary:   { main: '#1565C0' },
    secondary: { main: '#0288D1' },
    background:{ default: '#F0F4F8', paper: '#FFFFFF' },
  },
  typography: {
    fontFamily: '"Inter", "Roboto", sans-serif',
    h5: { fontWeight: 700 },
    h6: { fontWeight: 600 },
  },
  shape: { borderRadius: 10 },
  components: {
    MuiCard: {
      styleOverrides: {
        root: { boxShadow: '0 1px 4px rgba(0,0,0,0.08)', borderRadius: 12 },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: { textTransform: 'none', fontWeight: 600 },
      },
    },
  },
})

export default function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/"       element={<Overview />} />
            <Route path="/calls"  element={<CallHistory />} />
            <Route path="/live"   element={<LiveMonitor />} />
            <Route path="/config" element={<ClinicConfig />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </ThemeProvider>
  )
}
