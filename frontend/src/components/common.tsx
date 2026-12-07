/** کامپوننت‌های مشترک — پول، تاریخ شمسی، وضعیت، حالت‌های بارگذاری/خطا/خالی */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import Container from '@mui/material/Container'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import type { ReactNode } from 'react'
import { STATUS_COLORS, statusLabel, toman, faDate } from '../lib/format'

export function Money({ value, bold = false, sx }: { value: number | null | undefined; bold?: boolean; sx?: object }) {
  return (
    <Typography component="span" sx={{ fontWeight: bold ? 700 : 400, whiteSpace: 'nowrap', ...sx }}>
      {toman(value)}
    </Typography>
  )
}

export function FaDate({ value, withTime = true }: { value: string | null | undefined; withTime?: boolean }) {
  return <span>{faDate(value, withTime)}</span>
}

export function StatusChip({ status, small = false }: { status: string | null | undefined; small?: boolean }) {
  return (
    <Chip
      size={small ? 'small' : 'medium'}
      label={statusLabel(status)}
      color={STATUS_COLORS[status ?? ''] ?? 'default'}
      variant={STATUS_COLORS[status ?? ''] === 'default' ? 'outlined' : 'filled'}
    />
  )
}

export function PageHeader({ title, subtitle, action }: { title: string; subtitle?: ReactNode; action?: ReactNode }) {
  return (
    <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 2, flexWrap: 'wrap', gap: 1 }}>
      <Box>
        <Typography variant="h6">{title}</Typography>
        {subtitle && <Typography variant="body2" color="text.secondary">{subtitle}</Typography>}
      </Box>
      {action}
    </Stack>
  )
}

export function LoadingBox() {
  return (
    <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
      <CircularProgress />
    </Box>
  )
}

export function ErrorBox({ message }: { message: string }) {
  return <Alert severity="error" sx={{ my: 2 }}>{message}</Alert>
}

export function EmptyBox({ title, hint }: { title: string; hint?: string }) {
  return (
    <Box sx={{ textAlign: 'center', py: 8, color: 'text.secondary' }}>
      <Typography variant="subtitle1">{title}</Typography>
      {hint && <Typography variant="body2" sx={{ mt: 1 }}>{hint}</Typography>}
    </Box>
  )
}

export function PageContainer({ children, maxWidth = 'lg' }: { children: ReactNode; maxWidth?: 'sm' | 'md' | 'lg' | 'xl' }) {
  return (
    <Container maxWidth={maxWidth} sx={{ py: { xs: 2, md: 3 }, px: { xs: 1.5, sm: 2 } }}>
      {children}
    </Container>
  )
}

/** نمایش خطای query به‌صورت متن */
export function queryError(e: unknown): string {
  return e instanceof Error ? e.message : 'خطای نامشخص'
}
