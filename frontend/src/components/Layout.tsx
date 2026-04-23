import { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import {
  Box, Drawer, List, ListItem, ListItemButton, ListItemIcon,
  ListItemText, Typography, Divider, Toolbar, AppBar, IconButton,
  useMediaQuery, useTheme,
} from '@mui/material'
import {
  Dashboard as DashboardIcon,
  Phone as PhoneIcon,
  RadioButtonChecked as LiveIcon,
  Settings as SettingsIcon,
  Menu as MenuIcon,
} from '@mui/icons-material'

const DRAWER_WIDTH = 230

const NAV = [
  { path: '/',       label: 'Overview',      Icon: DashboardIcon },
  { path: '/calls',  label: 'Call History',  Icon: PhoneIcon },
  { path: '/live',   label: 'Live Monitor',  Icon: LiveIcon },
  { path: '/config', label: 'Clinic Config', Icon: SettingsIcon },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const theme    = useTheme()
  const isMobile = useMediaQuery(theme.breakpoints.down('md'))
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const { pathname } = useLocation()

  const drawerContent = (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', bgcolor: '#0D1B2A' }}>
      {/* Logo */}
      <Box sx={{ px: 3, py: 3 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Typography sx={{ fontSize: 28 }}>🦷</Typography>
          <Box>
            <Typography variant="body2" sx={{ color: '#fff', fontWeight: 700, lineHeight: 1.2 }}>
              AI Receptionist
            </Typography>
            <Typography variant="caption" sx={{ color: '#90CAF9' }}>
              Dental Voice AI
            </Typography>
          </Box>
        </Box>
      </Box>

      <Divider sx={{ borderColor: 'rgba(255,255,255,0.08)' }} />

      {/* Nav items */}
      <List sx={{ px: 1.5, pt: 1.5, flex: 1 }}>
        {NAV.map(({ path, label, Icon }) => {
          const active = pathname === path
          return (
            <ListItem key={path} disablePadding sx={{ mb: 0.5 }}>
              <ListItemButton
                onClick={() => { navigate(path); setOpen(false) }}
                sx={{
                  borderRadius: 2,
                  py: 1,
                  bgcolor: active ? 'primary.main' : 'transparent',
                  '&:hover': { bgcolor: active ? 'primary.dark' : 'rgba(255,255,255,0.06)' },
                }}
              >
                <ListItemIcon sx={{ minWidth: 36 }}>
                  <Icon sx={{ color: active ? '#fff' : '#90CAF9', fontSize: 20 }} />
                </ListItemIcon>
                <ListItemText
                  primary={label}
                  primaryTypographyProps={{
                    fontSize: 14,
                    fontWeight: active ? 600 : 400,
                    color: active ? '#fff' : '#CBD5E1',
                  }}
                />
              </ListItemButton>
            </ListItem>
          )
        })}
      </List>

      {/* Footer */}
      <Box sx={{ px: 3, py: 2 }}>
        <Typography variant="caption" sx={{ color: '#475569' }}>v1.0.0 — Demo</Typography>
      </Box>
    </Box>
  )

  return (
    <Box sx={{ display: 'flex' }}>
      {/* Mobile AppBar */}
      {isMobile && (
        <AppBar position="fixed" sx={{ bgcolor: '#0D1B2A' }}>
          <Toolbar>
            <IconButton edge="start" color="inherit" onClick={() => setOpen(true)}>
              <MenuIcon />
            </IconButton>
            <Typography variant="h6" sx={{ ml: 1 }}>AI Receptionist</Typography>
          </Toolbar>
        </AppBar>
      )}

      {/* Sidebar */}
      {isMobile ? (
        <Drawer open={open} onClose={() => setOpen(false)} sx={{ '& .MuiDrawer-paper': { width: DRAWER_WIDTH, border: 'none' } }}>
          {drawerContent}
        </Drawer>
      ) : (
        <Drawer variant="permanent" sx={{ width: DRAWER_WIDTH, '& .MuiDrawer-paper': { width: DRAWER_WIDTH, border: 'none' } }}>
          {drawerContent}
        </Drawer>
      )}

      {/* Main content */}
      <Box
        component="main"
        sx={{
          flex: 1,
          p: { xs: 2, md: 4 },
          mt: isMobile ? 7 : 0,
          minHeight: '100vh',
          bgcolor: 'background.default',
        }}
      >
        {children}
      </Box>
    </Box>
  )
}
