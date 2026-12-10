/** عملیات فروشگاه برج (گره) — صف‌های دریافت/آمادهٔ تحویل/مغایرت/عودت برای اپراتور گره (v1.13).
 * اپراتور فقط گره‌های خودش را می‌بیند؛ رأی یا امتیازی ثبت نمی‌شود؛ کد دریافت = ثبت دریافت کالا.
 */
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
import { EmptyBox, LoadingBox, PageContainer, PageHeader, StatusChip } from '../../components/common'

interface MyNode { id: number; market_id: number; name: string; location_text: string | null; queue_counts: { receive: number; ready: number; in_progress: number } }
interface Group {
  id: number; seller_order_id: number; service: string; seq: number; status: string
  node: { id: number; name: string; location_text: string | null } | null
  items: { order_item_id: number; title: string; qty: number; total_price_rials: number }[]
  fee_rials: number; fee_payer: string | null; pickup_code: string | null
  cancel_reason: string | null; created_at: string
}
interface Movement { id: number; offer_id: number; owner_seller_profile_id: number; qty: number; qty_confirmed: number | null; shortage_qty: number; status: string; batch_ref: string | null; note: string | null; created_at: string }
interface Position { id: number; offer_id: number; owner_seller_profile_id: number; qty: number; quarantined_qty: number }
interface CustodyEvent { id: number; event_type: string; qty: number; offer_id: number; owner_seller_profile_id: number; note: string | null; created_at: string }

const EVENT_LABELS: Record<string, string> = {
  receive: 'دریافت', shortage: 'کسری', count: 'شمارش', return_to_owner: 'عودت به مالک',
  deliver_out: 'خروج با تحویل', quarantine: 'قرنطینه', release_quarantine: 'خروج از قرنطینه',
}

export default function NodeOpsPage() {
  const queryClient = useQueryClient()
  const [msg, setMsg] = useState<string | null>(null)
  const [nodeId, setNodeId] = useState<number | null>(null)
  const [tab, setTab] = useState(0)
  const [confirmQty, setConfirmQty] = useState<Record<number, string>>({})
  const [codes, setCodes] = useState<Record<number, string>>({})

  const mineQ = useQuery({
    queryKey: ['my-nodes'],
    queryFn: () => api<{ items: MyNode[] }>('/nodes/mine'),
  })
  const node = nodeId ?? mineQ.data?.items?.[0]?.id ?? null

  const groupsQ = useQuery({
    queryKey: ['node-groups', node],
    queryFn: () => api<{ items: Group[] }>(`/nodes/${node}/groups`),
    enabled: !!node,
  })
  const receiveQ = useQuery({
    queryKey: ['node-receive', node],
    queryFn: () => api<{ items: Movement[] }>(`/nodes/${node}/movements?status=in_transit`),
    enabled: !!node,
  })
  const stockQ = useQuery({
    queryKey: ['node-stock', node],
    queryFn: () => api<{ positions: Position[]; recent_events: CustodyEvent[] }>(`/nodes/${node}/stock`),
    enabled: !!node,
  })

  const act = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) => api(path, { body: body ?? {} }),
    onSuccess: () => {
      setMsg(null)
      queryClient.invalidateQueries({ queryKey: ['node-groups'] })
      queryClient.invalidateQueries({ queryKey: ['node-receive'] })
      queryClient.invalidateQueries({ queryKey: ['node-stock'] })
      queryClient.invalidateQueries({ queryKey: ['my-nodes'] })
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (mineQ.isLoading) return <LoadingBox />
  const nodes = mineQ.data?.items ?? []
  if (nodes.length === 0) {
    return (
      <PageContainer maxWidth="md">
        <PageHeader title="عملیات فروشگاه برج" subtitle="پنل اپراتور گره" />
        <EmptyBox title="شما اپراتور هیچ گره‌ای نیستید" hint="مدیر برج باید حساب شخصی شما را به‌عنوان اپراتور گره تخصیص دهد." />
      </PageContainer>
    )
  }

  const groups = groupsQ.data?.items ?? []
  const pending = groups.filter((g) => ['pending', 'preparing'].includes(g.status))
  const ready = groups.filter((g) => g.status === 'ready')

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="عملیات فروشگاه برج" subtitle="صف‌های کاری گره — دریافت، آمادهٔ تحویل، مغایرت و عودت" />
      {msg && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setMsg(null)}>{msg}</Alert>}

      {nodes.length > 1 && (
        <TextField select size="small" fullWidth sx={{ mb: 2 }} label="گره"
          value={String(node ?? '')}
          onChange={(e) => setNodeId(Number(e.target.value))}>
          {nodes.map((n) => (
            <MenuItem key={n.id} value={String(n.id)}>
              {`${n.name} — دریافت: ${n.queue_counts.receive.toLocaleString('fa-IR')} / آمادهٔ تحویل: ${n.queue_counts.ready.toLocaleString('fa-IR')}`}
            </MenuItem>
          ))}
        </TextField>
      )}

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label={`صف دریافت (${receiveQ.data?.items.length ?? 0})`} />
        <Tab label={`آمادهٔ تحویل (${ready.length})`} />
        <Tab label={`در جریان (${pending.length})`} />
        <Tab label="موجودی و نگهداری" />
      </Tabs>

      {tab === 0 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            {(receiveQ.data?.items ?? []).length === 0 && (
              <Typography variant="body2" color="text.secondary">ارسال در راهی وجود ندارد.</Typography>
            )}
            {(receiveQ.data?.items ?? []).map((m) => (
              <Box key={m.id} sx={{ py: 1.2, borderBottom: '1px dashed', borderColor: 'divider' }}>
                <Stack direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap>
                  <Typography variant="body2" fontWeight={700}>
                    ارسال #{m.id.toLocaleString('fa-IR')} — {m.qty.toLocaleString('fa-IR')} عدد از عرضهٔ #{m.offer_id.toLocaleString('fa-IR')}
                    {m.batch_ref ? ` (بچ ${m.batch_ref})` : ''}
                  </Typography>
                  <Chip size="small" label={`مالک: فروشندهٔ #${m.owner_seller_profile_id.toLocaleString('fa-IR')}`} />
                </Stack>
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ mt: 1 }} alignItems={{ sm: 'center' }}>
                  <TextField size="small" type="number" label="تعداد دریافت‌شده"
                    value={confirmQty[m.id] ?? String(m.qty)}
                    onChange={(e) => setConfirmQty((s) => ({ ...s, [m.id]: e.target.value }))}
                    sx={{ width: { sm: 180 } }} />
                  <Button variant="contained" size="small"
                    onClick={() => act.mutate({
                      path: `/nodes/${node}/movements/${m.id}/confirm`,
                      body: { qty_received: Number(confirmQty[m.id] ?? m.qty) },
                    })}>
                    تأیید دریافت
                  </Button>
                  <Button variant="outlined" color="error" size="small"
                    onClick={() => act.mutate({
                      path: `/nodes/${node}/movements/${m.id}/reject`,
                      body: { note: 'رد دریافت توسط اپراتور' },
                    })}>
                    رد و برگشت
                  </Button>
                </Stack>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                  اگر تعداد کمتر از ارسال باشد، کسری در رویدادهای نگهداری ثبت و به فروشنده اطلاع داده می‌شود — بدون هیچ جریمهٔ خودکار.
                </Typography>
              </Box>
            ))}
          </CardContent>
        </Card>
      )}

      {tab === 1 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            {ready.length === 0 && (
              <Typography variant="body2" color="text.secondary">بخشی آمادهٔ تحویل نیست.</Typography>
            )}
            {ready.map((g) => (
              <Box key={g.id} sx={{ py: 1.2, borderBottom: '1px dashed', borderColor: 'divider' }}>
                <Stack direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap>
                  <Typography variant="body2" fontWeight={700}>
                    گروه #{g.id.toLocaleString('fa-IR')} — {g.items.map((i) => `${i.title} × ${i.qty.toLocaleString('fa-IR')}`).join(' ، ')}
                  </Typography>
                  <StatusChip status={g.status} small />
                </Stack>
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ mt: 1 }} alignItems={{ sm: 'center' }}>
                  <TextField size="small" label="کد دریافت از خریدار" dir="ltr"
                    value={codes[g.id] ?? ''}
                    onChange={(e) => setCodes((s) => ({ ...s, [g.id]: e.target.value }))}
                    sx={{ width: { sm: 220 } }} />
                  <Button variant="contained" size="small"
                    disabled={!codes[g.id]}
                    onClick={() => act.mutate({
                      path: `/nodes/${node}/groups/${g.id}/deliver`, body: { code: codes[g.id] },
                    })}>
                    ثبت تحویل
                  </Button>
                  <Button variant="outlined" color="warning" size="small"
                    onClick={() => act.mutate({
                      path: `/nodes/${node}/groups/${g.id}/fail`,
                      body: { reason: 'خریدار مراجعه نکرد — ثبت در صف مغایرت' },
                    })}>
                    شکست تحویل
                  </Button>
                </Stack>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                  ثبت کد یعنی «دریافت شد»؛ خریدار همچنان حق ثبت اختلاف دربارهٔ کسری یا عیب را دارد.
                </Typography>
              </Box>
            ))}
          </CardContent>
        </Card>
      )}

      {tab === 2 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            {pending.length === 0 && (
              <Typography variant="body2" color="text.secondary">گروهی در جریان نیست.</Typography>
            )}
            {pending.map((g) => (
              <Stack key={g.id} direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap sx={{ py: 1 }}>
                <Typography variant="body2">
                  گروه #{g.id.toLocaleString('fa-IR')} — {g.items.map((i) => `${i.title} × ${i.qty.toLocaleString('fa-IR')}`).join(' ، ')}
                </Typography>
                <Stack direction="row" spacing={1} alignItems="center">
                  <StatusChip status={g.status} small />
                  <Button size="small" variant="outlined"
                    onClick={() => act.mutate({ path: `/nodes/${node}/groups/${g.id}/ready` })}>
                    {g.status === 'pending' ? 'شروع آماده‌سازی' : 'آمادهٔ تحویل + صدور کد'}
                  </Button>
                </Stack>
              </Stack>
            ))}
          </CardContent>
        </Card>
      )}

      {tab === 3 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography fontWeight={800} sx={{ mb: 1 }}>موجودی نزد این گره (مالکیت: فروشنده)</Typography>
            {(stockQ.data?.positions ?? []).length === 0 && (
              <Typography variant="body2" color="text.secondary">موقعیت نگهداری‌ای وجود ندارد.</Typography>
            )}
            {(stockQ.data?.positions ?? []).map((p) => (
              <Box key={p.id} sx={{ py: 1, borderBottom: '1px dashed', borderColor: 'divider' }}>
                <Stack direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap>
                  <Typography variant="body2">
                    عرضهٔ #{p.offer_id.toLocaleString('fa-IR')} — مالک: فروشندهٔ #{p.owner_seller_profile_id.toLocaleString('fa-IR')} — {p.qty.toLocaleString('fa-IR')} عدد
                    {p.quarantined_qty > 0 && <Chip size="small" color="warning" sx={{ mx: 1 }}
                      label={`قرنطینه: ${p.quarantined_qty.toLocaleString('fa-IR')}`} />}
                  </Typography>
                  <Stack direction="row" spacing={1}>
                    <Button size="small" variant="outlined"
                      onClick={() => act.mutate({ path: `/nodes/${node}/stock/${p.id}/return`, body: { qty: p.qty, note: 'عودت کامل به مالک' } })}>
                      عودت همه
                    </Button>
                    {p.qty > 0 && (
                      <Button size="small" variant="outlined" color="warning"
                        onClick={() => act.mutate({ path: `/nodes/${node}/stock/${p.id}/quarantine`, body: { qty: p.qty, note: 'کالای مشکوک تا بررسی' } })}>
                        قرنطینه
                      </Button>
                    )}
                    {p.quarantined_qty > 0 && (
                      <Button size="small" variant="contained"
                        onClick={() => act.mutate({ path: `/nodes/${node}/stock/${p.id}/quarantine`, body: { qty: p.quarantined_qty, release: true } })}>
                        خروج از قرنطینه
                      </Button>
                    )}
                  </Stack>
                </Stack>
              </Box>
            ))}

            <Divider sx={{ my: 1.5 }} />
            <Typography fontWeight={800} sx={{ mb: 1 }}>رویدادهای اخیر نگهداری</Typography>
            {(stockQ.data?.recent_events ?? []).length === 0 && (
              <Typography variant="body2" color="text.secondary">رویدادی ثبت نشده است.</Typography>
            )}
            {(stockQ.data?.recent_events ?? []).map((e) => (
              <Stack key={e.id} direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap sx={{ py: 0.5 }}>
                <Typography variant="caption">
                  {EVENT_LABELS[e.event_type] ?? e.event_type} — عرضهٔ #{e.offer_id.toLocaleString('fa-IR')} — {e.qty.toLocaleString('fa-IR')}
                  {e.note ? ` — ${e.note}` : ''}
                </Typography>
              </Stack>
            ))}
          </CardContent>
        </Card>
      )}
    </PageContainer>
  )
}
