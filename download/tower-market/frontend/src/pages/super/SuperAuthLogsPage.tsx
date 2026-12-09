/** گزارش لاگ ورود و خروج — ابرمدیر: رویدادهای احراز هویت با کاربر، IP و جزئیات (v1.12) */
import Box from '@mui/material/Box'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import HistoryEduRounded from '@mui/icons-material/HistoryEduRounded'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { ErrorBox, FaDate, LoadingBox, PageContainer, PageHeader } from '../../components/common'

interface AuthLogRow {
  id: number; action: string; actor_id: number | null
  actor_name: string | null; actor_phone: string | null
  detail: Record<string, unknown> | null; ip: string | null; created_at: string
}

const ACTION_FA: Record<string, { label: string; color: 'success' | 'error' | 'info' }> = {
  'auth.login': { label: 'ورود موفق', color: 'success' },
  'auth.login_failed': { label: 'ورود ناموفق', color: 'error' },
  'auth.logout': { label: 'خروج', color: 'info' },
}

export default function SuperAuthLogsPage() {
  const [action, setAction] = useState<string | undefined>(undefined)
  const [q, setQ] = useState('')
  const [searched, setSearched] = useState('')

  const logsQ = useQuery({
    queryKey: ['super-auth-logs', action, searched],
    queryFn: () => api<{ total: number; actions: string[]; items: AuthLogRow[] }>(
      `/admin/auth-logs?page=1&page_size=60`
      + (action ? `&action=${action}` : '')
      + (searched ? `&q=${encodeURIComponent(searched)}` : '')),
  })

  const tabFromAction = (a: string | undefined): number => {
    if (!a) return 0
    return (logsQ.data?.actions ?? []).indexOf(a) + 1
  }

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="لاگ ورود و خروج سامانه"
        subtitle="رویدادهای احراز هویت: ورود موفق، تلاش ناموفق و خروج — با زمان، کاربر و IP."
        action={<Chip icon={<HistoryEduRounded />}
          label={`${logsQ.data?.total?.toLocaleString('fa-IR') ?? '…'} رویداد`} variant="outlined"
          sx={{ fontWeight: 700 }} />} />

      <Tabs value={action ? tabFromAction(action) : 0}
        onChange={(_, v) => setAction(v === 0 ? undefined : (logsQ.data?.actions ?? [])[v - 1])}
        sx={{ mb: 2 }} variant="scrollable" scrollButtons="auto">
        <Tab label="همه" />
        {(logsQ.data?.actions ?? []).map((a) => (
          <Tab key={a} label={ACTION_FA[a]?.label ?? a} />
        ))}
      </Tabs>

      <Stack direction="row" spacing={1.2} sx={{ mb: 2 }}>
        <TextField size="small" fullWidth label="جست‌وجو با شماره یا نام کاربر" value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') setSearched(q) }} />
        <Box component="button" onClick={() => setSearched(q)}
          sx={{ px: 2.4, border: '1px solid', borderColor: 'primary.main', borderRadius: 2.5, cursor: 'pointer', bgcolor: 'transparent', color: 'primary.main', fontWeight: 700 }}>
          جست‌وجو
        </Box>
      </Stack>

      {logsQ.isLoading && <LoadingBox />}
      {logsQ.isError && <ErrorBox message={String(logsQ.error)} />}
      <Stack spacing={0.9}>
        {(logsQ.data?.items ?? []).map((l) => {
          const meta = ACTION_FA[l.action] ?? { label: l.action, color: 'info' as const }
          return (
            <Card key={l.id}>
              <CardContent sx={{ py: 1.3, px: 2, display: 'flex', alignItems: 'center', gap: 1.5, flexWrap: 'wrap' }}>
                <Chip size="small" color={meta.color} label={meta.label} />
                <Box sx={{ flex: 1, minWidth: 180 }}>
                  <Typography variant="body2" fontWeight={700}>
                    {l.actor_name ?? (String(l.detail?.phone_masked ?? '') || 'کاربر ناشناس')}
                    {l.actor_phone ? <span style={{ opacity: 0.65, fontWeight: 500 }} dir="ltr"> — {l.actor_phone}</span> : null}
                  </Typography>
                  {l.detail?.ip || l.ip ? (
                    <Typography variant="caption" color="text.secondary" dir="ltr" sx={{ display: 'block' }}>
                      IP: {String(l.detail?.ip ?? l.ip ?? '—')}
                    </Typography>
                  ) : null}
                </Box>
                <Typography variant="caption" color="text.secondary">
                  <FaDate value={l.created_at} withTime />
                </Typography>
              </CardContent>
            </Card>
          )
        })}
        {(logsQ.data?.items ?? []).length === 0 && !logsQ.isLoading
          && <Typography variant="caption" color="text.secondary">رویدادی یافت نشد.</Typography>}
      </Stack>
    </PageContainer>
  )
}
