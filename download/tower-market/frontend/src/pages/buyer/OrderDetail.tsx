/** جزئیات سفارش: پرداخت، پیگیری زیرسفارش‌ها، گروه‌های اجرا، کد تحویل، لغو، شکایت، نظر */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import Rating from '@mui/material/Rating'
import StarRounded from '@mui/icons-material/StarRounded'
import StarOutlineRounded from '@mui/icons-material/StarOutlineRounded'
import { useParams } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { Order, SellerOrder } from '../../api/types'
import { ErrorBox, LoadingBox, Money, PageContainer, PageHeader, StatusChip, FaDate } from '../../components/common'
import { DELIVERY_METHOD_LABELS, SUPPLY_SOURCE_LABELS, statusLabel, faDate } from '../../lib/format'
import { useAuth } from '../../state/auth'
import OrderSupportSection from '../governance/OrderSupportSection'

function SubOrderCard({ sub, order, onAction }: { sub: SellerOrder; order: Order; onAction: () => void }) {
  const queryClient = useQueryClient()
  const [code, setCode] = useState('')
  const [msg, setMsg] = useState<string | null>(null)
  const [disputeOpen, setDisputeOpen] = useState(false)
  const [disputeTitle, setDisputeTitle] = useState('')
  const [reviewOpen, setReviewOpen] = useState(false)
  const [rating, setRating] = useState(4)
  const [reviewText, setReviewText] = useState('')

  const act = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) =>
      api(path, { body: body ?? {} }),
    onSuccess: () => { setMsg(null); queryClient.invalidateQueries({ queryKey: ['order'] }); onAction() },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const pay = useMutation({
    mutationFn: () => api<{ status: string }>(`/payments/${order.payment?.id}/verify`, { body: {} }),
    onSuccess: (r) => {
      queryClient.invalidateQueries({ queryKey: ['order'] })
      setMsg(r.status === 'success' ? 'پرداخت با موفقیت انجام شد ✓' : 'پرداخت قبلاً انجام شده است')
      onAction()
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  /* تصمیم خریدار برای بخش درختی پس از شکست/تعطیلی گره (v1.15) */
  const reroute = useMutation({
    mutationFn: ({ groupId, mode }: { groupId: number; mode: 'refund' | 'direct' }) =>
      api(`/me/seller-orders/${sub.id}/groups/${groupId}/reroute`, { body: { mode } }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['order'] })
      queryClient.invalidateQueries({ queryKey: ['welcome-dashboard'] })
      setMsg('تصمیم شما ثبت شد؛ وضعیت بخش سفارش به‌روزرسانی شد.')
      onAction()
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const refundable = ['pending_accept', 'accepted', 'preparing'].includes(sub.status)

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1} sx={{ mb: 1 }}>
          <Typography fontWeight={700} dir="ltr">{sub.sub_number}</Typography>
          <Stack direction="row" spacing={1} alignItems="center">
            <StatusChip status={sub.status} />
            <Typography><Money value={sub.total_rials} bold /></Typography>
          </Stack>
        </Stack>

        {sub.seller && (
          <Typography variant="body2" color="text.secondary">فروشنده: {sub.seller.display_name}</Typography>
        )}

        {sub.items.map((it) => (
          <Stack key={it.id} direction="row" justifyContent="space-between" sx={{ py: 0.75, flexWrap: 'wrap', gap: 0.5 }}>
            <Typography variant="body2">
              {it.title} {it.variant_label ? `(${it.variant_label})` : ''} × {it.qty.toLocaleString('fa-IR')}
              <Chip size="small" variant="outlined" sx={{ mx: 1 }} label={SUPPLY_SOURCE_LABELS[it.supply_source]} />
              {it.supply_status !== 'auto_reserve' && (
                <Chip size="small" label={statusLabel(it.supply_status)}
                  color={it.supply_status === 'failed' ? 'error' : 'default'} />
              )}
            </Typography>
            <Typography variant="body2"><Money value={it.total_price_rials} /></Typography>
          </Stack>
        ))}

        <Divider sx={{ my: 1 }} />
        <Typography variant="body2" color="text.secondary">
          تحویل: {DELIVERY_METHOD_LABELS[sub.delivery?.method ?? ''] ?? '—'}
          {sub.delivery?.unit_number ? ` — واحد ${sub.delivery.unit_number}` : ''}
          {sub.delivery?.slot ? ` — ${sub.delivery.slot}` : ''}
        </Typography>

        {/* گروه‌های اجرا — نسخهٔ ۱٫۱۳: هر بخش مسیر و کد دریافت مستقل دارد */}
        {(sub.groups ?? []).length > 0 && (
          <Box sx={{ mt: 1 }}>
            {(sub.groups ?? []).map((g) => (
              <Box key={g.id} sx={{ py: 1, px: 1.5, my: 0.5, borderRadius: 2, bgcolor: 'action.hover' }}>
                <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" useFlexGap gap={0.5}>
                  <Typography variant="body2" fontWeight={700}>
                    {g.service === 'delivery_point'
                      ? `دریافت از فروشگاه برج — ${g.node?.name ?? ''}`
                      : 'تحویل مستقیم فروشنده'}
                    {g.node?.location_text ? ` (${g.node.location_text})` : ''}
                  </Typography>
                  <Stack direction="row" spacing={1} alignItems="center">
                    <StatusChip status={g.status} small />
                    {g.fee_rials > 0 && (
                      <Chip size="small" variant="outlined"
                        label={`${g.fee_payer === 'buyer' ? 'هزینهٔ شما' : 'هزینهٔ فروشنده'}: ${g.fee_rials.toLocaleString('fa-IR')} ریال`} />
                    )}
                  </Stack>
                </Stack>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.3 }}>
                  اقلام: {g.items.map((i) => `${i.title} × ${i.qty.toLocaleString('fa-IR')}`).join(' ، ')}
                </Typography>
                {g.status === 'ready' && g.pickup_code && (
                  <Alert severity="info" sx={{ mt: 0.8 }}>
                    کد دریافت این بخش: <b dir="ltr">{g.pickup_code}</b> — هنگام دریافت از فروشگاه برج اعلام کنید.
                    ثبت دریافت به‌معنای تأیید سلامت کالا یا اسقاط حق اعتراض نیست.
                  </Alert>
                )}
                {g.cancel_reason && <Alert severity="warning" sx={{ mt: 0.8 }}>{g.cancel_reason}</Alert>}
                {/* تصمیم خریدار پس از شکست/تعطیلی گره — هرگز انتقال بی‌صدا نیست (v1.15) */}
                {order.payment && ['success', 'partially_refunded'].includes(order.payment.status)
                  && (g.status === 'failed'
                    || (['pending', 'preparing', 'ready'].includes(g.status)
                      && g.node && g.node.is_active === false)) && (
                  <Alert severity="warning" sx={{ mt: 0.8 }}>
                    <Typography variant="body2" fontWeight={700} sx={{ mb: 0.5 }}>
                      اجرای این بخش در فروشگاه برج ممکن نشد — تصمیم با شماست:
                    </Typography>
                    <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                      <Button size="small" variant="contained"
                        disabled={reroute.isPending}
                        onClick={() => reroute.mutate({ groupId: g.id, mode: 'direct' })}>
                        تحویل مستقیم فروشنده
                      </Button>
                      <Button size="small" variant="outlined" color="error"
                        disabled={reroute.isPending}
                        onClick={() => reroute.mutate({ groupId: g.id, mode: 'refund' })}>
                        بازپرداخت همین بخش
                      </Button>
                    </Stack>
                  </Alert>
                )}
                {['pending', 'preparing'].includes(g.status) && order.payment &&
                  ['success', 'partially_refunded'].includes(order.payment.status) && (
                  <Button size="small" color="error" variant="outlined" sx={{ mt: 0.8 }}
                    onClick={() => act.mutate({
                      path: `/me/seller-orders/${sub.id}/groups/${g.id}/cancel`, body: {},
                    })}>
                    لغو این بخش
                  </Button>
                )}
              </Box>
            ))}
          </Box>
        )}

        {sub.status === 'ready' && sub.delivery?.delivery_code && (
          <Alert severity="info" sx={{ mt: 1 }}>
            کد تحویل شما: <b dir="ltr">{sub.delivery.delivery_code}</b> — کد را فقط هنگام دریافت کالا اعلام کنید.
            ثبت تحویل، حق اعتراض به کسری، عیب یا عدم تطابق را از بین نمی‌برد.
          </Alert>
        )}
        {sub.delivery?.fail_reason && (
          <Alert severity="warning" sx={{ mt: 1 }}>آخرین تلاش تحویل ناموفق بود: {sub.delivery.fail_reason}</Alert>
        )}
        {sub.close_reason && (
          <Alert severity="warning" sx={{ mt: 1 }}>{sub.close_reason}</Alert>
        )}

        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 2 }}>
          {order.status === 'pending_payment' && order.payment && order.payment.status === 'pending' && (
            <Button variant="contained" onClick={() => pay.mutate()} disabled={pay.isPending}>
              پرداخت سفارش
            </Button>
          )}
          {refundable && order.payment && ['success', 'partially_refunded'].includes(order.payment.status) && (
            <Button variant="outlined" color="error"
              onClick={() => act.mutate({ path: `/me/orders/${order.id}/seller-orders/${sub.id}/cancel` })}>
              لغو این زیرسفارش
            </Button>
          )}
          {sub.status === 'ready' && (
            <Stack direction="row" spacing={1}>
              <TextField size="small" label="کد تحویل (برای فروشنده/نماینده)" dir="ltr"
                value={code} onChange={(e) => setCode(e.target.value)} sx={{ width: 220 }} />
              <Button variant="outlined"
                onClick={() => act.mutate({ path: `/seller/orders/${sub.id}/deliver`, body: { code } })}>
                تأیید تحویل با کد
              </Button>
            </Stack>
          )}
          {sub.status === 'delivered' && !sub.has_review && (
            <Button variant="contained" onClick={() => setReviewOpen(true)}>ثبت نظر و امتیاز</Button>
          )}
          {sub.status === 'delivered' && sub.has_review && (
            <Chip size="small" color="success" label="نظر شما ثبت شد ✓" sx={{ fontWeight: 800 }} />
          )}
          <Button variant="text" color="error" onClick={() => setDisputeOpen(true)}>ثبت شکایت</Button>
        </Stack>
        {msg && <Alert severity="error" sx={{ mt: 1.5 }}>{msg}</Alert>}

        <OrderSupportSection sub={sub} order={order} />

        <Dialog open={disputeOpen} onClose={() => setDisputeOpen(false)}>
          <DialogTitle>ثبت شکایت برای {sub.sub_number}</DialogTitle>
          <DialogContent>
            <TextField fullWidth label="عنوان" value={disputeTitle}
              onChange={(e) => setDisputeTitle(e.target.value)} sx={{ mt: 1 }} />
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setDisputeOpen(false)}>انصراف</Button>
            <Button variant="contained" onClick={() => {
              act.mutate({ path: `/me/orders/${order.id}/disputes`, body: { title: disputeTitle, seller_order_id: sub.id } })
              setDisputeOpen(false)
            }}>ثبت</Button>
          </DialogActions>
        </Dialog>

        <Dialog open={reviewOpen} onClose={() => setReviewOpen(false)} maxWidth="xs" fullWidth>
          <DialogTitle>تجربهٔ خریدتان چطور بود؟</DialogTitle>
          <DialogContent>
            <Stack alignItems="center" sx={{ mt: 1.5, mb: 1 }}>
              <Rating
                value={rating}
                max={4}
                icon={<StarRounded sx={{ fontSize: 40 }} />}
                emptyIcon={<StarOutlineRounded sx={{ fontSize: 40 }} />}
                onChange={(_, v) => v && setRating(v)}
                size="large"
              />
              <Typography variant="caption" sx={{ mt: 1, fontWeight: 800, color: 'secondary.main' }}>
                {REVIEW_LEVELS[rating] ?? ''}
              </Typography>
            </Stack>
            <TextField fullWidth multiline rows={3} label="متن نظر (اختیاری — برای دیگر ساکنان)"
              value={reviewText} onChange={(e) => setReviewText(e.target.value)} />
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1.5 }}>
              نظر شما همراه نام نمایشی‌تان، در صفحهٔ همین کالا برای ساکنان برج نمایش داده می‌شود.
            </Typography>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setReviewOpen(false)}>انصراف</Button>
            <Button variant="contained" disabled={act.isPending} onClick={() => {
              act.mutate({ path: `/me/seller-orders/${sub.id}/reviews`, body: { rating, text: reviewText || undefined } })
              setReviewOpen(false)
            }}>ثبت نظر</Button>
          </DialogActions>
        </Dialog>
      </CardContent>
    </Card>
  )
}

const REVIEW_LEVELS: Record<number, string> = {
  1: 'ضعیف', 2: 'متوسط', 3: 'خوب', 4: 'عالی',
}

export default function OrderDetail() {
  const { orderId } = useParams()
  const { activeMarket } = useAuth()
  const queryClient = useQueryClient()
  const [msg, setMsg] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['order', orderId],
    queryFn: () => api<Order>(`/me/orders/${orderId}`),
  })

  const cancelAll = useMutation({
    mutationFn: () => api(`/me/orders/${orderId}/cancel`, { body: {} }),
    onSuccess: () => { setMsg(null); queryClient.invalidateQueries({ queryKey: ['order'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>
  const order = q.data!

  return (
    <PageContainer maxWidth="md">
      <PageHeader
        title={`سفارش ${order.order_number}`}
        subtitle={<><FaDate value={order.created_at} /> — وضعیت کلی: {statusLabel(order.status)}</>}
        action={<StatusChip status={order.status} />}
      />
      {msg && <Alert severity="error" sx={{ mb: 2 }}>{msg}</Alert>}

      {order.status === 'pending_payment' && order.payment && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          مهلت پرداخت تا <FaDate value={order.payment.expires_at} /> — پس از آن سفارش منقضی و رزرو موجودی آزاد می‌شود.
        </Alert>
      )}

      {order.seller_orders.map((sub) => (
        <SubOrderCard key={sub.id} sub={sub} order={order} onAction={() => queryClient.invalidateQueries({ queryKey: ['order'] })} />
      ))}

      <Card>
        <CardContent>
          <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}>
            <Typography variant="body2">جمع اقلام: <Money value={order.subtotal_rials} /></Typography>
            <Typography variant="body2">هزینهٔ تحویل: <Money value={order.delivery_total_rials} /></Typography>
            {!!order.node_fee_total_rials && order.node_fee_total_rials > 0 && (
              <Typography variant="body2">خدمات فروشگاه برج: <Money value={order.node_fee_total_rials} /></Typography>
            )}
            <Typography variant="subtitle1">مبلغ کل: <Money value={order.total_rials} bold /></Typography>
          </Stack>
          <Divider sx={{ my: 1.5 }} />
          {order.payment && (
            <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1} alignItems="center">
              <Typography variant="body2">وضعیت پرداخت:</Typography>
              <Stack direction="row" spacing={1} alignItems="center">
                <StatusChip status={order.payment.status} small />
                <Money value={order.payment.amount_rials} />
                {['pending_payment', 'paid'].includes(order.status) && order.payment.status === 'success' && (
                  <Button size="small" variant="outlined" color="error"
                    onClick={() => cancelAll.mutate()} disabled={cancelAll.isPending}>
                    لغو کل سفارش
                  </Button>
                )}
              </Stack>
            </Stack>
          )}
        </CardContent>
      </Card>

      {/* ── رسید شفاف (v1.15): مبلغ نهایی چگونه محاسبه شده و مسئول تحویل کیست ── */}
      <ReceiptCard orderId={order.id} />
      {activeMarket === null && null}
    </PageContainer>
  )
}

/* رسید شفاف — کاربر بدون تماس با مدیر می‌فهمد مبلغ چگونه ساخته شده و برای کسری کجا اقدام کند */
interface ReceiptItem { title: string; qty: number; unit_price_rials: number; total_price_rials: number }
interface ReceiptData {
  order_id: number; order_number: string; status: string
  subtotal_rials: number; delivery_total_rials: number; node_fee_total_rials: number
  total_rials: number
  seller_orders: {
    seller_order_id: number; sub_number: string; seller_name: string | null; status: string
    items_total_rials: number; delivery_fee_rials: number; node_fee_total_rials: number
    total_rials: number
    groups: {
      group_id: number; service: string; responsible: string; node_name: string | null
      status: string; due_at: string | null
      window: { id: number; starts_at: string; ends_at: string; note: string | null } | null
      items: ReceiptItem[]; items_total_rials: number; fee_rials: number
      fee_payer: string | null; fee_note: string | null
    }[]
  }[]
  guidance: { shortage: string; route: string; responsible_note: string }
}

function ReceiptCard({ orderId }: { orderId: string | number }) {
  const rq = useQuery({
    queryKey: ['order-receipt', orderId],
    queryFn: () => api<ReceiptData>(`/me/orders/${orderId}/receipt`),
  })
  if (rq.isLoading) return null
  if (rq.isError || !rq.data) return null
  const rec = rq.data
  return (
    <Card sx={{ mt: 2 }}>
      <CardContent>
        <Typography fontWeight={800} sx={{ mb: 0.5 }}>رسید شفاف سفارش</Typography>
        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
          {rec.guidance.responsible_note}
        </Typography>
        {rec.seller_orders.map((s) => (
          <Box key={s.seller_order_id} sx={{ mb: 1.5, p: 1.3, borderRadius: 2.5, bgcolor: 'action.hover' }}>
            <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={0.5}>
              <Typography variant="body2" fontWeight={700}>{s.seller_name ?? 'فروشنده'} — <span dir="ltr">{s.sub_number}</span></Typography>
              <Typography variant="body2" fontWeight={800}><Money value={s.total_rials} /></Typography>
            </Stack>
            {s.groups.map((g) => (
              <Box key={g.group_id} sx={{ mt: 0.8, py: 0.8, px: 1.1, borderRadius: 2, bgcolor: 'background.paper', border: '1px dashed', borderColor: 'divider' }}>
                <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={0.5}>
                  <Typography variant="caption" fontWeight={800}>
                    مسئول تحویل: {g.responsible}{g.node_name ? ` (${g.node_name})` : ''}
                  </Typography>
                  {g.fee_note && (
                    <Typography variant="caption" fontWeight={700}>
                      {g.fee_note}: <Money value={g.fee_rials} />
                    </Typography>
                  )}
                </Stack>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.3 }}>
                  {g.items.map((i) => `${i.title} × ${i.qty.toLocaleString('fa-IR')}`).join(' ، ')}
                  {g.window ? ` — بازهٔ دریافت: ${faDate(g.window.starts_at)}` : ''}
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                  جمع اقلام بخش: <Money value={g.items_total_rials} />
                </Typography>
              </Box>
            ))}
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.6 }}>
              اقلام: <Money value={s.items_total_rials} /> + ارسال: <Money value={s.delivery_fee_rials} />
              + خدمت فروشگاه: <Money value={s.node_fee_total_rials} />
            </Typography>
          </Box>
        ))}
        <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={0.5}>
          <Typography variant="body2">جمع کل اقلام: <Money value={rec.subtotal_rials} /></Typography>
          <Typography variant="body2">ارسال: <Money value={rec.delivery_total_rials} /></Typography>
          <Typography variant="body2">خدمت فروشگاه برج: <Money value={rec.node_fee_total_rials} /></Typography>
          <Typography variant="body2" fontWeight={800}>مبلغ نهایی: <Money value={rec.total_rials} /></Typography>
        </Stack>
        <Alert severity="info" sx={{ mt: 1.2 }}>
          {rec.guidance.shortage} مسیر اقدام: <b>{rec.guidance.route}</b>
        </Alert>
      </CardContent>
    </Card>
  )
}
