/** سبد خرید چندفروشنده‌ای — تفکیک فروشندگان + بررسی‌ نهایی تحویل */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import IconButton from '@mui/material/IconButton'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import DeleteIcon from '@mui/icons-material/Delete'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { CartSummary } from '../../api/types'
import { EmptyBox, ErrorBox, LoadingBox, Money, PageContainer, PageHeader } from '../../components/common'
import { DELIVERY_METHOD_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'

export default function CartPage() {
  const { activeMarket } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['cart', activeMarket?.market_id],
    queryFn: () => api<CartSummary>(`/markets/${activeMarket?.market_id}/cart`),
    enabled: !!activeMarket,
  })

  const updateQty = useMutation({
    mutationFn: ({ itemId, qty }: { itemId: number; qty: number }) =>
      api(`/markets/${activeMarket?.market_id}/cart/items/${itemId}`, { method: 'PATCH', body: { qty } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['cart'] }),
    onError: (e) => setError(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const removeItem = useMutation({
    mutationFn: (itemId: number) =>
      api(`/markets/${activeMarket?.market_id}/cart/items/${itemId}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['cart'] }),
    onError: (e) => setError(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const goToCheckout = () => {
    queryClient.invalidateQueries({ queryKey: ['cart'] })
    navigate('/checkout')
  }

  if (q.isLoading) return <LoadingBox />
  const cart = q.data
  const empty = !cart || cart.sellers.length === 0

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="سبد خرید" subtitle="خرید از چند فروشنده به سفارش‌های مستقل تفکیک می‌شود." />
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      {empty ? <EmptyBox title="سبد شما خالی است" hint="از فروشگاه برج محصول اضافه کنید." />
        : (
          <>
            {cart!.sellers.map((g) => (
              <Card key={g.seller_profile_id} sx={{ mb: 2 }}>
                <CardContent>
                  <Typography fontWeight={700} sx={{ mb: 1 }}>
                    فروشنده #{g.seller_profile_id.toLocaleString('fa-IR')}
                  </Typography>
                  <Divider sx={{ mb: 1.5 }} />
                  {g.items.map((it) => (
                    <Stack key={it.cart_item_id} direction="row" alignItems="center" spacing={2}
                      sx={{ py: 1, flexWrap: 'wrap', gap: 1 }}>
                      <Stack sx={{ flexGrow: 1, minWidth: 180 }}>
                        <Typography variant="body1">عرضهٔ #{it.offer_id.toLocaleString('fa-IR')}</Typography>
                        <Typography variant="caption" color={it.in_stock ? 'text.secondary' : 'error'}>
                          {it.in_stock ? `موجودی: ${it.available_qty.toLocaleString('fa-IR')}` : 'موجودی کافی نیست'}
                        </Typography>
                      </Stack>
                      <TextField size="small" type="number" value={it.qty} sx={{ width: 90 }}
                        onChange={(e) => updateQty.mutate({ itemId: it.cart_item_id, qty: Number(e.target.value) })} />
                      <Money value={it.total_price_rials} bold />
                      <IconButton aria-label="حذف" onClick={() => removeItem.mutate(it.cart_item_id)}>
                        <DeleteIcon />
                      </IconButton>
                    </Stack>
                  ))}
                  <Divider sx={{ my: 1.5 }} />
                  <Stack direction="row" justifyContent="space-between">
                    <Typography variant="body2">جمع اقلام: <Money value={g.subtotal_rials} /></Typography>
                    <Typography variant="body2">هزینهٔ تحویل: <Money value={g.delivery_fee_rials} /></Typography>
                  </Stack>
                </CardContent>
              </Card>
            ))}
            <Card>
              <CardContent>
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <Typography variant="subtitle1">مبلغ قابل پرداخت: <Money value={cart!.total_rials} bold sx={{ fontSize: 18 }} /></Typography>
                  <Button variant="contained" size="large" onClick={goToCheckout}>
                    ادامهٔ خرید و انتخاب تحویل
                  </Button>
                </Stack>
                <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
                  هزینه و بازهٔ تحویل هر فروشنده جدا محاسبه می‌شود؛ پس از پرداخت، هر زیرسفارش مستقل انجام می‌شود.
                </Typography>
              </CardContent>
            </Card>
          </>
        )}
    </PageContainer>
  )
}
