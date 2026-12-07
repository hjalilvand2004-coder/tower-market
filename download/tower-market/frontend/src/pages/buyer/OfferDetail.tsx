/** جزئیات عرضه + افزودن به سبد */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link as RouterLink, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { Offer } from '../../api/types'
import { ErrorBox, LoadingBox, Money, PageContainer } from '../../components/common'
import { DELIVERY_METHOD_LABELS, SUPPLY_SOURCE_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'

export default function OfferDetail() {
  const { offerId } = useParams()
  const { activeMarket } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [qty, setQty] = useState(1)
  const [msg, setMsg] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['offer', offerId],
    queryFn: () => api<Offer>(`/markets/${activeMarket?.market_id}/offers/${offerId}`),
    enabled: !!activeMarket,
  })

  const addMutation = useMutation({
    mutationFn: () => api(`/markets/${activeMarket?.market_id}/cart/items`,
      { body: { offer_id: Number(offerId), qty } }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cart'] })
      setMsg('به سبد اضافه شد ✓')
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>
  const offer = q.data!
  const maxQty = offer.max_order_qty ?? Math.max(offer.available_qty, 1)
  const deliveryFee = offer.free_delivery_over_rials && qty * offer.price_rials >= offer.free_delivery_over_rials ? 0 : offer.delivery_fee_rials

  return (
    <PageContainer maxWidth="md">
      <Card>
        <CardContent sx={{ p: { xs: 2, sm: 3 } }}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={3}>
            <Box sx={{
              width: { xs: '100%', sm: 260 }, height: 220, borderRadius: 2, bgcolor: 'action.hover',
              backgroundImage: offer.images[0] ? `url(${offer.images[0]})` : undefined,
              backgroundSize: 'cover', backgroundPosition: 'center', flexShrink: 0,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              {!offer.images[0] && <Typography variant="h2" color="text.secondary" aria-hidden>{offer.title.slice(0, 2)}</Typography>}
            </Box>
            <Box sx={{ flexGrow: 1, minWidth: 0 }}>
              <Typography variant="h6" fontWeight={700}>{offer.title}</Typography>
              {offer.brand && <Typography variant="body2" color="text.secondary">برند: {offer.brand}</Typography>}
              <Stack direction="row" spacing={1} sx={{ my: 1.5 }}>
                <Typography variant="body2" color="primary.main" component={RouterLink} to={`/sellers/${offer.seller?.id}`} sx={{ textDecoration: 'none' }}>
                  فروشنده: {offer.seller?.display_name}
                </Typography>
              </Stack>
              <Stack direction="row" spacing={2} alignItems="baseline" sx={{ mb: 1 }}>
                <Money value={offer.price_rials} bold sx={{ fontSize: 22 }} />
                {offer.compare_at_price_rials && offer.compare_at_price_rials > offer.price_rials && (
                  <Typography color="text.secondary" sx={{ textDecoration: 'line-through' }}>
                    <Money value={offer.compare_at_price_rials} />
                  </Typography>
                )}
              </Stack>
              <Stack spacing={0.5}>
                <Typography variant="body2">منبع تأمین: {SUPPLY_SOURCE_LABELS[offer.supply_source]}</Typography>
                <Typography variant="body2">موجودی قابل سفارش: {offer.available_qty.toLocaleString('fa-IR')} {offer.unit_label ?? ''}</Typography>
                <Typography variant="body2">زمان آماده‌سازی: حدود {offer.prep_hours.toLocaleString('fa-IR')} ساعت</Typography>
                <Typography variant="body2">روش‌های تحویل: {offer.delivery_methods.map((m) => DELIVERY_METHOD_LABELS[m] ?? m).join('، ')}</Typography>
                <Typography variant="body2">هزینهٔ تحویل: <Money value={offer.delivery_fee_rials} /></Typography>
                {offer.free_delivery_over_rials && (
                  <Typography variant="body2">تحویل رایگان از <Money value={offer.free_delivery_over_rials} /></Typography>
                )}
                {offer.storage_conditions && <Typography variant="body2">شرایط نگهداری: {offer.storage_conditions}</Typography>}
                {offer.expiry_note && <Typography variant="body2">تازگی/انقضا: {offer.expiry_note}</Typography>}
              </Stack>
              {offer.description && (
                <>
                  <Divider sx={{ my: 2 }} />
                  <Typography variant="body2" color="text.secondary">{offer.description}</Typography>
                </>
              )}

              <Divider sx={{ my: 2 }} />
              <Stack direction="row" spacing={2} alignItems="center" flexWrap="wrap" useFlexGap>
                <TextField size="small" label="تعداد" type="number" value={qty}
                  onChange={(e) => setQty(Math.max(offer.min_order_qty, Math.min(Number(e.target.value) || 1, maxQty)))}
                  sx={{ width: 110 }} />
                <Typography variant="body2">مبلغ این سبد: <Money value={qty * offer.price_rials + deliveryFee} bold /></Typography>
                <Button variant="contained" size="large"
                  disabled={offer.available_qty <= 0 || addMutation.isPending}
                  onClick={() => addMutation.mutate()}>
                  افزودن به سبد
                </Button>
                <Button variant="text" size="large" href="/cart">رفتن به سبد</Button>
              </Stack>
              {msg && <Alert severity={msg.endsWith('✓') ? 'success' : 'error'} sx={{ mt: 2 }}>{msg}</Alert>}
            </Box>
          </Stack>
        </CardContent>
      </Card>
    </PageContainer>
  )
}
