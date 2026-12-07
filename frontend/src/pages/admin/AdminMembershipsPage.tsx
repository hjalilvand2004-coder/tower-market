/** بررسی عضویت‌ها: تأیید/رد/تعلیق/خاتمه */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Membership, Paged } from '../../api/types'
import { EmptyBox, FaDate, ErrorBox, LoadingBox, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { statusLabel } from '../../lib/format'
import { useAuth } from '../../state/auth'

const TAB_STATUS = ['pending', 'active', 'suspended', 'rejected', 'terminated']

export default function AdminMembershipsPage() {
  const { activeMarket } = useAuth()
  const queryClient = useQueryClient()
  const [tab, setTab] = useState(0)
  const [msg, setMsg] = useState<string | null>(null)
  const status = TAB_STATUS[tab]

  const q = useQuery({
    queryKey: ['admin-memberships', status],
    queryFn: () => api<Paged<Membership>>(
      `/markets/${activeMarket?.market_id}/admin/membership-requests?page=1&page_size=100&status=${status}`),
    enabled: !!activeMarket,
  })

  const act = useMutation({
    mutationFn: ({ id, action }: { id: number; action: string }) =>
      api(`/markets/${activeMarket?.market_id}/admin/memberships/${id}/${action}`, { body: {} }),
    onSuccess: () => { setMsg(null); queryClient.invalidateQueries({ queryKey: ['admin-memberships'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="بررسی عضویت‌ها" subtitle="تأیید سکونت، تعلیق یا خاتمهٔ عضویت؛ سوابق سفارش‌ها حفظ می‌شود." />
      {msg && <Alert severity="error" sx={{ mb: 2 }}>{msg}</Alert>}
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }} variant="scrollable" scrollButtons="auto">
        {TAB_STATUS.map((s) => <Tab key={s} label={<span>{statusLabel(s)}{s === TAB_STATUS[tab] ? '' : ''}</span>} />)}
      </Tabs>
      {q.data!.items.length === 0 && <EmptyBox title="موردی در این وضعیت نیست" />}
      <Stack spacing={2}>
        {q.data!.items.map((m) => (
          <Card key={m.id}>
            <CardContent sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
              <Stack sx={{ flexGrow: 1, minWidth: 220 }}>
                <Typography fontWeight={700}>{m.full_name}</Typography>
                <Typography variant="body2" color="text.secondary">
                  واحد {m.unit_number ?? '—'} — درخواست: <FaDate value={m.requested_at} withTime={false} />
                </Typography>
              </Stack>
              <StatusChip status={m.status} />
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                {m.status === 'pending' && (
                  <>
                    <Button size="small" variant="contained" color="success"
                      onClick={() => act.mutate({ id: m.id, action: 'approve' })}>تأیید</Button>
                    <Button size="small" variant="outlined" color="error"
                      onClick={() => act.mutate({ id: m.id, action: 'reject' })}>رد</Button>
                  </>
                )}
                {m.status === 'active' && (
                  <>
                    <Button size="small" variant="outlined" color="warning"
                      onClick={() => act.mutate({ id: m.id, action: 'suspend' })}>تعلیق</Button>
                    <Button size="small" variant="outlined" color="error"
                      onClick={() => act.mutate({ id: m.id, action: 'terminate' })}>خاتمه</Button>
                  </>
                )}
                {['suspended', 'terminated'].includes(m.status) && (
                  <Button size="small" variant="outlined"
                    onClick={() => act.mutate({ id: m.id, action: 'suspend' })}>فعال‌سازی مجدد</Button>
                )}
              </Stack>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </PageContainer>
  )
}
