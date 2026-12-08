/** تسویهٔ حساب — روش تحویل هر فروشنده + انتخاب روش پرداخت: درگاه یا کیف پول (نقدی + اعتباری) — v1.10 */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import AccountBalanceWalletRounded from '@mui/icons-material/AccountBalanceWalletRounded'
import CreditScoreRounded from '@mui/icons-material/CreditScoreRounded'
import PaymentRounded from '@mui/icons-material/PaymentRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { CartSummary } from '../../api/types'
import { EmptyBox, LoadingBox, Money, PageContainer, PageHeader } from '../../components/common'
import { DELIVERY_METHOD_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'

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
  const [payWith, setPayWith] = useState<'gateway' | 'wallet'>('gateway')

  const q = useQuery({
    queryKey: ['cart', mid],
    queryFn: () => api<CartSummary>(`/markets/${mid}/cart`),
    enabled: !!mid,
  })
  const walletQ = useQuery({
    queryKey: ['wallet', mid],
    queryFn: () => api<WalletBrief>(`/markets/${mid}/me/wallet`),
    enabled: !!mid,
  })

  const pay = useMutation({
    mutationFn: async () => {
      const cart = q.data!
      const deliveries = cart.sellers.map((g) => ({
        seller_profile_id: g.seller_profile_id,
        method: methods[g.seller_profile_id] ?? 'lobby',
        address_text: addresses[g.seller_profile_id] || undefined,
        unit_number: units[g.seller_profile_id] || undefined,
      }))
      const order = await api<CheckoutResponse>(`/markets/${mid}/checkout`,
        { body: { deliveries, buyer_note: buyerNote || undefined } })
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
  const total = cart.total_rials
  const walletCovers = !!w && w.status === 'active' && w.balance_rials >= total
  const creditCovers = !!w && w.status === 'active'
    && w.balance_rials + w.credit_available_rials >= total && w.balance_rials < total

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="تسویهٔ حساب" subtitle="روش تحویل را برای هر فروشنده انتخاب کنید و روش پرداخت را بگزینید." />
      {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>{error}</Alert>}

      {cart.sellers.map((g) => (
        <Card key={g.seller_profile_id} sx={{ mb: 2 }}>
          <CardContent>
            <Typography fontWeight={700} sx={{ mb: 1 }}>
              فروشنده #{g.seller_profile_id.toLocaleString('fa-IR')}
            </Typography>
            <Divider sx={{ mb: 1.5 }} />
            {g.items.map((it) => (
              <Stack key={it.cart_item_id} direction="row" justifyContent="space-between" sx={{ py: 0.5 }}>
                <Typography variant="body2">عرضهٔ #{it.offer_id.toLocaleString('fa-IR')} × {it.qty.toLocaleString('fa-IR')}</Typography>
                <Money value={it.total_price_rials} />
              </Stack>
            ))}
            <Divider sx={{ my: 1.5 }} />
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.6}>
              <TextField select size="small" fullWidth label="روش تحویل"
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
            <Typography variant="subtitle1">مبلغ قابل پرداخت: <Money value={total} bold sx={{ fontSize: 17 }} /></Typography>
            <Button variant="contained" size="large"
              startIcon={payWith === 'wallet' ? <AccountBalanceWalletRounded /> : <PaymentRounded />}
              disabled={pay.isPending || (payWith === 'wallet' && !walletCovers && !creditCovers)}
              onClick={() => pay.mutate()}>
              {pay.isPending ? 'در حال پرداخت…'
                : payWith === 'wallet' ? 'پرداخت از کیف پول' : 'پرداخت با درگاه'}
            </Button>
          </Stack>
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
            پس از پرداخت موفق، فروشنده‌ها سفارش شما را می‌پذیرند و کد تحویل در صفحهٔ سفارش ظاهر می‌شود.
          </Typography>
        </CardContent>
      </Card>
    </PageContainer>
  )
}
