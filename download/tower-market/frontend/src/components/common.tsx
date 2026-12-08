/** کامپوننت‌های مشترک — پول، تاریخ شمسی، وضعیت، حالت‌های بارگذاری/خطا/خالی — زبان بصری برند v2 */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import Container from '@mui/material/Container'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import InboxRounded from '@mui/icons-material/InboxRounded'
import type { ReactNode } from 'react'
import { statusLabel, toman, faDate } from '../lib/format'
import { BRAND } from '../theme'
import { useThemeMode } from '../state/themeMode'

export function Money({ value, bold = false, sx }: { value: number | null | undefined; bold?: boolean; sx?: object }) {
  return (
    <Typography component="span" sx={{ fontWeight: bold ? 800 : 400, whiteSpace: 'nowrap', ...sx }}>
      {toman(value)}
    </Typography>
  )
}

export function FaDate({ value, withTime = true }: { value: string | null | undefined; withTime?: boolean }) {
  return <span>{faDate(value, withTime)}</span>
}

/** رنگ‌های نرم برند برای وضعیت‌ها — پس‌زمینهٔ tint + متن تیرهٔ همان خانواده */
const STATUS_SOFT: Record<string, { bg: string; color: string }> = {
  pending: { bg: 'rgba(217,119,6,0.12)', color: '#92400e' },
  pending_payment: { bg: 'rgba(217,119,6,0.12)', color: '#92400e' },
  pending_accept: { bg: 'rgba(217,119,6,0.12)', color: '#92400e' },
  pending_review: { bg: 'rgba(217,119,6,0.12)', color: '#92400e' },
  pending_supply: { bg: 'rgba(217,119,6,0.12)', color: '#92400e' },
  draft: { bg: 'rgba(11,41,34,0.08)', color: '#43594f' },
  rejected: { bg: 'rgba(220,38,38,0.11)', color: '#991b1b' },
  failed: { bg: 'rgba(220,38,38,0.11)', color: '#991b1b' },
  suspended: { bg: 'rgba(220,38,38,0.11)', color: '#991b1b' },
  terminated: { bg: 'rgba(220,38,38,0.11)', color: '#991b1b' },
  cancelled: { bg: 'rgba(220,38,38,0.11)', color: '#991b1b' },
  expired: { bg: 'rgba(220,38,38,0.11)', color: '#991b1b' },
  active: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
  success: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
  delivered: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
  completed: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
  settled: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
  approved: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
  paid: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
  supplied: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
  ready: { bg: 'rgba(2,132,199,0.12)', color: '#075985' },
  assigned: { bg: 'rgba(2,132,199,0.12)', color: '#075985' },
  preparing: { bg: 'rgba(2,132,199,0.12)', color: '#075985' },
  accepted: { bg: 'rgba(2,132,199,0.12)', color: '#075985' },
  picked: { bg: 'rgba(2,132,199,0.12)', color: '#075985' },
  paused: { bg: 'rgba(180,83,9,0.10)', color: '#7c2d12' },
  ended: { bg: 'rgba(11,41,34,0.08)', color: '#43594f' },
  refunded: { bg: 'rgba(91,33,182,0.10)', color: '#5b21b6' },
  partially_refunded: { bg: 'rgba(91,33,182,0.10)', color: '#5b21b6' },
  open: { bg: 'rgba(217,119,6,0.12)', color: '#92400e' },
  resolved: { bg: 'rgba(5,150,105,0.12)', color: '#065f46' },
}

export function StatusChip({ status, small = false }: { status: string | null | undefined; small?: boolean }) {
  const soft = STATUS_SOFT[status ?? ''] ?? { bg: 'rgba(11,41,34,0.08)', color: '#43594f' }
  return (
    <Chip
      size={small ? 'small' : 'medium'}
      label={statusLabel(status)}
      sx={{ bgcolor: soft.bg, color: soft.color, fontWeight: 700 }}
    />
  )
}

export function PageHeader({ title, subtitle, action }: { title: string; subtitle?: ReactNode; action?: ReactNode }) {
  return (
    <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 2.8, flexWrap: 'wrap', gap: 1.5 }}>
      <Box sx={{ position: 'relative', pr: 2.2 }}>
        {/* میلهٔ گرادیانی تاکید (سمت راست در RTL) */}
        <Box sx={{
          position: 'absolute', right: 0, top: 7, bottom: 7, width: 3.5, borderRadius: 5,
          background: BRAND.gradientPrimary,
          boxShadow: '0 0 10px rgba(192,132,252,0.45)',
        }} />
        <Typography variant="h5" sx={{ fontSize: { xs: '1.12rem', md: '1.32rem' }, letterSpacing: -0.2, fontWeight: 700 }}>
          {title}
        </Typography>
        {subtitle && (
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5, maxWidth: 660 }}>{subtitle}</Typography>
        )}
      </Box>
      {action}
    </Stack>
  )
}

/** کارت آمار با آیکون گرادیانی و عدد گرادیانی — مشترک بین داشبوردها */
export function StatCard({ icon, label, value, tint = 'teal' }: {
  icon: ReactNode; label: string; value: number | string; tint?: 'teal' | 'amber'
}) {
  const { accent, brand } = useThemeMode()
  const bg = tint === 'amber'
    ? { background: BRAND.gradientAmber, boxShadow: '0 8px 22px rgba(217,119,6,0.28)' }
    : { background: BRAND.gradientPrimary, boxShadow: '0 8px 22px rgba(139,92,246,0.26)' }
  return (
    <Card sx={{
      flex: 1, minWidth: 168, transition: 'transform .2s ease, box-shadow .2s ease',
      '&:hover': { transform: 'translateY(-3px)', boxShadow: brand.shadowHover },
    }}>
      <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 2.4, px: 2.6 }}>
        <Box sx={{
          width: 48, height: 48, borderRadius: '15px', display: 'flex', alignItems: 'center',
          justifyContent: 'center', flexShrink: 0, color: '#fff', ...bg,
          '& svg': { fontSize: 24 },
        }}>{icon}</Box>
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="h4" sx={{ fontSize: '1.55rem', fontWeight: 900, lineHeight: 1.2, ...accent }}>
            {typeof value === 'number' ? value.toLocaleString('fa-IR') : value}
          </Typography>
          <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>{label}</Typography>
        </Box>
      </CardContent>
    </Card>
  )
}

export function LoadingBox() {
  return (
    <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
      <CircularProgress sx={{ color: BRAND.teal }} />
    </Box>
  )
}

export function ErrorBox({ message }: { message: string }) {
  return <Alert severity="error" sx={{ my: 2 }}>{message}</Alert>
}

export function EmptyBox({ title, hint }: { title: string; hint?: string }) {
  const { brand } = useThemeMode()
  return (
    <Box sx={{ textAlign: 'center', py: 8, color: 'text.secondary', animation: 'popIn .35s ease both' }}>
      <Box sx={{
        width: 84, height: 84, borderRadius: '50%', mx: 'auto', mb: 2.5,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        background: brand.gradientSoft,
        border: '1.5px dashed rgba(139,92,246,0.30)',
        boxShadow: '0 10px 30px rgba(139,92,246,0.12)',
        color: BRAND.tealDark, position: 'relative',
      }}>
        <InboxRounded sx={{ fontSize: 36 }} />
        <Box sx={{
          position: 'absolute', inset: -8, borderRadius: '50%',
          border: '1px solid rgba(13,148,136,0.14)',
        }} />
      </Box>
      <Typography variant="subtitle1" sx={{ color: 'text.primary', fontWeight: 800 }}>{title}</Typography>
      {hint && <Typography variant="body2" sx={{ mt: 1, maxWidth: 460, mx: 'auto' }}>{hint}</Typography>}
    </Box>
  )
}

export function PageContainer({ children, maxWidth = 'lg' }: { children: ReactNode; maxWidth?: 'sm' | 'md' | 'lg' | 'xl' }) {
  return (
    <Container
      maxWidth={maxWidth}
      sx={{
        py: { xs: 2, md: 3.5 }, px: { xs: 1.5, sm: 2.5 },
        animation: 'fadeUp .38s ease both',
      }}
    >
      {children}
    </Container>
  )
}

/** نمایش خطای query به‌صورت متن */
export function queryError(e: unknown): string {
  return e instanceof Error ? e.message : 'خطای نامشخص'
}
