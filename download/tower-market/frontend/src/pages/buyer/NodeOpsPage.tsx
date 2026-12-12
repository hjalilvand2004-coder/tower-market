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
import ScheduleRounded from '@mui/icons-material/ScheduleRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import { EmptyBox, LoadingBox, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { faDate } from '../../lib/format'

interface MyNode { id: number; market_id: number; name: string; location_text: string | null; queue_counts: { receive: number; ready: number; in_progress: number } }
interface Group {
  id: number; seller_order_id: number; service: string; seq: number; status: string
  node: { id: number; name: string; location_text: string | null } | null
  items: { order_item_id: number; title: string; qty: number; total_price_rials: number }[]
  fee_rials: number; fee_payer: string | null; pickup_code: string | null
  cancel_reason: string | null; created_at: string
  due_at: string | null
}
interface Movement { id: number; offer_id: number; owner_seller_profile_id: number; qty: number; qty_confirmed: number | null; shortage_qty: number; status: string; batch_ref: string | null; note: string | null; created_at: string }
interface Position { id: number; offer_id: number; owner_seller_profile_id: number; qty: number; quarantined_qty: number }
interface CustodyEvent { id: number; event_type: string; qty: number; offer_id: number; owner_seller_profile_id: number; note: string | null; created_at: string }
/* بازهٔ دریافت با ظرفیت واقعی — وعدهٔ تحویل خریدار بر همین مبناست (v1.15) */
interface PickupWindow { id: number; node_id: number; starts_at: string; ends_at: string; capacity: number; capacity_left: number; is_active: boolean; note: string | null }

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
  const windowsQ = useQuery({
    queryKey: ['node-windows', node],
    queryFn: () => api<{ items: PickupWindow[] }>(`/nodes/${node}/windows?include_past=true`),
    enabled: !!node,
  })
  const [winStart, setWinStart] = useState('')
  const [winEnd, setWinEnd] = useState('')
  const [winCap, setWinCap] = useState('12')
  const [winNote, setWinNote] = useState('')

  const act = useMutation({
    mutationFn: ({ path, body, method }: { path: string; body?: object; method?: 'PATCH' }) =>
      api(path, { body: body ?? {}, method }),
    onSuccess: () => {
      setMsg(null)
      queryClient.invalidateQueries({ queryKey: ['node-groups'] })
      queryClient.invalidateQueries({ queryKey: ['node-receive'] })
      queryClient.invalidateQueries({ queryKey: ['node-stock'] })
      queryClient.invalidateQueries({ queryKey: ['node-windows'] })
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
  /* چهار صف عملیاتی سند: در انتظار دریافت، آمادهٔ تحویل، مانده بیش از مهلت، مغایرت (v1.15) */
  const nowMs = Date.now()
  const overdue = pending.filter((g) => g.due_at && new Date(g.due_at).getTime() < nowMs)
  const discrepancies = (stockQ.data?.recent_events ?? [])
    .filter((e) => ['shortage', 'count'].includes(e.event_type))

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

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }} variant="scrollable" allowScrollButtonsMobile>
        <Tab label={`در انتظار دریافت (${receiveQ.data?.items.length ?? 0})`} />
        <Tab label={`آمادهٔ تحویل (${ready.length})`} />
        <Tab label={`در جریان (${pending.length})`} />
        <Tab label={`مانده بیش از مهلت (${overdue.length})`} />
        <Tab label={`مغایرت (${discrepancies.length})`} />
        <Tab label="موجودی و نگهداری" />
        <Tab label="بازه‌های دریافت" />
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

      {/* ── صف ۳: مانده بیش از مهلت — هر اسکن به یک کار مشخص منجر می‌شود ── */}
      {tab === 3 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Alert severity="warning" sx={{ mb: 1.5 }}>
              این گروه‌ها از موعد وعده‌داده‌شده گذشته‌اند. کار مشخص: آماده‌سازی و اعلام، یا ثبت
              شکست با دلیل تا خریدار مسیر جایگزین/بازپرداخت را انتخاب کند.
            </Alert>
            {overdue.length === 0 && (
              <Typography variant="body2" color="text.secondary">موردی از موعد گذشته است — عالی!</Typography>
            )}
            {overdue.map((g) => (
              <Box key={g.id} sx={{ py: 1.2, borderBottom: '1px dashed', borderColor: 'divider' }}>
                <Stack direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap>
                  <Typography variant="body2" fontWeight={700}>
                    گروه #{g.id.toLocaleString('fa-IR')} — {g.items.map((i) => `${i.title} × ${i.qty.toLocaleString('fa-IR')}`).join(' ، ')}
                  </Typography>
                  <Chip size="small" icon={<ScheduleRounded />} color="warning"
                    label={`موعد: ${g.due_at ? faDate(g.due_at) : '—'}`} />
                </Stack>
                <Stack direction="row" spacing={1} sx={{ mt: 1 }} flexWrap="wrap" useFlexGap>
                  <Button size="small" variant="contained"
                    onClick={() => act.mutate({ path: `/nodes/${node}/groups/${g.id}/ready` })}>
                    {g.status === 'pending' ? 'شروع آماده‌سازی' : 'آمادهٔ تحویل + صدور کد'}
                  </Button>
                  <Button size="small" variant="outlined" color="error"
                    onClick={() => act.mutate({
                      path: `/nodes/${node}/groups/${g.id}/fail`,
                      body: { reason: 'گذشت موعد دریافت — تصمیم به خریدار' },
                    })}>
                    ثبت شکست برای تصمیم خریدار
                  </Button>
                </Stack>
              </Box>
            ))}
          </CardContent>
        </Card>
      )}

      {/* ── صف ۴: مغایرت — هر رخداد نیازمند بررسی انسانی، نه جریمهٔ خودکار ── */}
      {tab === 4 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            {discrepancies.length === 0 && (
              <Typography variant="body2" color="text.secondary">مغایرتی ثبت نشده است.</Typography>
            )}
            {discrepancies.map((e) => (
              <Stack key={e.id} direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap
                sx={{ py: 1, borderBottom: '1px dashed', borderColor: 'divider' }}>
                <Typography variant="body2">
                  <b>{EVENT_LABELS[e.event_type] ?? e.event_type}</b> — عرضهٔ #{e.offer_id.toLocaleString('fa-IR')} —
                  {' '}{e.qty.toLocaleString('fa-IR')} عدد
                  {e.note ? ` — ${e.note}` : ''}
                </Typography>
                <Typography variant="caption" color="text.secondary">{faDate(e.created_at)}</Typography>
              </Stack>
            ))}
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
              کسری به بازهٔ نگهداری نسبت داده می‌شود؛ رسیدگی انسانی و عودت/قرنطینه در تب موجودی.
            </Typography>
          </CardContent>
        </Card>
      )}

      {tab === 5 && (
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

      {/* ── بازه‌های دریافت با ظرفیت واقعی — وعدهٔ تحویل بر پایهٔ ظرفیت (v1.15) ── */}
      {tab === 6 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography fontWeight={800} sx={{ mb: 0.5 }}>بازه‌های دریافت فروشگاه برج</Typography>
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.5 }}>
              خریدار در چک‌اوت فقط بازه‌های دارای ظرفیت آزاد را می‌بیند؛ موعد گروه همان پایان بازه است.
            </Typography>
            {(windowsQ.data?.items ?? []).length === 0 && (
              <Typography variant="body2" color="text.secondary">هنوز بازه‌ای تعریف نشده است.</Typography>
            )}
            {(windowsQ.data?.items ?? []).map((w) => (
              <Stack key={w.id} direction="row" justifyContent="space-between" alignItems="center"
                flexWrap="wrap" useFlexGap sx={{ py: 1, borderBottom: '1px dashed', borderColor: 'divider' }}>
                <Typography variant="body2" fontWeight={700}>
                  {faDate(w.starts_at)} — ظرفیت {w.capacity.toLocaleString('fa-IR')} · آزاد {w.capacity_left.toLocaleString('fa-IR')}
                  {w.note ? ` — ${w.note}` : ''}
                </Typography>
                <Stack direction="row" spacing={1} alignItems="center">
                  <Chip size="small" label={w.is_active ? 'فعال' : 'غیرفعال'}
                    color={w.is_active ? 'success' : 'default'} />
                  <Button size="small" variant="outlined"
                    color={w.is_active ? 'warning' : 'success'}
                    onClick={() => act.mutate({
                      path: `/nodes/${node}/windows/${w.id}`,
                      method: 'PATCH',
                      body: { is_active: !w.is_active },
                    })}>
                    {w.is_active ? 'بستن بازه' : 'فعال‌سازی'}
                  </Button>
                </Stack>
              </Stack>
            ))}

            <Divider sx={{ my: 1.5 }} />
            <Typography fontWeight={800} sx={{ mb: 1 }}>تعریف بازهٔ تازه</Typography>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.2} sx={{ mb: 1 }}>
              <TextField size="small" type="datetime-local" label="شروع"
                value={winStart} onChange={(e) => setWinStart(e.target.value)}
                InputLabelProps={{ shrink: true }} sx={{ flex: 1 }} />
              <TextField size="small" type="datetime-local" label="پایان"
                value={winEnd} onChange={(e) => setWinEnd(e.target.value)}
                InputLabelProps={{ shrink: true }} sx={{ flex: 1 }} />
              <TextField size="small" type="number" label="ظرفیت"
                value={winCap} onChange={(e) => setWinCap(e.target.value)} sx={{ width: { sm: 110 } }} />
              <TextField size="small" label="یادداشت (اختیاری)" value={winNote}
                onChange={(e) => setWinNote(e.target.value)} sx={{ flex: 1 }} />
            </Stack>
            <Button variant="contained" size="small"
              disabled={!winStart || !winEnd || Number(winCap) < 1}
              onClick={() => {
                const toIso = (v: string) => v ? new Date(v).toISOString() : ''
                act.mutate({
                  path: `/nodes/${node}/windows`,
                  body: { starts_at: toIso(winStart), ends_at: toIso(winEnd), capacity: Number(winCap), note: winNote || undefined },
                })
                setWinStart(''); setWinEnd(''); setWinNote('')
              }}>
              افزودن بازه
            </Button>
          </CardContent>
        </Card>
      )}
    </PageContainer>
  )
}
