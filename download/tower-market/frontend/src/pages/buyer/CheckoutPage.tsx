/** تسویهٔ حساب — مقایسهٔ مسیرهای تحویل با هزینهٔ نهایی (v1.15) + بازهٔ دریافت با ظرفیت واقعی */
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
import AccountBalanceWalletRounded from '@mui/icons-material/AccountBalanceWalletRounded'
import CreditScoreRounded from '@mui/icons-material/CreditScoreRounded'
import PaymentRounded from '@mui/icons-material/PaymentRounded'
import ScheduleRounded from '@mui/icons-material/ScheduleRounded'
import StorefrontMunRounded from '@mui/icons-material/StorefrontRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { CartSummary } from '../../api/types'
import { EmptyBox, LoadingBox, Money, PageContainer, PageHeader } from '../../components/common'
import { DELIVERY_METHOD_LABELS, faDate } from '../../lib/format'
import { useAuth } from '../../state/auth'

interface PickupWindow {
  id: number
  node_id: number
  starts_at: string
  ends_at: string
  capacity: number
  capacity_left: number
  is_active: boolean
  note: string | null
}

interface NodeOption {
  node_id: number
  name: string
  location_text: string | null
  fee_payer: string
  fee_amount_rials: number
  fee_mode?: string
  agreement_version: number
  next_windows?: PickupWindow[]
}

interface CartItemWithNodes {
  cart_item_id: number
  offer_id: number
  qty: number
  unit_price_rials: number
  total_price_rials: number
  in_stock: boolean
  available_qty: number
  supply_source: string
  node_options?: NodeOption[]
}

interface CartSummaryWithNodes extends CartSummary {
  sellers: { seller_profile_id: number; items: CartItemWithNodes[]
    subtotal_rials: number; delivery_fee_rials: number }[]
}

/* خروجی /checkout-options — مقایسهٔ هزینهٔ نهایی هر مسیر پیش از پرداخت (v1.15) */
interface CheckoutOptions {
  market_id: number
  sellers: {
    seller_profile_id: number
    seller_name: string | null
    items_total_rials: number
    direct: {
      label: string
      promise: string
      delivery_fee_rials: number
      free_delivery_over_rials: number | null
    }
    offers: {
      offer_id: number
      title: string
      qty: number
      line_total_rials: number
      node_options: NodeOption[]
      delivery_methods: string[]
      delivery_fee_rials: number
      free_delivery_over_rials: number | null
    }[]
  }[]
}

interface CheckoutResponse {
  id: number; order_number: string; status: string; total_rials: number
  payment: { id: number; status: string; amount_rials: number } | null
}
interface WalletBrief {
  wallet: { balance_rials: number; credit_available_rials: number; status: string }
}

function toman(rials: number | null | undefined): string {
  if (rials == null) return '—'
  return `${rials.toLocaleString('fa-IR')} تومان`
}

export default function CheckoutPage() {
  const { activeMarket } = useAuth()
  const mid = activeMarket?.market_id
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)
  const [buyerNote, setBuyerNote] = useState('')
  const [methods, setMethods] = useState<Record<number, string>>({})
  const [units, setUnits] = useState<Record<number, string>>({})
  const [addresses, setAddresses] = useState<Record<number, string>>({})
  const [nodeSel, setNodeSel] = useState<Record<number, number | null>>({})  // cart_item_id → node_id
  const [windowSel, setWindowSel] = useState<Record<number, number | null>>({})  // cart_item_id → window_id
  const [payWith, setPayWith] = useState<'gateway' | 'wallet'>('gateway')

  const q = useQuery({
    queryKey: ['cart', mid],
    queryFn: () => api<CartSummaryWithNodes>(`/markets/${mid}/cart`),
    enabled: !!mid,
  })
  /* مقایسهٔ مسیرهای تحویل با هزینهٔ نهایی واقعی و بازه‌های دارای ظرفیت (v1.15) */
  const optsQ = useQuery({
    queryKey: ['checkout-options', mid],
    queryFn: () => api<CheckoutOptions>(`/markets/${mid}/checkout-options`),
    enabled: !!mid && !!q.data,
  })
  const walletQ = useQuery({
    queryKey: ['wallet', mid],
    queryFn: () => api<WalletBrief>(`/markets/${mid}/me/wallet`),
    enabled: !!mid,
  })

  /* آیا قلمی مسیر گره دارد ولی بازهٔ دریافت انتخاب نشده؟ → پرداخت قفل می‌شود تا وعدهٔ روشن باشد */
  const missingWindow = (q.data?.sellers ?? []).some((g) => g.items.some((it) => {
    const sel = nodeSel[it.cart_item_id]
    if (!sel) return false
    const opt = (it.node_options ?? []).find((o) => o.node_id === sel)
    if (!opt || !(opt.next_windows ?? []).length) return false
    return !windowSel[it.cart_item_id]
  }))

  const nodeFeeTotal = (q.data?.sellers ?? []).flatMap((g) => g.items)
    .reduce((sum, it) => {
      const sel = nodeSel[it.cart_item_id]
      if (!sel) return sum
      const opt = (it.node_options ?? []).find((o) => o.node_id === sel)
      return sum + (opt && opt.fee_payer === 'buyer' ? opt.fee_amount_rials : 0)
    }, 0)

  const pay = useMutation({
    mutationFn: async () => {
      const cart = q.data!
      const deliveries = cart.sellers.map((g) => ({
        seller_profile_id: g.seller_profile_id,
        method: methods[g.seller_profile_id] ?? 'lobby',
        address_text: addresses[g.seller_profile_id] || undefined,
        unit_number: units[g.seller_profile_id] || undefined,
      }))
      const item_paths = cart.sellers.flatMap((g) => g.items.map((it) => ({
        offer_id: it.offer_id, node_id: nodeSel[it.cart_item_id] ?? null,
        window_id: nodeSel[it.cart_item_id] ? (windowSel[it.cart_item_id] ?? null) : null,
      })))
      const order = await api<CheckoutResponse>(`/markets/${mid}/checkout`,
        { body: { deliveries, item_paths, buyer_note: buyerNote || undefined } })
      if (payWith === 'wallet') {
        // پرداخت از کیف پول — ابتدا موجودی نقدی، مابه‌التفاوت از سقف اعتبار
        await api<{ order_status: string }>(`/markets/${mid}/orders/${order.id}/pay-with-wallet`,
          { method: 'POST', body: {}, idempotencyKey: `walletpay-${order.id}` })
      } else if (order.payment?.id) {
        await api(`/payments/${order.payment.id}/verify`, { body: { simulate: 'success' } })
      }
      return order
    },
    onSuccess: async (order) => {
      await queryClient.invalidateQueries({ queryKey: ['cart'] })
      await queryClient.invalidateQueries({ queryKey: ['orders'] })
      await queryClient.invalidateQueries({ queryKey: ['wallet'] })
      navigate(`/orders/${order.id}`, { replace: true })
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'خطای شبکه در پرداخت'),
  })

  if (q.isLoading) return <LoadingBox />
  const cart = q.data
  if (!cart || cart.sellers.length === 0) {
    return <PageContainer maxWidth="md"><EmptyBox title="سبد شما خالی است" hint="از فروشگاه برج محصول اضافه کنید." /></PageContainer>
  }

  const w = walletQ.data?.wallet
  const total = cart.total_rials + nodeFeeTotal
  const walletCovers = !!w && w.status === 'active' && w.balance_rials >= total
  const creditCovers = !!w && w.status === 'active'
    && w.balance_rials + w.credit_available_rials >= total && w.balance_rials < total

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="تسویهٔ حساب"
        subtitle="برای هر قلم، فروشنده و مسیر اجرا را ببینید؛ تحویل مستقیم یا دریافت از فروشگاه برج — هزینهٔ نهایی پیش از پرداخت." />
      {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>{error}</Alert>}

      {cart.sellers.map((g) => (
        <Card key={g.seller_profile_id} sx={{ mb: 2 }}>
          <CardContent>
            <Typography fontWeight={700} sx={{ mb: 0.5 }}>
              فروشنده #{g.seller_profile_id.toLocaleString('fa-IR')}
            </Typography>
            <Divider sx={{ mb: 1.5 }} />
            {g.items.map((it) => {
              const opts = it.node_options ?? []
              const sel = nodeSel[it.cart_item_id] ?? null
              const selOpt = opts.find((o) => o.node_id === sel)
              return (
                <Box key={it.cart_item_id} sx={{ py: 1, borderBottom: '1px dashed', borderColor: 'divider' }}>
                  <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" useFlexGap>
                    <Typography variant="body2" fontWeight={600}>
                      {it.qty.toLocaleString('fa-IR')} × عرضهٔ #{it.offer_id.toLocaleString('fa-IR')}
                    </Typography>
                    <Money value={it.total_price_rials} />
                  </Stack>
                  {opts.length > 0 && (
                    <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} alignItems={{ sm: 'center' }} sx={{ mt: 0.8 }}>
                      <TextField select size="small" fullWidth label="مسیر اجرای این قلم"
                        value={sel === null ? '' : String(sel)}
                        onChange={(e) => {
                          const v = e.target.value === '' ? null : Number(e.target.value)
                          setNodeSel((s) => ({ ...s, [it.cart_item_id]: v }))
                          if (!v) setWindowSel((s) => ({ ...s, [it.cart_item_id]: null }))
                        }}>
                        <MenuItem value="">تحویل مستقیم فروشنده</MenuItem>
                        {opts.map((o) => (
                          <MenuItem key={o.node_id} value={String(o.node_id)}>
                            {`دریافت از «${o.name}»${o.fee_payer === 'buyer' && o.fee_amount_rials > 0
                              ? ` — هزینهٔ ${toman(o.fee_amount_rials)}` : ' — بدون هزینهٔ شما'}`}
                          </MenuItem>
                        ))}
                      </TextField>
                      {selOpt && (
                        <Chip size="small" icon={<StorefrontMunRounded />}
                          label={`اجراکننده: ${selOpt.name}${selOpt.location_text ? ` (${selOpt.location_text})` : ''}`} />
                      )}
                    </Stack>
                  )}
                  {/* بازهٔ دریافت با ظرفیت واقعی — وعدهٔ تحویل پیش از پرداخت (v1.15) */}
                  {selOpt && (selOpt.next_windows ?? []).length > 0 && (
                    <TextField select size="small" fullWidth sx={{ mt: 1 }}
                      label="بازهٔ دریافت از فروشگاه برج"
                      value={windowSel[it.cart_item_id] ? String(windowSel[it.cart_item_id]) : ''}
                      onChange={(e) => setWindowSel((s) => ({
                        ...s, [it.cart_item_id]: e.target.value === '' ? null : Number(e.target.value),
                      }))}
                      helperText="ظرفیت هر بازه واقعی است؛ موعد تحویل این بخش = پایان بازهٔ انتخابی">
                      {(selOpt.next_windows ?? []).map((w) => (
                        <MenuItem key={w.id} value={String(w.id)} disabled={w.capacity_left <= 0}>
                          {`${faDate(w.starts_at)} — ظرفیت آزاد: ${w.capacity_left.toLocaleString('fa-IR')}`}
                          {w.note ? ` — ${w.note}` : ''}
                        </MenuItem>
                      ))}
                    </TextField>
                  )}
                  {selOpt && (selOpt.next_windows ?? []).length === 0 && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                      این فروشگاه در حال‌حاضر بازهٔ دریافت فعالی ندارد؛ هماهنگی زمان دریافت در محل انجام می‌شود.
                    </Typography>
                  )}
                </Box>
              )
            })}
            <Divider sx={{ my: 1.5 }} />
            {/* مقایسهٔ هزینهٔ نهایی مسیرهای تحویل — قبل از پرداخت، نه بعد از آن (v1.15) */}
            {optsQ.data?.sellers
              .filter((so) => so.seller_profile_id === g.seller_profile_id)
              .map((so) => (
                <Box key={so.seller_profile_id} sx={{
                  mb: 1.5, p: 1.3, borderRadius: 2.5, bgcolor: 'action.hover',
                  border: '1px dashed', borderColor: 'divider',
                }}>
                  <Typography variant="caption" fontWeight={800} sx={{ display: 'block', mb: 0.6 }}>
                    مقایسهٔ مسیرهای تحویل و هزینهٔ نهایی
                  </Typography>
                  <Stack spacing={0.5}>
                    <Stack direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap>
                      <Typography variant="caption" fontWeight={700}>
                        • تحویل مستقیم فروشنده — {so.direct.promise}
                      </Typography>
                      <Typography variant="caption" fontWeight={800}>
                        {so.direct.delivery_fee_rials > 0 ? `هزینهٔ ارسال: ${toman(so.direct.delivery_fee_rials)}`
                          : 'بدون هزینهٔ ارسال'}
                        {so.direct.free_delivery_over_rials ? ` (رایگان بالای ${toman(so.direct.free_delivery_over_rials)})` : ''}
                      </Typography>
                    </Stack>
                    {so.offers[0]?.node_options.map((o) => (
                      <Stack key={o.node_id} direction="row" justifyContent="space-between" flexWrap="wrap" useFlexGap>
                        <Typography variant="caption" fontWeight={700}>
                          • دریافت از «{o.name}»{o.location_text ? ` (${o.location_text})` : ''} — {(o.next_windows ?? []).length
                            ? 'بازهٔ دریافت با ظرفیت آزاد' : 'بدون بازهٔ فعال؛ هماهنگی در محل'}
                        </Typography>
                        <Typography variant="caption" fontWeight={800}>
                          {o.fee_payer === 'buyer' ? `هزینهٔ خدمت: ${toman(o.fee_amount_rials)}`
                            : 'هزینهٔ خدمت به عهدهٔ فروشنده'}
                          {o.fee_mode === 'percent' ? ' (درصدی از سبد)' : ''}
                        </Typography>
                      </Stack>
                    ))}
                    <Typography variant="caption" color="text.secondary">
                      جمع اقلام این فروشنده: {toman(so.items_total_rials)} — نرخ لحظهٔ پرداخت ثابت می‌شود.
                    </Typography>
                  </Stack>
                </Box>
              ))}
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.6}>
              <TextField select size="small" fullWidth label="روش تحویل (برای اقلام مستقیم)"
                value={methods[g.seller_profile_id] ?? 'lobby'}
                onChange={(e) => setMethods((m) => ({ ...m, [g.seller_profile_id]: e.target.value }))}>
                {Object.entries(DELIVERY_METHOD_LABELS).map(([k, v]) => (
                  <MenuItem key={k} value={k}>{v}</MenuItem>
                ))}
              </TextField>
              <TextField size="small" label="واحد (اختیاری)" sx={{ width: { sm: 150 } }}
                value={units[g.seller_profile_id] ?? ''}
                onChange={(e) => setUnits((u) => ({ ...u, [g.seller_profile_id]: e.target.value }))} />
              <TextField size="small" fullWidth label="آدرس / توضیح تحویل (اختیاری)"
                value={addresses[g.seller_profile_id] ?? ''}
                onChange={(e) => setAddresses((a) => ({ ...a, [g.seller_profile_id]: e.target.value }))} />
            </Stack>
            <Stack direction="row" justifyContent="space-between" sx={{ mt: 1.2 }}>
              <Typography variant="body2">جمع اقلام: <Money value={g.subtotal_rials} /></Typography>
              <Typography variant="body2">هزینهٔ تحویل: <Money value={g.delivery_fee_rials} /></Typography>
            </Stack>
          </CardContent>
        </Card>
      ))}

      <Card>
        <CardContent>
          <TextField fullWidth size="small" multiline minRows={2} label="یادداشت برای فروشنده (اختیاری)"
            value={buyerNote} onChange={(e) => setBuyerNote(e.target.value)} sx={{ mb: 2 }} />

          {/* انتخاب روش پرداخت */}
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.2} sx={{ mb: 2 }}>
            <Card onClick={() => setPayWith('gateway')} sx={{
              flex: 1, cursor: 'pointer', py: 1.4,
              borderColor: payWith === 'gateway' ? 'primary.main' : 'divider',
              borderWidth: payWith === 'gateway' ? 1.5 : 1,
              bgcolor: payWith === 'gateway' ? 'action.hover' : undefined,
            }}>
              <Stack direction="row" spacing={1.2} alignItems="center" sx={{ px: 1.6 }}>
                <PaymentRounded color={payWith === 'gateway' ? 'primary' : 'inherit'} />
                <Box>
                  <Typography variant="body2" fontWeight={650}>درگاه پرداخت</Typography>
                  <Typography variant="caption" color="text.secondary">پرداخت آنلاین اینترنتی</Typography>
                </Box>
              </Stack>
            </Card>
            <Card onClick={() => setPayWith('wallet')} sx={{
              flex: 1, cursor: 'pointer', py: 1.4,
              borderColor: payWith === 'wallet' ? 'primary.main' : 'divider',
              borderWidth: payWith === 'wallet' ? 1.5 : 1,
              bgcolor: payWith === 'wallet' ? 'action.hover' : undefined,
            }}>
              <Stack direction="row" spacing={1.2} alignItems="center" sx={{ px: 1.6 }}>
                <AccountBalanceWalletRounded color={payWith === 'wallet' ? 'primary' : 'inherit'} />
                <Box>
                  <Typography variant="body2" fontWeight={650}>کیف پول</Typography>
                  <Typography variant="caption" color="text.secondary">
                    موجودی: {toman(w?.balance_rials)}
                    {!!w && w.credit_available_rials > 0 && ` — اعتبار در دسترس: ${toman(w.credit_available_rials)}`}
                  </Typography>
                </Box>
              </Stack>
            </Card>
          </Stack>

          {payWith === 'wallet' && w && (
            walletCovers ? (
              <Alert severity="success" sx={{ mb: 2 }}>
                کل مبلغ از موجودی کیف پول پرداخت می‌شود — بدون استفاده از اعتبار.
              </Alert>
            ) : creditCovers ? (
              <Alert severity="info" icon={<CreditScoreRounded />} sx={{ mb: 2 }}>
                بخشی از مبلغ از سقف <b>خرید اعتباری</b> شما تأمین می‌شود؛ بازپرداخت آن از شارژهای بعدی کیف پول انجام می‌گیرد.
              </Alert>
            ) : (
              <Alert severity="warning" sx={{ mb: 2 }}>
                موجودی و اعتبار در دسترس کیف پول برای این مبلغ کافی نیست — کیف پول را شارژ کنید یا درگاه را انتخاب کنید.
              </Alert>
            )
          )}

          <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" useFlexGap>
            <Box>
              <Typography variant="body2" color="text.secondary">
                جمع اقلام + تحویل: <Money value={cart.total_rials} />
                {nodeFeeTotal > 0 && <> — هزینهٔ خدمات فروشگاه برج (پرداخت شما): <Money value={nodeFeeTotal} /></>}
              </Typography>
              <Typography variant="subtitle1">مبلغ قابل پرداخت: <Money value={total} bold sx={{ fontSize: 17 }} /></Typography>
            </Box>
            <Button variant="contained" size="large"
              startIcon={payWith === 'wallet' ? <AccountBalanceWalletRounded /> : <PaymentRounded />}
              disabled={pay.isPending || missingWindow || (payWith === 'wallet' && !walletCovers && !creditCovers)}
              onClick={() => pay.mutate()}>
              {pay.isPending ? 'در حال پرداخت…'
                : missingWindow ? 'بازهٔ دریافت را انتخاب کنید'
                  : payWith === 'wallet' ? 'پرداخت از کیف پول' : 'پرداخت با درگاه'}
            </Button>
          </Stack>
          {missingWindow && (
            <Alert severity="info" icon={<ScheduleRounded />} sx={{ mt: 1 }}>
              برای دریافت از فروشگاه برج، یک بازهٔ دریافت انتخاب کنید تا وعدهٔ تحویل و ظرفیت آن
              پیش از پرداخت مشخص باشد.
            </Alert>
          )}
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
            پس از پرداخت موفق، فروشنده‌ها سفارش شما را می‌پذیرند و کد دریافت هر بخش (مستقیم یا از فروشگاه برج) در صفحهٔ سفارش ظاهر می‌شود.
          </Typography>
        </CardContent>
      </Card>
    </PageContainer>
  )
}
