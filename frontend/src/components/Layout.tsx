/** چیدمان اصلی: نوار بالا با نام برج و نقش فعال + منوی ناوبری بر اساس نقش */
import AppBar from '@mui/material/AppBar'
import Badge from '@mui/material/Badge'
import Box from '@mui/material/Box'
import Divider from '@mui/material/Divider'
import Drawer from '@mui/material/Drawer'
import IconButton from '@mui/material/IconButton'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemIcon from '@mui/material/ListItemIcon'
import ListItemText from '@mui/material/ListItemText'
import MenuItem from '@mui/material/MenuItem'
import Select from '@mui/material/Select'
import Stack from '@mui/material/Stack'
import Toolbar from '@mui/material/Toolbar'
import Typography from '@mui/material/Typography'
import useMediaQuery from '@mui/material/useMediaQuery'
import { useTheme } from '@mui/material/styles'
import AccountCircle from '@mui/icons-material/AccountCircle'
import Dashboard from '@mui/icons-material/Dashboard'
import NotificationsIcon from '@mui/icons-material/Notifications'
import Logout from '@mui/icons-material/Logout'
import MenuIcon from '@mui/icons-material/Menu'
import Storefront from '@mui/icons-material/Storefront'
import { useState } from 'react'
import { Outlet, useLocation, useNavigate, Link as RouterLink } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import type { Paged, Notification } from '../api/types'
import { useAuth } from '../state/auth'
import { statusLabel } from '../lib/format'

interface NavItem {
  to: string
  label: string
  icon: React.ReactNode
  badge?: number
}

export default function Layout() {
  const { user, activeMarket, memberships, rolesForMarket, logout, selectMarket, activeMarketId } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const muiTheme = useTheme()
  const isSmall = useMediaQuery(muiTheme.breakpoints.down('md'))
  const [open, setOpen] = useState(false)

  const notifQuery = useQuery({
    queryKey: ['notifications', 'unread'],
    queryFn: () => api<Paged<Notification>>('/me/notifications?page=1&page_size=1'),
    enabled: !!user,
    refetchInterval: 60_000,
  })

  const marketRoles = activeMarket ? rolesForMarket(activeMarket.market_id) : []
  const nav: NavItem[] = []
  if (activeMarket) {
    nav.push({ to: '/market', label: 'فروشگاه برج', icon: <Storefront /> })
    if (marketRoles.includes('market_admin')) {
      nav.push({ to: '/admin', label: 'پنل مدیریت برج', icon: <Dashboard /> })
      nav.push({ to: '/admin-memberships', label: 'بررسی عضویت‌ها', icon: <Dashboard /> })
      nav.push({ to: '/admin-approvals', label: 'تأیید فروشندگان و محصولات', icon: <Dashboard /> })
      nav.push({ to: '/admin-orders', label: 'سفارش‌های بازار', icon: <Dashboard /> })
      nav.push({ to: '/admin-disputes', label: 'شکایات', icon: <Dashboard /> })
      nav.push({ to: '/admin-rules', label: 'قوانین بازار', icon: <Dashboard /> })
    }
    if (marketRoles.includes('seller')) {
      nav.push({ to: '/seller', label: 'پنل فروشنده', icon: <Storefront /> })
      nav.push({ to: '/seller-offers', label: 'عرضه‌های من', icon: <Storefront /> })
      nav.push({ to: '/seller-orders', label: 'سفارش‌های دریافتی', icon: <Storefront /> })
      nav.push({ to: '/seller-settlements', label: 'گزارش فروش و تسویه', icon: <Storefront /> })
    }
    if (marketRoles.includes('delivery_agent')) {
      nav.push({ to: '/agent', label: 'تحویل‌های من', icon: <Storefront /> })
    }
  }
  nav.push({ to: '/join', label: 'عضویت در برج‌ها', icon: <Dashboard /> })
  nav.push({ to: '/orders', label: 'سفارش‌های من', icon: <Storefront /> })
  if (user?.is_super_admin) {
    nav.push({ to: '/super', label: 'مدیریت سامانه (ابرمدیر)', icon: <Dashboard /> })
  }

  const unread = notifQuery.data?.unread ?? 0

  const drawerContent = (
    <Box sx={{ width: 260 }}>
      <Box sx={{ p: 2 }}>
        <Typography variant="subtitle1" fontWeight={700}>بازار خصوصی ساکنان برج</Typography>
        {activeMarket && (
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            {activeMarket.market_name} — کد {activeMarket.market_code}
          </Typography>
        )}
      </Box>
      <Divider />
      {memberships.filter((m) => m.status === 'active').length > 1 && (
        <Box sx={{ p: 2 }}>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>برج فعال</Typography>
          <Select
            fullWidth
            size="small"
            value={activeMarketId ?? ''}
            onChange={(e) => selectMarket(Number(e.target.value))}
            displayEmpty
          >
            {memberships.filter((m) => m.status === 'active').map((m) => (
              <MenuItem key={m.market_id} value={m.market_id}>{m.market_name}</MenuItem>
            ))}
          </Select>
        </Box>
      )}
      <List>
        {nav.map((item) => (
          <ListItemButton key={item.to} selected={location.pathname === item.to}
            onClick={() => { navigate(item.to); setOpen(false) }}>
            <ListItemIcon>{item.icon}</ListItemIcon>
            <ListItemText primary={item.label} />
          </ListItemButton>
        ))}
      </List>
    </Box>
  )

  return (
    <Box sx={{ minHeight: '100dvh', bgcolor: 'background.default' }}>
      <AppBar position="sticky" color="inherit" elevation={1}>
        <Toolbar sx={{ gap: 1 }}>
          {isSmall && (
            <IconButton edge="start" onClick={() => setOpen(true)} aria-label="منو">
              <MenuIcon />
            </IconButton>
          )}
          <Typography variant="h6" noWrap component={RouterLink} to="/market"
            sx={{ color: 'inherit', textDecoration: 'none', fontWeight: 700, flexShrink: 0 }}>
            بازار برج
          </Typography>
          {activeMarket && (
            <Typography variant="body2" color="text.secondary" noWrap sx={{ mr: 1, display: { xs: 'none', sm: 'block' } }}>
              {activeMarket.market_name}
            </Typography>
          )}
          <Box sx={{ flexGrow: 1 }} />
          {marketRoles.length > 0 && !isSmall && (
            <Typography variant="body2" color="text.secondary">
              نقش فعال: {marketRoles.includes('market_admin') ? 'مدیر برج' : marketRoles.includes('seller') ? 'فروشنده' : 'خریدار'}
            </Typography>
          )}
          <IconButton onClick={() => navigate('/notifications')} aria-label="اعلان‌ها">
            <Badge badgeContent={unread} color="error" max={9}>
              <NotificationsIcon />
            </Badge>
          </IconButton>
          <IconButton onClick={() => navigate('/profile')} aria-label="پروفایل">
            <AccountCircle />
          </IconButton>
        </Toolbar>
      </AppBar>

      <Stack direction="row">
        {!isSmall && (
          <Box component="aside" sx={{ width: 260, flexShrink: 0, borderInlineEnd: 1, borderColor: 'divider', bgcolor: 'background.paper', minHeight: 'calc(100dvh - 64px)' }}>
            {drawerContent}
          </Box>
        )}
        <Drawer open={open} onClose={() => setOpen(false)}>{drawerContent}</Drawer>
        <Box component="main" sx={{ flexGrow: 1, minWidth: 0 }}>
          <Outlet />
        </Box>
      </Stack>

      <Box component="footer" sx={{ py: 2, textAlign: 'center', color: 'text.secondary' }}>
        <Typography variant="caption">
          {user ? `${user.full_name ?? user.phone} — ` : ''}
          {user && (
            <Typography component="span" variant="caption" onClick={() => { logout(); navigate('/login') }}
              sx={{ cursor: 'pointer', color: 'primary.main' }}>
              خروج از حساب
            </Typography>
          )}
          <Logout sx={{ fontSize: 12, verticalAlign: 'middle', mx: 0.5 }} />
        </Typography>
      </Box>
    </Box>
  )
}
