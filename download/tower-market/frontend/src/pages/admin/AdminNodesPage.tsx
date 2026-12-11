/** مدیریت گره‌های عملیاتی (فروشگاه برج) — گره، خدمات مجاز، اپراتورها و توافق نسخه‌دار (v1.13) */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Divider from '@mui/material/Divider'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import { EmptyBox, LoadingBox, PageContainer, PageHeader, FaDate } from '../../components/common'
import { useAuth } from '../../state/auth'

interface Capability { id: number; service: string; category_id: number | null; allowed: boolean; fee_payer: string; fee_mode: string; fee_amount_rials: number; fee_percent: number; fee_cap_rials: number | null }
interface AdminNode {
  id: number; name: string; location_text: string | null; max_daily_parcels: number | null
  is_active: boolean
  capabilities: Capability[]
  operators: { id: number; user_id: number; is_active: boolean; full_name: string | null }[]
  active_agreements_count: number
}
interface Agreement { id: number; seller_profile_id: number; node_id: number; version_no: number; status: string; terms: { services?: Record<string, { fee_mode?: string; fee_percent?: number; fee_amount_rials?: number; fee_payer?: string }> }; accepted_at: string | null; terminated_at: string | null; terminate_reason: string | null }

const SERVICE_LABELS: Record<string, string> = {
  delivery_point: 'نقطهٔ تحویل',
  custody: 'نگهدارندهٔ موقت',
  in_person_sales: 'عامل فروش حضوری',
  welfare_distribution: 'نقطهٔ توزیع خرید تجمیعی',
}

export default function AdminNodesPage() {
  const { activeMarket } = useAuth()
  const mid = activeMarket?.market_id
  const queryClient = useQueryClient()
  const [msg, setMsg] = useState<string | null>(null)

  const [name, setName] = useState('')
  const [loc, setLoc] = useState('')
  const [capNode, setCapNode] = useState<number | null>(null)
  const [capService, setCapService] = useState('delivery_point')
  const [capFeePayer, setCapFeePayer] = useState('seller')
  const [capFeeMode, setCapFeeMode] = useState('fixed')
  const [capFeeAmount, setCapFeeAmount] = useState('20000')
  const [capFeePercent, setCapFeePercent] = useState('3')
  const [capFeeCap, setCapFeeCap] = useState('500000')
  const [opUserId, setOpUserId] = useState('')
  const [agrSeller, setAgrSeller] = useState('')
  const [agrNode, setAgrNode] = useState('')
  const [agrFeePayer, setAgrFeePayer] = useState('buyer')
  const [agrFeeMode, setAgrFeeMode] = useState('percent')
  const [agrFeePercent, setAgrFeePercent] = useState('3')
  const [agrFeeAmount, setAgrFeeAmount] = useState('30000')
  const [agrFeeCap, setAgrFeeCap] = useState('1000000')
  const [termReason, setTermReason] = useState('')

  const nodesQ = useQuery({
    queryKey: ['admin-nodes', mid],
    queryFn: () => api<{ items: AdminNode[] }>(`/markets/${mid}/admin/fulfillment-nodes`),
    enabled: !!mid,
  })
  const agrQ = useQuery({
    queryKey: ['admin-agreements', mid],
    queryFn: () => api<{ items: Agreement[] }>(`/markets/${mid}/admin/node-agreements`),
    enabled: !!mid,
  })

  const act = useMutation({
    mutationFn: ({ path, body, method }: { path: string; body?: object; method?: string }) =>
      api(path, { body: body ?? {}, method: method as never }),
    onSuccess: () => {
      setMsg(null)
      queryClient.invalidateQueries({ queryKey: ['admin-nodes'] })
      queryClient.invalidateQueries({ queryKey: ['admin-agreements'] })
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (nodesQ.isLoading) return <LoadingBox />
  const nodes = nodesQ.data?.items ?? []

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="گره‌های عملیاتی برج" subtitle="فروشگاه برج به‌عنوان مکان عملیاتی اختیاری — خدمات، ظرفیت، اپراتورها و توافق نسخه‌دار" />
      {msg && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setMsg(null)}>{msg}</Alert>}

      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography fontWeight={800} sx={{ mb: 1.5 }}>گره تازه</Typography>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.2}>
            <TextField size="small" fullWidth label="نام گره (مثلاً فروشگاه برج)" value={name}
              onChange={(e) => setName(e.target.value)} />
            <TextField size="small" fullWidth label="محل (مثلاً لابی، طبقهٔ همکف)" value={loc}
              onChange={(e) => setLoc(e.target.value)} />
            <Button variant="contained" disabled={name.trim().length < 2}
              onClick={() => act.mutate({
                path: `/markets/${mid}/admin/fulfillment-nodes`,
                body: { name, location_text: loc || undefined },
              })}>
              ایجاد گره
            </Button>
          </Stack>
        </CardContent>
      </Card>

      {nodes.length === 0 && <EmptyBox title="گره‌ای تعریف نشده است" />}

      {nodes.map((n) => (
        <Card key={n.id} sx={{ mb: 2 }}>
          <CardContent>
            <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" useFlexGap>
              <Typography fontWeight={800}>{n.name}</Typography>
              <Stack direction="row" spacing={1} alignItems="center">
                <Chip size="small" color={n.is_active ? 'success' : 'default'}
                  label={n.is_active ? 'فعال' : 'غیرفعال'} />
                <Chip size="small" variant="outlined"
                  label={`${n.active_agreements_count.toLocaleString('fa-IR')} توافق فعال`} />
                <Button size="small" variant="outlined"
                  onClick={() => act.mutate({
                    path: `/markets/${mid}/admin/fulfillment-nodes/${n.id}`,
                    body: { is_active: !n.is_active }, method: 'PATCH',
                  })}>
                  {n.is_active ? 'غیرفعال‌سازی' : 'فعال‌سازی'}
                </Button>
              </Stack>
            </Stack>
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.3 }}>{n.location_text}</Typography>

            <Divider sx={{ my: 1.2 }} />
            <Typography variant="body2" fontWeight={700}>خدمات مجاز</Typography>
            {n.capabilities.length === 0 && (
              <Typography variant="caption" color="text.secondary">هنوز خدمتی تعریف نشده است.</Typography>
            )}
            {n.capabilities.map((c) => (
              <Typography key={c.id} variant="body2" sx={{ py: 0.4 }}>
                {SERVICE_LABELS[c.service] ?? c.service}
                {c.category_id ? ` (دستهٔ #${c.category_id.toLocaleString('fa-IR')})` : ' (همهٔ دسته‌ها)'}
                {' — '}
                {c.fee_mode === 'percent'
                  ? `${c.fee_percent.toLocaleString('fa-IR')}٪${c.fee_cap_rials ? ` تا سقف ${c.fee_cap_rials.toLocaleString('fa-IR')} ریال` : ''}`
                  : `${c.fee_amount_rials.toLocaleString('fa-IR')} ریال`}
                {' — پرداخت‌کننده: '}
                {c.fee_payer === 'seller' ? 'فروشنده' : 'خریدار'}
              </Typography>
            ))}

            {capNode === n.id ? (
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ mt: 1 }} alignItems={{ sm: 'center' }}>
                <TextField select size="small" label="خدمت" value={capService}
                  onChange={(e) => setCapService(e.target.value)} sx={{ width: { sm: 190 } }}>
                  {Object.entries(SERVICE_LABELS).map(([k, v]) => <MenuItem key={k} value={k}>{v}</MenuItem>)}
                </TextField>
                <TextField select size="small" label="پرداخت‌کننده" value={capFeePayer}
                  onChange={(e) => setCapFeePayer(e.target.value)} sx={{ width: { sm: 140 } }}>
                  <MenuItem value="seller">فروشنده</MenuItem>
                  <MenuItem value="buyer">خریدار</MenuItem>
                </TextField>
                <TextField select size="small" label="نحوه" value={capFeeMode}
                  onChange={(e) => setCapFeeMode(e.target.value)} sx={{ width: { sm: 130 } }}>
                  <MenuItem value="fixed">مبلغ ثابت</MenuItem>
                  <MenuItem value="percent">درصد</MenuItem>
                </TextField>
                {capFeeMode === 'fixed'
                  ? <TextField size="small" label="مبلغ (ریال)" value={capFeeAmount}
                    onChange={(e) => setCapFeeAmount(e.target.value)} sx={{ width: { sm: 130 } }} />
                  : <TextField size="small" label="درصد" value={capFeePercent}
                    onChange={(e) => setCapFeePercent(e.target.value)} sx={{ width: { sm: 100 } }} />}
                <TextField size="small" label="سقف (ریال)" value={capFeeCap}
                  onChange={(e) => setCapFeeCap(e.target.value)} sx={{ width: { sm: 130 } }} />
                <Button variant="contained" size="small"
                  onClick={() => {
                    act.mutate({
                      path: `/markets/${mid}/admin/fulfillment-nodes/${n.id}/capabilities`,
                      body: {
                        service: capService, category_id: null, allowed: true,
                        fee_payer: capFeePayer, fee_mode: capFeeMode,
                        fee_amount_rials: Number(capFeeAmount) || 0,
                        fee_percent: Number(capFeePercent) || 0,
                        fee_cap_rials: Number(capFeeCap) || null,
                      }, method: 'PUT',
                    })
                    setCapNode(null)
                  }}>
                  ثبت خدمت
                </Button>
                <Button size="small" onClick={() => setCapNode(null)}>انصراف</Button>
              </Stack>
            ) : (
              <Button size="small" variant="outlined" sx={{ mt: 1 }} onClick={() => setCapNode(n.id)}>
                تعریف/ویرایش خدمت
              </Button>
            )}

            <Divider sx={{ my: 1.2 }} />
            <Typography variant="body2" fontWeight={700}>
              اپراتورها — هر اپراتور با حساب شخصی خودش؛ حساب مشترک مجاز نیست
            </Typography>
            {n.operators.map((o) => (
              <Typography key={o.id} variant="body2" sx={{ py: 0.3 }}>
                {o.full_name ?? `کاربر #${o.user_id.toLocaleString('fa-IR')}`}
                <Chip size="small" sx={{ mx: 1 }} label={o.is_active ? 'فعال' : 'غیرفعال'} />
              </Typography>
            ))}
            {opUserId === String(n.id) ? (
              <Stack direction="row" spacing={1} sx={{ mt: 1 }} alignItems="center">
                <TextField size="small" label="شناسهٔ کاربر (user_id)" value={opUserId === String(n.id) ? '' : opUserId}
                  onChange={(e) => setOpUserId(e.target.value)} sx={{ width: 220 }} autoFocus />
                <Button variant="contained" size="small"
                  disabled={!opUserId || opUserId === String(n.id)}
                  onClick={() => {
                    act.mutate({
                      path: `/markets/${mid}/admin/fulfillment-nodes/${n.id}/operators`,
                      body: { user_id: Number(opUserId) },
                    })
                    setOpUserId('')
                  }}>
                  افزودن
                </Button>
                <Button size="small" onClick={() => setOpUserId('')}>انصراف</Button>
              </Stack>
            ) : (
              <Button size="small" variant="outlined" sx={{ mt: 1 }}
                onClick={() => setOpUserId(String(n.id))}>
                افزودن اپراتور
              </Button>
            )}
          </CardContent>
        </Card>
      ))}

      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography fontWeight={800} sx={{ mb: 1 }}>توافق نسخه‌دار جدید</Typography>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
            نسخهٔ تازه نسخهٔ قبلی را جایگزین می‌کند؛ نسخهٔ قبلی برای سفارش‌های باز تا تحویل/عودت معتبر می‌ماند.
            پذیرش نهایی با خودِ فروشنده است — مدیریت نمی‌تواند یک‌طرفه کارمزد تازه‌ای بر معاملهٔ جاری بگذارد.
          </Typography>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.2}>
            <TextField size="small" label="شناسهٔ فروشنده" value={agrSeller}
              onChange={(e) => setAgrSeller(e.target.value)} sx={{ width: { sm: 150 } }} />
            <TextField select size="small" label="گره" value={agrNode}
              onChange={(e) => setAgrNode(e.target.value)} sx={{ width: { sm: 220 } }}>
              {nodes.map((n) => <MenuItem key={n.id} value={String(n.id)}>{n.name}</MenuItem>)}
            </TextField>
            <TextField select size="small" label="پرداخت‌کننده" value={agrFeePayer}
              onChange={(e) => setAgrFeePayer(e.target.value)} sx={{ width: { sm: 140 } }}>
              <MenuItem value="seller">فروشنده</MenuItem>
              <MenuItem value="buyer">خریدار</MenuItem>
            </TextField>
            <TextField select size="small" label="نحوه" value={agrFeeMode}
              onChange={(e) => setAgrFeeMode(e.target.value)} sx={{ width: { sm: 130 } }}>
              <MenuItem value="percent">درصد</MenuItem>
              <MenuItem value="fixed">مبلغ ثابت</MenuItem>
            </TextField>
            {agrFeeMode === 'percent'
              ? <TextField size="small" label="درصد" value={agrFeePercent}
                onChange={(e) => setAgrFeePercent(e.target.value)} sx={{ width: { sm: 100 } }} />
              : <TextField size="small" label="مبلغ (ریال)" value={agrFeeAmount}
                onChange={(e) => setAgrFeeAmount(e.target.value)} sx={{ width: { sm: 140 } }} />}
            <TextField size="small" label="سقف (ریال)" value={agrFeeCap}
              onChange={(e) => setAgrFeeCap(e.target.value)} sx={{ width: { sm: 140 } }} />
            <Button variant="contained"
              disabled={!agrSeller || !agrNode}
              onClick={() => act.mutate({
                path: `/markets/${mid}/admin/node-agreements`,
                body: {
                  seller_profile_id: Number(agrSeller), node_id: Number(agrNode),
                  terms: { services: { delivery_point: { fee_payer: agrFeePayer, fee_mode: agrFeeMode,
                    fee_percent: Number(agrFeePercent) || 0,
                    fee_amount_rials: Number(agrFeeAmount) || 0,
                    fee_cap_rials: Number(agrFeeCap) || null } } },
                },
              })}>
              ایجاد نسخه
            </Button>
          </Stack>
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          <Typography fontWeight={800} sx={{ mb: 1 }}>توافق‌ها</Typography>
          {(agrQ.data?.items ?? []).length === 0 && (
            <Typography variant="body2" color="text.secondary">توافقی ثبت نشده است.</Typography>
          )}
          {(agrQ.data?.items ?? []).map((a) => (
            <Box key={a.id} sx={{ py: 1, borderBottom: '1px dashed', borderColor: 'divider' }}>
              <Stack direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap>
                <Typography variant="body2">
                  فروشندهٔ #{a.seller_profile_id.toLocaleString('fa-IR')} — گره #{a.node_id.toLocaleString('fa-IR')}
                  {' — نسخهٔ '}{a.version_no.toLocaleString('fa-IR')}
                  {' — '}
                  {a.terms?.services?.delivery_point?.fee_mode === 'percent'
                    ? `${(a.terms.services?.delivery_point?.fee_percent ?? 0).toLocaleString('fa-IR')}٪`
                    : `${(a.terms.services?.delivery_point?.fee_amount_rials ?? 0).toLocaleString('fa-IR')} ریال`}
                  {' از '}
                  {a.terms?.services?.delivery_point?.fee_payer === 'buyer' ? 'خریدار' : 'فروشنده'}
                </Typography>
                <Stack direction="row" spacing={1} alignItems="center">
                  <Chip size="small" color={a.status === 'active' ? (a.accepted_at ? 'success' : 'info')
                    : a.status === 'terminated' ? 'warning' : 'default'}
                    label={a.status === 'active' ? (a.accepted_at ? 'پذیرفته‌شده' : 'در انتظار پذیرش فروشنده')
                      : a.status === 'terminated' ? 'متوقف' : 'جایگزین‌شده'} />
                  {a.accepted_at && <FaDate value={a.accepted_at} />}
                </Stack>
              </Stack>
              {a.terminate_reason && (
                <Typography variant="caption" color="text.secondary">دلیل توقف: {a.terminate_reason}</Typography>
              )}
              {a.status === 'active' && (
                <Stack direction="row" spacing={1} sx={{ mt: 0.6 }} alignItems="center">
                  <TextField size="small" fullWidth label="دلیل توقف (حداقل ۵ نویسه)" value={termReason}
                    onChange={(e) => setTermReason(e.target.value)} />
                  <Button variant="outlined" color="error" size="small"
                    disabled={termReason.trim().length < 5}
                    onClick={() => act.mutate({
                      path: `/markets/${mid}/admin/node-agreements/${a.id}/terminate`,
                      body: { reason: termReason },
                    })}>
                    توقف
                  </Button>
                </Stack>
              )}
            </Box>
          ))}
        </CardContent>
      </Card>
    </PageContainer>
  )
}
