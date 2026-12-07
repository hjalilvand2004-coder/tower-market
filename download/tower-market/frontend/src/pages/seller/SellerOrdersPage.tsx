/** سفارش‌های دریافتی فروشنده (و نمایندهٔ تحویل) — پذیرش، آماده‌سازی، تحویل با کد */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Divider from '@mui/material/Divider'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Paged, SellerOrder } from '../../api/types'
import { ErrorBox, LoadingBox, Money, PageContainer, PageHeader, StatusChip, FaDate } from '../../components/common'
import { DELIVERY_METHOD_LABELS, statusLabel } from '../../lib/format'

const TAB_STATUS = ['pending_accept', 'accepted', 'preparing', 'ready', 'delivered', 'rejected', 'cancelled']

function SubOrderCard({ sub, isAgent }: { sub: SellerOrder; isAgent: boolean }) {
  const queryClient = useQueryClient()
  const [code, setCode] = useState('')
  const [msg, setMsg] = useState<string | null>(null)

  const act = useMutation({
    mutationFn: ({ suffix, body }: { suffix: string; body?: object }) =>
      api(`/seller/orders/${sub.id}/${suffix}`, { body: body ?? {} }),
    onSuccess: () => { setMsg(null); queryClient.invalidateQueries({ queryKey: ['seller-orders'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const delivery = sub.delivery
  const contactVisible = orderPaid(sub)

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}>
          <Typography fontWeight={700} dir="ltr">{sub.sub_number}</Typography>
          <Stack direction="row" spacing={1} alignItems="center">
            <FaDate value={sub.created_at} />
            <StatusChip status={sub.status} />
            <Money value={sub.total_rials} bold />
          </Stack>
        </Stack>

        <Divider sx={{ my: 1.5 }} />
        {sub.items.map((it) => (
          <Stack key={it.id} direction="row" justifyContent="space-between" flexWrap="wrap" gap={0.5} sx={{ py: 0.5 }}>
            <Typography variant="body2">
              {it.title} × {it.qty.toLocaleString('fa-IR')}
              {it.supply_status !== 'auto_reserve' && (
                <Chip size="small" sx={{ mx: 1 }} label={statusLabel(it.supply_status)}
                  color={it.supply_status === 'failed' ? 'error' : 'default'} />
              )}
            </Typography>
            <Typography variant="body2"><Money value={it.total_price_rials} /></Typography>
          </Stack>
        ))}

        {delivery && (
          <Alert severity="info" sx={{ mt: 1.5 }}>
            تحویل: {DELIVERY_METHOD_LABELS[delivery.method] ?? delivery.method}
            {contactVisible && delivery.unit_number ? ` — واحد ${delivery.unit_number}` : ''}
            {contactVisible && delivery.contact_name ? ` — ${delivery.contact_name}` : ''}
            {contactVisible && delivery.contact_phone ? ` (${delivery.contact_phone})` : ''}
            {delivery.slot ? ` — ${delivery.slot}` : ''}
          </Alert>
        )}
        {!contactVisible && delivery && (
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
            اطلاعات تماس خریدار پس از پرداخت نمایش داده می‌شود.
          </Typography>
        )}
        {sub.buyer_note && <Typography variant="body2" sx={{ mt: 1 }}>یادداشت خریدار: {sub.buyer_note}</Typography>}
        {sub.close_reason && <Alert severity="warning" sx={{ mt: 1 }}>{sub.close_reason}</Alert>}

        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 2 }}>
          {!isAgent && sub.status === 'pending_accept' && (
            <>
              <Button variant="contained" onClick={() => act.mutate({ suffix: 'accept' })}>پذیرش</Button>
              <Button variant="outlined" color="error"
                onClick={() => act.mutate({ suffix: 'reject', body: { reason: 'امکان انجام سفارش نیست' } })}>
                رد
              </Button>
            </>
          )}
          {!isAgent && sub.status === 'accepted' && (
            <>
              <Button variant="outlined" onClick={() => act.mutate({ suffix: 'preparing' })}>شروع آماده‌سازی</Button>
              <Button variant="contained" onClick={() => act.mutate({ suffix: 'ready' })}>آمادهٔ تحویل</Button>
            </>
          )}
          {!isAgent && sub.status === 'preparing' && (
            <Button variant="contained" onClick={() => act.mutate({ suffix: 'ready' })}>آمادهٔ تحویل</Button>
          )}
          {sub.status === 'ready' && (
            <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
              <TextField size="small" label="کد تحویل از خریدار" dir="ltr" value={code}
                onChange={(e) => setCode(e.target.value)} sx={{ width: 200 }} />
              <Button variant="contained" color="success"
                onClick={() => act.mutate({ suffix: 'deliver', body: { code } })}>
                تأیید تحویل
              </Button>
              <Button variant="outlined" color="warning"
                onClick={() => act.mutate({ suffix: 'delivery-fail', body: { reason: 'خریدار در دسترس نبود' } })}>
                عدم موفقیت تحویل
              </Button>
            </Stack>
          )}
          {isAgent && sub.status === 'ready' && delivery?.method === 'agent' && (
            <>
              <Button variant="outlined" onClick={() => act.mutate({ suffix: 'delivery-fail', body: { reason: 'عدم امکان تحویل' } })}>
                ثبت عدم موفقیت
              </Button>
            </>
          )}
        </Stack>
        {msg && <Alert severity="error" sx={{ mt: 1.5 }}>{msg}</Alert>}
      </CardContent>
    </Card>
  )
}

function orderPaid(sub: SellerOrder): boolean {
  // پس از پذیرش، سفارش پرداخت‌شده است (جریان نرمال)؛ اطلاعات تماس نمایش داده شود
  return ['accepted', 'preparing', 'ready', 'delivered'].includes(sub.status)
}

export default function SellerOrdersPage({ agent = false }: { agent?: boolean }) {
  const queryClient = useQueryClient()
  const [tab, setTab] = useState(0)
  const status = TAB_STATUS[tab]

  const q = useQuery({
    queryKey: ['seller-orders', status, agent],
    queryFn: agent
      ? () => api<Paged<SellerOrder>>('/agent/deliveries')
      : () => api<Paged<SellerOrder>>(`/seller/orders?page=1&page_size=50&status=${status}`),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  const items = agent ? q.data!.items.filter((s) => s.delivery?.method === 'agent') : q.data!.items

  return (
    <PageContainer maxWidth="lg">
      <PageHeader
        title={agent ? 'تحویل‌های تخصیص‌یافته' : 'سفارش‌های دریافتی'}
        subtitle={agent
          ? 'فقط سفارش‌های روش «نماینده» که آمادهٔ تحویل‌اند؛ کد تحویل را از خریدار بگیرید.'
          : 'هر زیرسفارش مستقل است؛ پذیرش، آماده‌سازی و تحویل جدا انجام می‌شود.'}
      />
      {!agent && (
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }} variant="scrollable" scrollButtons="auto">
          {TAB_STATUS.map((s) => <Tab key={s} label={statusLabel(s)} />)}
        </Tabs>
      )}
      {items.length === 0 && <Box sx={{ py: 6, textAlign: 'center', color: 'text.secondary' }}>موردی نیست.</Box>}
      {items.map((s) => <SubOrderCard key={s.id} sub={s} isAgent={agent} />)}
    </PageContainer>
  )
}
