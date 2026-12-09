/** ویجت شناور پایین-چپ — دسترسی سریع رویایی به کیف پول، نظرسنجی، اعتبار و اعلان‌ها (v1.10) */
import Box from '@mui/material/Box'
import Fab from '@mui/material/Fab'
import Stack from '@mui/material/Stack'
import Tooltip from '@mui/material/Tooltip'
import Typography from '@mui/material/Typography'
import Zoom from '@mui/material/Zoom'
import AccountBalanceWalletRounded from '@mui/icons-material/AccountBalanceWalletRounded'
import ArrowUpwardRounded from '@mui/icons-material/ArrowUpwardRounded'
import CloseRounded from '@mui/icons-material/CloseRounded'
import NotificationsRounded from '@mui/icons-material/NotificationsRounded'
import PollRounded from '@mui/icons-material/PollRounded'
import InsightsRounded from '@mui/icons-material/InsightsRounded'
import KeyboardArrowUpRounded from '@mui/icons-material/KeyboardArrowUpRounded'
import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../state/auth'
import type { Paged, Notification } from '../api/types'

interface WalletBrief {
  wallet: { balance_rials: number; credit_available_rials: number; status: string }
}

function toman(rials: number | null | undefined): string {
  if (rials == null) return '—'
  return `${rials.toLocaleString('fa-IR')} تومان`
}

/** خوشهٔ ویجت — دکمهٔ اصلی با انیمیشن پالس، باز شدن چترِ آیتم‌ها به سمت بالا */
export default function FloatingWidget() {
  const { user, activeMarketId } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [open, setOpen] = useState(false)
  const [showTop, setShowTop] = useState(false)

  // در صفحات عمومی (لندینگ/ورود/عضویت) ویجت نشان داده نمی‌شود
  const publicPages = ['/', '/login', '/join', '/intro']
  if (!user || publicPages.includes(location.pathname)) return null

  const mid = activeMarketId ?? 0
  const walletQ = useQuery({
    queryKey: ['wallet', mid],
    queryFn: () => api<WalletBrief>(`/markets/${mid}/me/wallet`),
    enabled: !!user && !!mid,
    staleTime: 60_000,
  })
  const notifQ = useQuery({
    queryKey: ['notifications', 'unread'],
    queryFn: () => api<Paged<Notification>>('/me/notifications?page=1&page_size=1'),
    enabled: !!user,
    refetchInterval: 90_000,
  })
  const unread = notifQ.data?.total ?? 0

  useEffect(() => {
    const onScroll = () => setShowTop(window.scrollY > 420)
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  const items = [
    { key: 'wallet', to: '/wallet', icon: <AccountBalanceWalletRounded fontSize="small" />,
      label: `کیف پول — ${toman(walletQ.data?.wallet.balance_rials)}`, color: '#7c3aed' },
    { key: 'surveys', to: '/surveys', icon: <PollRounded fontSize="small" />,
      label: 'نظرسنجی و مشارکت', color: '#db2777' },
    { key: 'reputation', to: '/reputation', icon: <InsightsRounded fontSize="small" />,
      label: 'اعتبار من', color: '#6366f1' },
    { key: 'notifications', to: '/notifications', icon: <NotificationsRounded fontSize="small" />,
      label: unread > 0 ? `اعلان‌ها (${unread.toLocaleString('fa-IR')} خوانده‌نشده)` : 'اعلان‌ها', color: '#d97706' },
  ]

  return (
    <Box sx={{ position: 'fixed', insetInlineEnd: 16, bottom: 86, zIndex: (t) => t.zIndex.appBar + 2 }}>
      {/* آیتم‌ها — چتر به سمت بالا */}
      <Zoom in={open} unmountOnExit>
        <Stack sx={{ position: 'absolute', insetInlineEnd: 0, bottom: 56, gap: 1.2, alignItems: 'flex-end' }}>
          {items.map((it, i) => (
            <Box key={it.key} sx={{ animation: `fadeUp .22s ease ${i * 0.04}s both` }}>
              <Tooltip title={it.label} placement="right">
                <Fab size="small" onClick={() => { setOpen(false); navigate(it.to) }}
                  sx={{
                    bgcolor: it.color, color: '#fff',
                    boxShadow: `0 6px 18px ${it.color}55`,
                    '&:hover': { bgcolor: it.color, transform: 'scale(1.08)' },
                    transition: 'all .2s ease',
                  }}>
                  {it.icon}
                </Fab>
              </Tooltip>
            </Box>
          ))}
          {showTop && (
            <Fab size="small" onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
              sx={{ bgcolor: 'action.hover', color: 'text.primary' }}>
              <KeyboardArrowUpRounded fontSize="small" />
            </Fab>
          )}
        </Stack>
      </Zoom>

      {/* دکمهٔ اصلی — هستهٔ گرادیانی با هالهٔ نرم */}
      <Fab onClick={() => setOpen((o) => !o)}
        sx={{
          width: 54, height: 54,
          background: open
            ? 'linear-gradient(135deg, #64748b 0%, #475569 100%)'
            : 'linear-gradient(128deg, #7c3aed 0%, #db2777 70%, #f59e0b 130%)',
          color: '#fff',
          boxShadow: '0 10px 28px rgba(124,58,237,0.45)',
          '&:hover': { transform: 'scale(1.06) rotate(-3deg)' },
          transition: 'all .25s cubic-bezier(.4,0,.2,1)',
        }}>
        {open ? <CloseRounded /> : <AccountBalanceWalletRounded sx={{ fontSize: 26 }} />}
        {!open && unread > 0 && (
          <Box sx={{
            position: 'absolute', top: -3, left: -3, minWidth: 18, height: 18, borderRadius: '50%',
            bgcolor: '#f43f5e', color: '#fff', fontSize: 10, fontWeight: 700,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: '0 2px 8px rgba(244,63,94,0.5)', px: 0.5,
          }}>
            {unread > 9 ? '۹+' : unread.toLocaleString('fa-IR')}
          </Box>
        )}
      </Fab>
      {!open && walletQ.data?.wallet.balance_rials != null && (
        <Typography variant="caption" sx={{
          position: 'absolute', insetInlineEnd: 0, bottom: 52, display: { xs: 'none', sm: 'block' },
          px: 1.2, py: 0.3, borderRadius: 999, fontWeight: 650,
          bgcolor: 'rgba(124,58,237,0.10)', color: 'primary.main',
          border: '1px solid rgba(124,58,237,0.18)', whiteSpace: 'nowrap',
        }}>
          {toman(walletQ.data.wallet.balance_rials)}
        </Typography>
      )}
    </Box>
  )
}
