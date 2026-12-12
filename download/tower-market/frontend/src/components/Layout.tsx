/** چیدمان اصلی — هدر شیشه‌ای، کلید تم روز/شب، خروج در دسترس، منوی بخش‌بندی‌شده بر اساس نقش‌ها */
import AppBar from '@mui/material/AppBar'
import Badge from '@mui/material/Badge'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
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
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import useMediaQuery from '@mui/material/useMediaQuery'
import { useTheme as useMuiTheme } from '@mui/material/styles'
import AccountBalanceWalletRounded from '@mui/icons-material/AccountBalanceWalletRounded'
import AccountTreeRounded from '@mui/icons-material/AccountTreeRounded'
import ManageAccountsRounded from '@mui/icons-material/ManageAccountsRounded'
import HistoryEduRounded from '@mui/icons-material/HistoryEduRounded'
import AutoModeRounded from '@mui/icons-material/AutoModeRounded'
import RequestPageRounded from '@mui/icons-material/RequestPageRounded'
import AccountCircle from '@mui/icons-material/AccountCircle'
import Dashboard from '@mui/icons-material/Dashboard'
import DarkModeRounded from '@mui/icons-material/DarkModeRounded'
import LightModeRounded from '@mui/icons-material/LightModeRounded'
import NotificationsIcon from '@mui/icons-material/Notifications'
import Logout from '@mui/icons-material/Logout'
import MenuIcon from '@mui/icons-material/Menu'
import HomeRounded from '@mui/icons-material/HomeRounded'
import ShoppingCart from '@mui/icons-material/ShoppingCart'
import ShoppingBag from '@mui/icons-material/ShoppingBag'
import Storefront from '@mui/icons-material/Storefront'
import VerifiedUser from '@mui/icons-material/VerifiedUser'
import Workspaces from '@mui/icons-material/Workspaces'
import Gavel from '@mui/icons-material/Gavel'
import Balance from '@mui/icons-material/Balance'
import Tune from '@mui/icons-material/Tune'
import VolunteerActivism from '@mui/icons-material/VolunteerActivism'
import PollRounded from '@mui/icons-material/PollRounded'
import MilitaryTechRounded from '@mui/icons-material/MilitaryTechRounded'
import InsightRounded from '@mui/icons-material/InsightsRounded'
import { useState } from 'react'
import { Outlet, useLocation, useNavigate, Link as RouterLink } from 'react-router-dom'
import FloatingWidget from './FloatingWidget'
import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import type { Paged, Notification } from '../api/types'
import { useAuth } from '../state/auth'
import { useThemeMode } from '../state/themeMode'

interface NavItem {
  to: string
  label: string
  icon: React.ReactNode
  badge?: number
}

interface NavSection {
  title: string
  items: NavItem[]
}

export default function Layout() {
  const { user, activeMarket, memberships, rolesForMarket, logout, selectMarket, activeMarketId } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const muiTheme = useMuiTheme()
  const isSmall = useMediaQuery(muiTheme.breakpoints.down('md'))
  const [open, setOpen] = useState(false)
  const { mode, brand, toggle } = useThemeMode()

  const notifQuery = useQuery({
    queryKey: ['notifications', 'unread'],
    queryFn: () => api<Paged<Notification>>('/me/notifications?page=1&page_size=1'),
    enabled: !!user,
    refetchInterval: 60_000,
  })
  // گره‌هایی که کاربر اپراتور آن‌هاست — پنل عملیات فروشگاه برج (v1.13)
  const myNodesQuery = useQuery({
    queryKey: ['my-nodes'],
    queryFn: () => api<{ items: { id: number }[] }>('/nodes/mine'),
    enabled: !!user && !!activeMarket,
    staleTime: 120_000,
  })
  const isNodeOperator = (myNodesQuery.data?.items?.length ?? 0) > 0

  const marketRoles = activeMarket ? rolesForMarket(activeMarket.market_id) : []
  const isAdmin = marketRoles.includes('market_admin')
  const isSeller = marketRoles.includes('seller')
  const isAgent = marketRoles.includes('delivery_agent')
  const isFinance = marketRoles.includes('finance_officer')  // حسابدار برج (v1.11)

  const doLogout = () => { logout(); navigate('/login') }

  const sections: NavSection[] = [
    {
      title: 'فروشگاه',
      items: [
        // داشبورد خوش‌آمد — صفحهٔ اول پس از ورود (v1.14)
        { to: '/dashboard', label: 'خانه', icon: <HomeRounded /> },
        ...(activeMarket
          ? [{ to: '/market', label: 'فروشگاه برج', icon: <Storefront /> }]
          : []),
        { to: '/orders', label: 'سفارش‌های من', icon: <ShoppingBag /> },
        { to: '/cart', label: 'سبد خرید', icon: <ShoppingCart /> },
        { to: '/wallet', label: 'کیف پول و اعتبار', icon: <AccountBalanceWalletRounded /> },
        { to: '/my-charges', label: 'شارژ ماهانهٔ من', icon: <RequestPageRounded /> },
        { to: '/charter', label: 'منشور و مقررات', icon: <Gavel /> },
        { to: '/disputes', label: 'مرکز اختلاف', icon: <Balance /> },
        { to: '/welfare', label: 'مرکز رفاه و خرید تجمیعی', icon: <VolunteerActivism /> },
        { to: '/surveys', label: 'نظرسنجی و مشارکت', icon: <PollRounded /> },
        { to: '/reputation', label: 'اعتبار من', icon: <InsightRounded /> },
      ],
    },
    {
      title: 'خدمات فروشندگی',
      items: [
        ...(isSeller ? [
          { to: '/seller', label: 'پنل فروشنده', icon: <Storefront /> },
          { to: '/seller-offers', label: 'عرضه‌های من', icon: <Storefront /> },
          { to: '/seller-orders', label: 'سفارش‌های دریافتی', icon: <ShoppingBag /> },
          { to: '/seller-settlements', label: 'گزارش فروش و تسویه', icon: <ShoppingBag /> },
          { to: '/progression', label: 'مسیر رشد و ارتقا', icon: <MilitaryTechRounded /> },
        ] : [
          { to: '/apply', label: 'فروشندهٔ خرد شوید', icon: <Workspaces /> },
        ]),
        ...(isAgent ? [{ to: '/agent', label: 'تحویل‌های من', icon: <ShoppingBag /> }] : []),
        ...(isNodeOperator ? [{ to: '/node-ops', label: 'عملیات فروشگاه برج', icon: <Storefront /> }] : []),
        ...(isSeller ? [{ to: '/seller-nodes', label: 'گره‌های همکاری', icon: <Storefront /> }] : []),
      ],
    },
    ...((isFinance || isAdmin) ? [{
      title: 'حسابداری برج',
      items: [
        { to: '/finance', label: 'مالی برج', icon: <AccountTreeRounded /> },
        { to: '/charges-admin', label: 'شارژ ماهانهٔ برج', icon: <AutoModeRounded /> },
      ] as NavItem[],
    }] : []),
    ...(isAdmin ? [{
      title: 'مدیریت برج',
      items: [
        { to: '/admin', label: 'داشبورد مدیریت', icon: <Dashboard /> },
        { to: '/admin-memberships', label: 'بررسی عضویت‌ها', icon: <VerifiedUser /> },
        { to: '/admin-approvals', label: 'تأیید فروشندگان و محصولات', icon: <VerifiedUser /> },
        { to: '/admin-orders', label: 'سفارش‌های بازار', icon: <ShoppingBag /> },
        { to: '/admin-disputes', label: 'شکایات', icon: <Dashboard /> },
        { to: '/admin-governance', label: 'حکمرانی و رسیدگی', icon: <Balance /> },
        { to: '/admin-growth', label: 'رشد و مشارکت', icon: <MilitaryTechRounded /> },
        { to: '/admin-rules', label: 'قوانین بازار', icon: <Dashboard /> },
        { to: '/admin-features', label: 'کنترل قابلیت‌ها', icon: <Tune /> },
        { to: '/admin-offer-reviews', label: 'داوری عرضه', icon: <Balance /> },
        { to: '/admin-nodes', label: 'گره‌های عملیاتی', icon: <Storefront /> },
      ] as NavItem[],
    }] : []),
    {
      title: 'حساب من',
      items: [
        { to: '/join', label: 'عضویت در برج‌ها', icon: <VerifiedUser /> },
        { to: '/notifications', label: 'اعلان‌ها', icon: <NotificationsIcon />, badge: notifQuery.data?.unread ?? 0 },
        { to: '/profile', label: 'پروفایل', icon: <AccountCircle /> },
      ],
    },
    ...(user?.is_super_admin ? [{
      title: 'مدیریت سامانه',
      items: [
        { to: '/super', label: 'برج‌ها و مدیران', icon: <Workspaces /> },
        { to: '/super-integrations', label: 'یکپارچه‌سازی', icon: <Dashboard /> },
        { to: '/super-users', label: 'مدیریت کاربران', icon: <ManageAccountsRounded /> },
        { to: '/super-auth-logs', label: 'لاگ ورود و خروج', icon: <HistoryEduRounded /> },
      ] as NavItem[],
    }] : []),
  ]

  const unread = notifQuery.data?.unread ?? 0

  const brandMark = (
    <Box sx={{
      width: 38, height: 38, borderRadius: '12px', display: 'flex', alignItems: 'center',
      justifyContent: 'center', background: brand.gradientPrimary, flexShrink: 0,
      boxShadow: '0 6px 18px rgba(13,148,136,0.4), inset 0 1px 0 rgba(255,255,255,0.3)',
      position: 'relative', '& svg': { color: '#fff', fontSize: 21 },
      '&::after': {
        content: '""', position: 'absolute', inset: -4, borderRadius: '15px',
        border: '1px solid rgba(13,148,136,0.22)',
      },
    }}>
      <VerifiedUser />
    </Box>
  )

  const drawerContent = (
    <Box sx={{ width: 264, pt: 1.5, pb: 3, display: 'flex', flexDirection: 'column', minHeight: '100%' }}>
      <Box sx={{ px: 2.4, py: 1.6, display: 'flex', alignItems: 'center', gap: 1.3 }}>
        {brandMark}
        <Box>
          <Typography variant="subtitle1" fontWeight={800}>بازار برج</Typography>
          {activeMarket && (
            <Typography variant="caption" color="text.secondary">
              {activeMarket.market_name}
            </Typography>
          )}
        </Box>
      </Box>
      {memberships.filter((m) => m.status === 'active').length > 1 && (
        <Box sx={{ px: 2, py: 1.4 }}>
          <Typography variant="caption" color="text.secondary" sx={{ mb: 0.6, display: 'block' }}>برج فعال</Typography>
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
      {sections.map((sec) => (
        <Box key={sec.title} sx={{ mt: 1.2 }}>
          <Typography variant="overline" sx={{ px: 2.4, color: 'text.secondary', fontSize: '0.62rem' }}>
            {sec.title}
          </Typography>
          <List disablePadding>
            {sec.items.map((item) => (
              <ListItemButton key={item.to + item.label} selected={location.pathname === item.to}
                onClick={() => { navigate(item.to); setOpen(false) }}>
                <ListItemIcon sx={{ minWidth: 38, '& svg': { fontSize: 20 } }}>{item.icon}</ListItemIcon>
                <ListItemText primary={item.label} primaryTypographyProps={{ fontSize: '0.86rem', fontWeight: 600 }} />
                {item.badge ? (
                  <Chip size="small" color="error" label={item.badge > 9 ? '۹+' : item.badge.toLocaleString('fa-IR')} sx={{ height: 20 }} />
                ) : null}
              </ListItemButton>
            ))}
          </List>
          <Divider sx={{ mx: 2, mt: 1 }} />
        </Box>
      ))}

      {/* خروج از حساب — پایین‌ترین گزینهٔ سایدبار، همیشه در دسترس */}
      <Box sx={{ mt: 'auto', pt: 2 }}>
        <Divider sx={{ mx: 2, mb: 1 }} />
        <List disablePadding>
          <ListItemButton
            onClick={() => { setOpen(false); doLogout() }}
            sx={{
              color: 'error.main',
              '& .MuiListItemIcon-root': { color: 'error.main', minWidth: 38, '& svg': { fontSize: 20 } },
              '&:hover': { bgcolor: 'rgba(220,38,38,0.08)', transform: 'none' },
            }}
          >
            <ListItemIcon><Logout /></ListItemIcon>
            <ListItemText primary="خروج از حساب" primaryTypographyProps={{ fontSize: '0.86rem', fontWeight: 700 }} />
          </ListItemButton>
        </List>
        <Typography variant="caption" sx={{ display: 'block', textAlign: 'center', mt: 1.5, color: 'text.secondary', opacity: 0.75 }}>
          نسخهٔ ۱٫۱۴ — بازار برج
        </Typography>
      </Box>
    </Box>
  )

  const iconBtnHover = { '&:hover': { bgcolor: brand.rowHover } }

  return (
    <Box sx={{ minHeight: '100dvh', display: 'flex', flexDirection: 'column' }}>
      <AppBar position="sticky" color="inherit" elevation={0}
        sx={{
          bgcolor: brand.paperGlass,
          borderBottom: '1px solid ' + brand.divider,
          '&::after': {
            content: '""', position: 'absolute', bottom: -1, left: 0, right: 0, height: 2,
            background: brand.gradientPrimary, opacity: mode === 'day' ? 0.55 : 0.65,
          },
        }}>
        <Toolbar sx={{ gap: 1.2 }}>
          {isSmall && (
            <IconButton edge="start" onClick={() => setOpen(true)} aria-label="منو" sx={iconBtnHover}>
              <MenuIcon />
            </IconButton>
          )}
          <Stack component={RouterLink} to="/market" direction="row" alignItems="center" spacing={1.2}
            sx={{ color: 'inherit', textDecoration: 'none', flexShrink: 0 }}>
            {brandMark}
            <Typography variant="h6" noWrap sx={{ fontWeight: 800, fontSize: '1.05rem' }}>بازار برج</Typography>
            <Box sx={{
              display: { xs: 'none', sm: 'inline-flex' }, px: 0.9, py: 0.25, borderRadius: 8,
              fontSize: '0.62rem', fontWeight: 800, color: brand.selectedInk,
              bgcolor: brand.selectedBg, border: `1px solid ${brand.border}`,
            }}>v1.14</Box>
          </Stack>
          {activeMarket && (
            <Chip size="small" sx={{
              display: { xs: 'none', sm: 'inline-flex' }, bgcolor: brand.selectedBg,
              color: brand.selectedInk, fontWeight: 800, border: `1px solid ${brand.border}`,
            }} label={activeMarket.market_name} />
          )}
          <Box sx={{ flexGrow: 1 }} />
          {marketRoles.length > 0 && !isSmall && (
            <Typography variant="caption" sx={{
              px: 1.5, py: 0.55, borderRadius: 9, fontWeight: 800,
              bgcolor: mode === 'day' ? 'rgba(217,119,6,0.10)' : 'rgba(251,191,36,0.10)',
              color: mode === 'day' ? '#92400e' : brand.amberLight,
              border: `1px solid ${mode === 'day' ? 'rgba(217,119,6,0.2)' : 'rgba(251,191,36,0.2)'}`,
            }}>
              نقش فعال: {isAdmin ? 'مدیر برج' : isSeller ? 'فروشندهٔ خرد' : isAgent ? 'پیک برج' : 'ساکن/خریدار'}
            </Typography>
          )}
          <Tooltip title={mode === 'day' ? 'تم شب' : 'تم روز'}>
            <IconButton onClick={toggle} aria-label="تغییر تم" sx={iconBtnHover}>
              {mode === 'day' ? <DarkModeRounded /> : <LightModeRounded />}
            </IconButton>
          </Tooltip>
          <Tooltip title="اعلان‌ها">
            <IconButton onClick={() => navigate('/notifications')} aria-label="اعلان‌ها" sx={iconBtnHover}>
              <Badge badgeContent={unread} color="error" max={9}>
                <NotificationsIcon />
              </Badge>
            </IconButton>
          </Tooltip>
          <Tooltip title="پروفایل">
            <IconButton onClick={() => navigate('/profile')} aria-label="پروفایل" sx={iconBtnHover}>
              <AccountCircle />
            </IconButton>
          </Tooltip>
          <Tooltip title="خروج از حساب">
            <IconButton onClick={doLogout} aria-label="خروج از حساب" sx={{
              color: 'error.main', '&:hover': { bgcolor: 'rgba(220,38,38,0.10)' },
            }}>
              <Logout />
            </IconButton>
          </Tooltip>
        </Toolbar>
      </AppBar>

      <Box sx={{ display: 'flex', flexGrow: 1, alignItems: 'stretch' }}>
        {!isSmall && (
          <Box component="aside" sx={{
            width: 272, flexShrink: 0, py: 1.5,
            borderInlineEnd: '1px solid ' + brand.divider,
            bgcolor: brand.paperGlassSoft,
            backdropFilter: 'blur(10px)', WebkitBackdropFilter: 'blur(10px)',
            position: 'sticky', top: 64, alignSelf: 'flex-start',
            maxHeight: 'calc(100dvh - 64px)', overflowY: 'auto',
          }}>
            {drawerContent}
          </Box>
        )}
        <Drawer open={open} onClose={() => setOpen(false)}
          PaperProps={{ sx: { bgcolor: brand.paper } }}>
          {drawerContent}
        </Drawer>
        <Box component="main" key={location.pathname} sx={{ flexGrow: 1, minWidth: 0 }}>
          <Outlet />
        </Box>
        <FloatingWidget />
      </Box>

      <Box component="footer" sx={{
        py: 2, textAlign: 'center', color: 'text.secondary',
        borderTop: '1px solid ' + brand.divider, bgcolor: brand.paperGlassSoft,
        backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)',
      }}>
        <Typography variant="caption">
          {user ? `${user.full_name ?? user.phone} — ` : ''}
          بازار خصوصی ساکنان برج
        </Typography>
      </Box>
    </Box>
  )
}
