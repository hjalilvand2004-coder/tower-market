/** تسویهٔ حساب — انتخاب روش تحویل برای هر فروشنده + یادداشت + پرداخت (درگاه mock) */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import PaymentRounded from '@mui/icons-material/PaymentRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { CartSummary } from '../../api/types'
import { EmptyBox, ErrorBox, LoadingBox, Money, PageContainer, PageHeader } from '../../components/common'
import { DELIVERY_METHOD_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'

interface CheckoutResponse {
  id: number; order_number: string; status: string; total_rials: number
  payment: { id: number; status: string; amount_rials: number } | null
}

export default function CheckoutPage() {
  const { activeMarket } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)
  const [buyerNote, setBuyerNote] = useState('')
  const [methods, setMethods] = useState<Record<number, string>>({})
  const [units, setUnits] = useState<Record<number, string>>({})
  const [addresses, setAddresses] = useState<Record<number, string>>({})

  const q = useQuery({
    queryKey: ['cart', activeMarket?.market_id],
    queryFn: () => api<CartSummary>(`/markets/${activeMarket?.market_id}/cart`),
    enabled: !!activeMarket,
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
      const order = await api<CheckoutResponse>(`/markets/${activeMarket?.market_id}/checkout`,
        { body: { deliveries, buyer_note: buyerNote || undefined } })
      if (order.payment?.id) {
        await api(`/payments/${order.payment.id}/verify`, { body: { simulate: 'success' } })
      }
      return order
    },
    onSuccess: async (order) => {
      await queryClient.invalidateQueries({ queryKey: ['cart'] })
      await queryClient.invalidateQueries({ queryKey: ['orders'] })
      navigate(`/orders/${order.id}`, { replace: true })
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'خطای شبکه در پرداخت'),
  })

  if (q.isLoading) return <LoadingBox />
  const cart = q.data
  if (!cart || cart.sellers.length === 0) {
    return <PageContainer maxWidth="md"><EmptyBox title="سبد شما خالی است" hint="از فروشگاه برج محصول اضافه کنید." /></PageContainer>
  }

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="تسویهٔ حساب" subtitle="روش تحویل را برای هر فروشنده انتخاب کنید و پرداخت را انجام دهید." />
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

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
          <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" useFlexGap>
            <Typography variant="subtitle1">مبلغ قابل پرداخت: <Money value={cart.total_rials} bold sx={{ fontSize: 18 }} /></Typography>
            <Button variant="contained" size="large" startIcon={<PaymentRounded />}
              disabled={pay.isPending} onClick={() => pay.mutate()}>
              {pay.isPending ? 'در حال پرداخت…' : 'پرداخت و ثبت سفارش'}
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
