/** گرئهای همکاری فروشنده — توافق نسخه‌دار با فروشگاه برج + ارسال کالا و پیگیری نگهداری (v1.13) */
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
import HandshakeRounded from '@mui/icons-material/HandshakeRounded'
import Inventory2Rounded from '@mui/icons-material/Inventory2Rounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import { EmptyBox, LoadingBox, Money, PageContainer, PageHeader, StatusChip, FaDate } from '../../components/common'
import { useAuth } from '../../state/auth'

interface NodeTerms { fee_payer?: string; fee_mode?: string; fee_percent?: number; fee_amount_rials?: number; fee_cap_rials?: number }
interface SellerNode {
  id: number; name: string; location_text: string | null
  open_hours: Record<string, string> | null
  services: { service: string; category_id: number | null; fee_payer: string; fee_mode: string; fee_amount_rials: number; fee_percent: number; fee_cap_rials: number | null }[]
  my_agreement: { id: number; version_no: number; status: string; accepted_at: string | null; terms: { services?: Record<string, NodeTerms> } } | null
  active_agreement: boolean
}
interface Movement { id: number; offer_id: number; node_id: number; type: string; qty: number; qty_confirmed: number | null; shortage_qty: number; status: string; batch_ref: string | null; received_at: string | null }
interface Position { id: number; node_id: number; offer_id: number; qty: number; quarantined_qty: number }

const SERVICE_LABELS: Record<string, string> = {
  delivery_point: 'نقطهٔ تحویل',
  custody: 'نگهدارندهٔ موقت',
  in_person_sales: 'عامل فروش حضوری',
  welfare_distribution: 'نقطهٔ توزیع خرید تجمیعی',
}

export default function SellerNodesPage() {
  const { activeMarket } = useAuth()
  const mid = activeMarket?.market_id
  const queryClient = useQueryClient()
  const [msg, setMsg] = useState<string | null>(null)
  const [sendOffer, setSendOffer] = useState('')
  const [sendNode, setSendNode] = useState('')
  const [sendQty, setSendQty] = useState('1')
  const [termReason, setTermReason] = useState<Record<number, string>>({})

  const nodesQ = useQuery({
    queryKey: ['seller-nodes', mid],
    queryFn: () => api<{ items: SellerNode[] }>(`/markets/${mid}/seller/fulfillment-nodes`),
    enabled: !!mid,
  })
  const movesQ = useQuery({
    queryKey: ['seller-movements', mid],
    queryFn: () => api<{ items: Movement[] }>('/seller/stock/movements'),
    enabled: !!mid,
  })
  const posQ = useQuery({
    queryKey: ['seller-positions', mid],
    queryFn: () => api<{ items: Position[] }>('/seller/stock/positions'),
    enabled: !!mid,
  })
  const offersQ = useQuery({
    queryKey: ['seller-offers-lite', mid],
    queryFn: () => api<{ items: { id: number; title: string; available_qty: number }[] }>(
      `/markets/${mid}/seller/offers?page=1&page_size=50`),
    enabled: !!mid,
  })

  const act = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) => api(path, { body: body ?? {} }),
    onSuccess: () => {
      setMsg(null)
      queryClient.invalidateQueries({ queryKey: ['seller-nodes'] })
      queryClient.invalidateQueries({ queryKey: ['seller-movements'] })
      queryClient.invalidateQueries({ queryKey: ['seller-positions'] })
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (nodesQ.isLoading) return <LoadingBox />
  const nodes = nodesQ.data?.items ?? []

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="گره‌های همکاری" subtitle="فروشگاه برج به‌عنوان نقطهٔ تحویل/نگهداری — کاملاً اختیاری؛ توافق نسخه‌دار شما پایهٔ هر همکاری است." />
      {msg && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setMsg(null)}>{msg}</Alert>}

      {nodes.length === 0 && (
        <EmptyBox title="هنوز گره عملیاتی‌ای در این برج تعریف نشده" hint="مدیر برج می‌تواند فروشگاه برج را به‌عنوان گره ثبت کند." />
      )}

      {nodes.map((n) => {
        const a = n.my_agreement
        return (
          <Card key={n.id} sx={{ mb: 2 }}>
            <CardContent>
              <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" useFlexGap>
                <Stack direction="row" spacing={1} alignItems="center">
                  <HandshakeRounded color={n.active_agreement ? 'primary' : 'inherit'} />
                  <Typography fontWeight={800}>{n.name}</Typography>
                  {n.active_agreement
                    ? <Chip size="small" color="success" label={`توافق فعال — نسخهٔ ${a?.version_no.toLocaleString('fa-IR')}`} />
                    : a ? <Chip size="small" color="warning" label="توافق متوقف" />
                      : <Chip size="small" label="بدون توافق" />}
                </Stack>
                <Typography variant="caption" color="text.secondary">{n.location_text}</Typography>
              </Stack>

              <Divider sx={{ my: 1.2 }} />
              <Stack spacing={0.6}>
                {n.services.map((s, i) => (
                  <Typography key={i} variant="body2" color="text.secondary">
                    خدمت: <b>{SERVICE_LABELS[s.service] ?? s.service}</b>
                    {' — '}
                    {s.fee_mode === 'percent' ? `${s.fee_percent.toLocaleString('fa-IR')}٪` : <Money value={s.fee_amount_rials} />}
                    {s.fee_cap_rials ? ` با سقف ${s.fee_cap_rials.toLocaleString('fa-IR')} ریال` : ''}
                    {' — پرداخت: '}
                    {s.fee_payer === 'seller' ? 'فروشنده' : 'خریدار'}
                  </Typography>
                ))}
              </Stack>

              {a && (
                <Box sx={{ mt: 1, p: 1.2, borderRadius: 2, bgcolor: 'action.hover' }}>
                  <Typography variant="caption" sx={{ display: 'block' }}>
                    نسخهٔ {a.version_no.toLocaleString('fa-IR')} — وضعیت: {a.status === 'active' ? 'فعال' : a.status === 'terminated' ? 'متوقف' : 'جایگزین‌شده'}
                    {a.accepted_at ? <> — پذیرش: <FaDate value={a.accepted_at} /></> : ' — پذیرفته‌نشده'}
                  </Typography>
                  {a.terms?.services?.delivery_point && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                      نرخ پذیرفته‌شدهٔ شما: {a.terms.services.delivery_point.fee_mode === 'percent'
                        ? `${(a.terms.services.delivery_point.fee_percent ?? 0).toLocaleString('fa-IR')}٪`
                        : `${(a.terms.services.delivery_point.fee_amount_rials ?? 0).toLocaleString('fa-IR')} ریال`}
                    </Typography>
                  )}
                  {a.status === 'active' && (
                    <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ mt: 1 }}>
                      {!a.accepted_at && (
                        <Button variant="contained" size="small"
                          onClick={() => act.mutate({ path: `/seller/node-agreements/${a.id}/accept` })}>
                          پذیرش این نسخه
                        </Button>
                      )}
                      <TextField size="small" fullWidth label="دلیل توقف همکاری (برای سفارش‌های آینده)"
                        value={termReason[a.id] ?? ''}
                        onChange={(e) => setTermReason((r) => ({ ...r, [a.id]: e.target.value }))} />
                      <Button variant="outlined" color="error" size="small"
                        disabled={(termReason[a.id] ?? '').trim().length < 5}
                        onClick={() => act.mutate({
                          path: `/seller/node-agreements/${a.id}/terminate`,
                          body: { reason: termReason[a.id] },
                        })}>
                        توقف همکاری
                      </Button>
                    </Stack>
                  )}
                  {a.accepted_at && a.status === 'active' && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                      توقف همکاری فقط سفارش‌های آینده را قطع می‌کند؛ سفارش‌های باز و موجودی نزد گره تا تحویل/عودت با شرایط همین نسخه معتبر می‌مانند.
                    </Typography>
                  )}
                </Box>
              )}
            </CardContent>
          </Card>
        )
      })}

      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5 }}>
            <Inventory2Rounded color="primary" />
            <Typography fontWeight={800}>ارسال کالا به گره</Typography>
          </Stack>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.2}>
            <TextField select size="small" fullWidth label="عرضه" value={sendOffer}
              onChange={(e) => setSendOffer(e.target.value)}>
              {(offersQ.data?.items ?? []).map((o) => (
                <MenuItem key={o.id} value={String(o.id)}>
                  {o.title} — موجودی {o.available_qty.toLocaleString('fa-IR')}
                </MenuItem>
              ))}
            </TextField>
            <TextField select size="small" fullWidth label="گره مقصد" value={sendNode}
              onChange={(e) => setSendNode(e.target.value)}>
              {nodes.map((n) => <MenuItem key={n.id} value={String(n.id)}>{n.name}</MenuItem>)}
            </TextField>
            <TextField size="small" type="number" label="تعداد" value={sendQty}
              onChange={(e) => setSendQty(e.target.value)} sx={{ width: { sm: 120 } }} />
            <Button variant="contained"
              disabled={!sendOffer || !sendNode || !(Number(sendQty) > 0)}
              onClick={() => act.mutate({
                path: `/markets/${mid}/seller/stock/send`,
                body: { offer_id: Number(sendOffer), node_id: Number(sendNode), qty: Number(sendQty) },
              })}>
              ارسال
            </Button>
          </Stack>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
            با ثبت ارسال، کالا بلافاصله از موجودی قابل‌فروش شما خارج می‌شود؛ فقط پس از تأیید دریافت در گره وارد موقعیت نگهداری می‌شود.
          </Typography>
        </CardContent>
      </Card>

      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography fontWeight={800} sx={{ mb: 1 }}>موجودی نزد گره‌ها</Typography>
          {(posQ.data?.items ?? []).length === 0 && (
            <Typography variant="body2" color="text.secondary">موجودی‌ای نزد گره‌ها ندارید.</Typography>
          )}
          {(posQ.data?.items ?? []).map((p) => (
            <Stack key={p.id} direction="row" justifyContent="space-between" sx={{ py: 0.6 }}>
              <Typography variant="body2">عرضهٔ #{p.offer_id.toLocaleString('fa-IR')} — گره #{p.node_id.toLocaleString('fa-IR')}</Typography>
              <Typography variant="body2">
                {p.qty.toLocaleString('fa-IR')} عدد
                {p.quarantined_qty > 0 && <Chip size="small" color="warning" sx={{ mx: 1 }}
                  label={`${p.quarantined_qty.toLocaleString('fa-IR')} قرنطینه`} />}
              </Typography>
            </Stack>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          <Typography fontWeight={800} sx={{ mb: 1 }}>تاریخچهٔ جابه‌جایی</Typography>
          {(movesQ.data?.items ?? []).length === 0 && (
            <Typography variant="body2" color="text.secondary">جابه‌جایی‌ای ثبت نشده است.</Typography>
          )}
          {(movesQ.data?.items ?? []).map((m) => (
            <Stack key={m.id} direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap sx={{ py: 0.7 }}>
              <Typography variant="body2">
                {m.type === 'send_to_node' ? 'ارسال به گره' : 'عودت به شما'} — {m.qty.toLocaleString('fa-IR')} عدد
                {m.shortage_qty > 0 && <Chip size="small" color="error" sx={{ mx: 1 }}
                  label={`کسری ${m.shortage_qty.toLocaleString('fa-IR')}`} />}
                {m.batch_ref ? ` — بچ ${m.batch_ref}` : ''}
              </Typography>
              <Stack direction="row" spacing={1} alignItems="center">
                <StatusChip status={m.status} small />
              </Stack>
            </Stack>
          ))}
        </CardContent>
      </Card>
    </PageContainer>
  )
}
