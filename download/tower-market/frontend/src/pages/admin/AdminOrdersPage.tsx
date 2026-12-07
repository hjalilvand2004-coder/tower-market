/** سفارش‌های بازار (مدیر برج) */
import Alert from '@mui/material/Alert'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import Button from '@mui/material/Button'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Order, Paged, Settlement } from '../../api/types'
import { EmptyBox, FaDate, ErrorBox, LoadingBox, Money, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { statusLabel } from '../../lib/format'
import { useAuth } from '../../state/auth'

const TAB_STATUS = ['paid', 'processing', 'completed', 'pending_payment', 'cancelled', 'expired']

function SettlementsSection() {
  const { activeMarket } = useAuth()
  const queryClient = useQueryClient()
  const [msg, setMsg] = useState<string | null>(null)
  const q = useQuery({
    queryKey: ['admin-settlements'],
    queryFn: () => api<{ items: Settlement[] }>(
      `/markets/${activeMarket?.market_id}/admin/settlements?status=pending`),
    enabled: !!activeMarket,
  })
  const settle = useMutation({
    mutationFn: (id: number) =>
      api(`/markets/${activeMarket?.market_id}/admin/settlements/${id}/settle`, { body: {} }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-settlements'] }),
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return null
  return (
    <Stack sx={{ mt: 4 }}>
      <Typography variant="subtitle1" sx={{ mb: 1 }}>تسویه‌های در انتظار</Typography>
      {msg && <Alert severity="error" sx={{ mb: 1 }}>{msg}</Alert>}
      {(q.data?.items ?? []).length === 0 && (
        <Typography variant="body2" color="text.secondary">تسویهٔ در انتظاری نیست.</Typography>
      )}
      {(q.data?.items ?? []).map((s) => (
        <Card key={s.id} sx={{ mb: 1 }}>
          <CardContent sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center', py: 1.25 }}>
            <Typography variant="body2">زیرسفارش #{s.seller_order_id.toLocaleString('fa-IR')}</Typography>
            <Money value={s.gross_rials} />
            <Typography variant="body2">کارمزد: <Money value={s.commission_rials} /></Typography>
            <Typography variant="body2">خالص: <Money value={s.net_rials} bold /></Typography>
            <Button size="small" variant="contained" onClick={() => settle.mutate(s.id)}>
              ثبت تسویه
            </Button>
          </CardContent>
        </Card>
      ))}
    </Stack>
  )
}

export default function AdminOrdersPage() {
  const { activeMarket } = useAuth()
  const [tab, setTab] = useState(0)
  const status = TAB_STATUS[tab]

  const q = useQuery({
    queryKey: ['admin-orders', status],
    queryFn: () => api<Paged<Order>>(
      `/markets/${activeMarket?.market_id}/admin/orders?page=1&page_size=50&status=${status}`),
    enabled: !!activeMarket,
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="سفارش‌های بازار" subtitle="مشاهده برای رسیدگی به اختلافات؛ اطلاعات تماس فقط در حد نیاز عملیاتی." />
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }} variant="scrollable" scrollButtons="auto">
        {TAB_STATUS.map((s) => <Tab key={s} label={statusLabel(s)} />)}
      </Tabs>
      {q.data!.items.length === 0 && <EmptyBox title="سفارشی در این وضعیت نیست" />}
      <Stack spacing={2}>
        {q.data!.items.map((o) => (
          <Card key={o.id}>
            <CardContent sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
              <Stack sx={{ flexGrow: 1, minWidth: 200 }}>
                <Typography fontWeight={700} dir="ltr">{o.order_number}</Typography>
                <Typography variant="body2" color="text.secondary">
                  {o.buyer?.full_name ?? '—'} — <FaDate value={o.created_at} withTime={false} /> — {o.seller_orders.length.toLocaleString('fa-IR')} فروشنده
                </Typography>
              </Stack>
              <StatusChip status={o.status} />
              <StatusChip status={o.payment?.status} small />
              <Money value={o.total_rials} bold />
            </CardContent>
          </Card>
        ))}
      </Stack>
      <SettlementsSection />
    </PageContainer>
  )
}
