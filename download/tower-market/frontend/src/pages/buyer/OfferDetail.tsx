/** لندینگ کالا — گالری، امتیاز فروشنده، مقایسهٔ قیمت با مشابه‌ها، نظرهای خریداران، افزودن به سبد */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Divider from '@mui/material/Divider'
import Grid from '@mui/material/Grid'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import StarRounded from '@mui/icons-material/StarRounded'
import StarOutlineRounded from '@mui/icons-material/StarOutlineRounded'
import Inventory2Rounded from '@mui/icons-material/Inventory2Rounded'
import LocalShippingRounded from '@mui/icons-material/LocalShippingRounded'
import AccessTimeRounded from '@mui/icons-material/AccessTimeRounded'
import TrendingDownRounded from '@mui/icons-material/TrendingDownRounded'
import TrendingUpRounded from '@mui/icons-material/TrendingUpRounded'
import BalanceRounded from '@mui/icons-material/BalanceRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link as RouterLink, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { Offer, Paged, Review } from '../../api/types'
import { EmptyBox, ErrorBox, FaDate, LoadingBox, Money, PageContainer } from '../../components/common'
import PriceComparisonCard from '../../components/PriceComparison'
import { DELIVERY_METHOD_LABELS, SUPPLY_SOURCE_LABELS, faDate } from '../../lib/format'
import { useAuth } from '../../state/auth'
import { useThemeMode } from '../../state/themeMode'
import { BRAND } from '../../theme'

/** نمایش ستاره‌ها بر اساس امتیاز (۱..۴) */
function Stars({ value, size = 16 }: { value: number; size?: number }) {
  return (
    <Stack direction="row" spacing={0.2} aria-label={`امتیاز ${value.toLocaleString('fa-IR')} از ۴`}>
      {[1, 2, 3, 4].map((i) => (
        i <= Math.round(value)
          ? <StarRounded key={i} sx={{ fontSize: size, color: 'secondary.main' }} />
          : <StarOutlineRounded key={i} sx={{ fontSize: size, color: 'text.disabled' }} />
      ))}
    </Stack>
  )
}

/* ── مقایسهٔ واقعی قیمت (v1.15): قیمت استاندارد بر اساس واحد + دلیل هر پیشنهاد ── */
interface CompareRow {
  offer_id: number
  title: string
  brand: string | null
  price_rials: number
  unit_qty: number | null
  unit_label: string | null
  unit_price_rials: number | null
  delivery_fee_rials: number
  updated_at: string | null
  reasons: string[]
  is_subject: boolean
  seller: string | null
}
interface CompareData {
  subject_offer_id: number
  unit_label: string | null
  items: CompareRow[]
  comparable_count: number
  limited: boolean
  limited_note: string | null
}

function RealPriceComparison({ offerId }: { offerId: string }) {
  const { brand } = useThemeMode()
  const { activeMarket } = useAuth()
  const q = useQuery({
    queryKey: ['real-compare', activeMarket?.market_id, offerId],
    queryFn: () => api<CompareData>(
      `/markets/${activeMarket?.market_id}/offers/${offerId}/compare`),
    enabled: !!activeMarket,
  })
  if (q.isLoading || q.isError) return null
  const data = q.data!
  // بدون دادهٔ کافی، مقایسهٔ واقعی نشان داده نمی‌شود تا گمراه‌کننده نباشد
  if (data.comparable_count < 2) return null
  const best = data.items[0]

  return (
    <Card sx={{ mt: 3 }}>
      <CardContent sx={{ p: { xs: 2.2, sm: 3 } }}>
        <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 1.5 }} flexWrap="wrap" useFlexGap>
          <Stack direction="row" alignItems="center" spacing={1}>
            <Typography variant="subtitle1">مقایسهٔ واقعی قیمت — بر پایهٔ واحد</Typography>
            {data.limited && (
              <Chip size="small" color="warning" label="مقایسهٔ محدود" sx={{ fontWeight: 800 }} />
            )}
          </Stack>
          <Typography variant="caption" color="text.secondary">
            قیمت هر {data.unit_label ?? 'واحد'} مبنای مقایسه است، نه قیمت بسته
          </Typography>
        </Stack>
        <Stack spacing={1}>
          {data.items.slice(0, 6).map((r) => (
            <Stack key={r.offer_id} direction="row" alignItems="center" spacing={1.2}
              sx={{
                p: 1.1, borderRadius: 2.5,
                border: '1px solid', borderColor: r.is_subject ? brand.teal : 'divider',
                bgcolor: r.is_subject ? 'action.selected' : 'transparent',
              }}
              flexWrap="wrap" useFlexGap>
              <Box sx={{ minWidth: 0, flex: 1 }}>
                <Typography variant="body2" fontWeight={r.is_subject ? 800 : 700}
                  sx={{ display: 'flex', alignItems: 'center', gap: 0.8, flexWrap: 'wrap' }}>
                  {r.title}
                  {r.is_subject && <Chip size="small" label="کالای حاضر" color="primary" sx={{ height: 20, fontSize: '0.62rem' }} />}
                  {r.offer_id === best.offer_id && !r.is_subject && (
                    <Chip size="small" color="success" label="قیمت واحد کمتر" sx={{ height: 20, fontSize: '0.62rem', fontWeight: 800 }} />
                  )}
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.3 }}>
                  {r.seller ?? ''}
                  {r.brand ? ` · ${r.brand}` : ''}
                  {r.updated_at ? ` · به‌روزرسانی: ${faDate(r.updated_at, false)}` : ''}
                </Typography>
                {r.reasons.length > 0 && (
                  <Stack direction="row" spacing={0.5} sx={{ mt: 0.5, flexWrap: 'wrap', rowGap: 0.4 }} useFlexGap>
                    {r.reasons.map((reason) => (
                      <Chip key={reason} size="small" variant="outlined"
                        label={reason} sx={{ height: 19, fontSize: '0.6rem', fontWeight: 700 }} />
                    ))}
                  </Stack>
                )}
              </Box>
              <Box sx={{ textAlign: 'left' }}>
                <Typography variant="body2" fontWeight={800}>
                  {r.unit_price_rials?.toLocaleString('fa-IR')} تومان
                  <span style={{ fontWeight: 500, fontSize: '0.72rem' }}> / {r.unit_label ?? 'واحد'}</span>
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  بسته: {r.price_rials.toLocaleString('fa-IR')} تومان
                  {r.delivery_fee_rials > 0 ? ` + ارسال ${r.delivery_fee_rials.toLocaleString('fa-IR')}` : ' · بدون هزینهٔ ارسال'}
                </Typography>
              </Box>
            </Stack>
          ))}
        </Stack>
        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
          هزینهٔ نهایی با روش دریافت انتخابی در صفحهٔ تسویه حساب و رسید شفاف سفارش محاسبه می‌شود.
        </Typography>
      </CardContent>
    </Card>
  )
}

/** بخش مقایسهٔ قیمت با محصولات مشابهِ همان دسته */
function PriceComparison({ offer }: { offer: Offer }) {
  const { brand } = useThemeMode()
  const { activeMarket } = useAuth()
  const q = useQuery({
    queryKey: ['similar-offers', activeMarket?.market_id, offer.category_id],
    queryFn: () => api<Paged<Offer>>(
      `/markets/${activeMarket?.market_id}/offers?category_id=${offer.category_id}&in_stock=true&page=1&page_size=24`),
    enabled: !!activeMarket && !!offer.category_id,
  })

  if (q.isLoading) return null
  const items = (q.data?.items ?? []).filter((o) => o.id !== offer.id)
  if (items.length === 0) return null

  const prices = items.map((o) => o.price_rials)
  const min = Math.min(...prices, offer.price_rials)
  const max = Math.max(...prices, offer.price_rials)
  const avg = Math.round(prices.reduce((a, b) => a + b, 0) / prices.length)
  const width = (v: number) => `${Math.max(8, ((v - min) / Math.max(max - min, 1)) * 92 + 8)}%`
  const cheaperCount = prices.filter((p) => p > offer.price_rials).length
  const position = cheaperCount === prices.length
    ? { label: 'ارزان‌ترین در این دسته', color: 'success.main' as const, icon: <TrendingDownRounded /> }
    : offer.price_rials > avg
      ? { label: 'گران‌تر از میانگین این دسته', color: 'warning.main' as const, icon: <TrendingUpRounded /> }
      : { label: 'نزدیک به میانگین این دسته', color: 'info.main' as const, icon: <BalanceRounded /> }

  const rows = [
    { label: 'کالای حاضر', value: offer.price_rials, highlight: true },
    { label: 'ارزان‌ترین مشابه', value: min },
    { label: `میانگین ${items.length.toLocaleString('fa-IR')} کالای مشابه`, value: avg },
    { label: 'گران‌ترین مشابه', value: max },
  ]

  return (
    <Card sx={{ mt: 3 }}>
      <CardContent sx={{ p: { xs: 2.2, sm: 3 } }}>
        <Stack direction="row" alignItems="center" spacing={1.4} sx={{ mb: 2 }}>
          <Box sx={{
            width: 38, height: 38, borderRadius: '11px', display: 'flex', alignItems: 'center',
            justifyContent: 'center', color: '#fff', background: brand.gradientPrimary,
            '& svg': { fontSize: 20 },
          }}>{position.icon}</Box>
          <Box>
            <Typography variant="subtitle1">مقایسهٔ قیمت در دستهٔ مشابه</Typography>
            <Typography variant="caption" color={position.color} sx={{ fontWeight: 800 }}>
              {position.label}
            </Typography>
          </Box>
        </Stack>

        <Stack spacing={1.5}>
          {rows.map((r) => (
            <Stack key={r.label} direction="row" alignItems="center" spacing={1.5}>
              <Typography variant="caption" sx={{ width: { xs: 88, sm: 160 }, flexShrink: 0, fontWeight: r.highlight ? 800 : 500 }}>
                {r.label}
              </Typography>
              <Box sx={{
                flexGrow: 1, height: 9, borderRadius: 6, overflow: 'hidden',
                bgcolor: 'action.hover',
              }}>
                <Box sx={{
                  width: width(r.value), height: '100%', borderRadius: 6,
                  background: r.highlight
                    ? brand.gradientPrimary
                    : brand.mode === 'day' ? 'rgba(13,148,136,0.30)' : 'rgba(45,212,191,0.30)',
                }} />
              </Box>
              <Money value={r.value} bold={r.highlight} sx={{
                fontSize: '0.8rem', color: r.highlight ? 'text.primary' : 'text.secondary',
                width: { xs: 96, sm: 120 }, textAlign: 'left',
              }} />
            </Stack>
          ))}
        </Stack>

        {items.length > 0 && (
          <>
            <Divider sx={{ my: 2.5 }} />
            <Typography variant="subtitle2" sx={{ mb: 1.6 }}>کالاهای مشابه</Typography>
            <Grid container spacing={1.4}>
              {items.slice(0, 4).map((o) => (
                <Grid item xs={6} md={3} key={o.id}>
                  <Card variant="outlined" sx={{
                    borderRadius: '13px', transition: 'transform .18s ease, box-shadow .18s ease',
                    '&:hover': { transform: 'translateY(-2px)', boxShadow: brand.shadow },
                  }}>
                    <CardActionArea component={RouterLink} to={`/offers/${o.id}`}>
                      <Box sx={{
                        height: 76, background: brand.gradientSoft, position: 'relative',
                        backgroundImage: o.images[0] ? `url(${o.images[0]})` : undefined,
                        backgroundSize: 'cover', backgroundPosition: 'center',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                      }}>
                        {!o.images[0] && (
                          <Typography variant="h6" color={brand.mode === 'day' ? BRAND.teal : BRAND.mint} fontWeight={900} aria-hidden>
                            {o.title.slice(0, 2)}
                          </Typography>
                        )}
                      </Box>
                      <CardContent sx={{ p: 1.2 }}>
                        <Typography variant="caption" noWrap display="block" fontWeight={700}>{o.title}</Typography>
                        <Money value={o.price_rials} bold sx={{
                          fontSize: '0.82rem',
                          color: brand.mode === 'day' ? BRAND.tealDeep : BRAND.mint,
                        }} />
                      </CardContent>
                    </CardActionArea>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </>
        )}
      </CardContent>
    </Card>
  )
}

/** بخش نظرهای خریداران */
function ReviewsSection({ offerId }: { offerId: string }) {
  const { activeMarket } = useAuth()
  const q = useQuery({
    queryKey: ['offer-reviews', offerId],
    queryFn: () => api<{ items: Review[]; count: number; avg_rating: number | null }>(
      `/markets/${activeMarket?.market_id}/offers/${offerId}/reviews`),
    enabled: !!activeMarket,
  })

  if (q.isLoading || q.isError) return null
  const { items, count, avg_rating } = q.data!

  return (
    <Card sx={{ mt: 3 }}>
      <CardContent sx={{ p: { xs: 2.2, sm: 3 } }}>
        <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 2 }} flexWrap="wrap" useFlexGap>
          <Stack direction="row" alignItems="center" spacing={1.6}>
            <Typography variant="subtitle1">نظرهای خریداران این کالا</Typography>
            {avg_rating != null && (
              <Stack direction="row" alignItems="center" spacing={0.8}>
                <Stars value={avg_rating} />
                <Typography variant="caption" dir="ltr" sx={{ fontWeight: 800, color: 'text.secondary' }}>
                  {avg_rating.toLocaleString('fa-IR')} ({count.toLocaleString('fa-IR')} نظر)
                </Typography>
              </Stack>
            )}
          </Stack>
        </Stack>

        {items.length === 0 ? (
          <EmptyBox title="هنوز نظری ثبت نشده"
            hint="اولین تجربهٔ خرید از این کالا را ثبت کنید تا دیگر ساکنان هم بخوانند." />
        ) : (
          <Stack spacing={1.8}>
            {items.map((r) => (
              <Box key={r.id} sx={{
                p: 1.8, borderRadius: '14px', bgcolor: 'action.hover',
                border: '1px solid', borderColor: 'divider',
                animation: 'popIn .3s ease both',
              }}>
                <Stack direction="row" alignItems="center" justifyContent="space-between" flexWrap="wrap" useFlexGap>
                  <Stack direction="row" alignItems="center" spacing={1.4}>
                    <Box sx={{
                      width: 30, height: 30, borderRadius: '50%', display: 'flex', alignItems: 'center',
                      justifyContent: 'center', background: 'linear-gradient(135deg, rgba(13,148,136,0.18), rgba(217,119,6,0.14))',
                      color: 'text.primary', fontSize: '0.72rem', fontWeight: 800,
                    }}>
                      {(r.buyer_name || 'س').slice(0, 2)}
                    </Box>
                    <Typography variant="caption" sx={{ fontWeight: 800 }}>{r.buyer_name}</Typography>
                    <Stars value={r.rating} size={13} />
                  </Stack>
                  <Typography variant="caption" color="text.secondary" sx={{ fontSize: '0.68rem' }}>
                    <FaDate value={r.created_at} withTime={false} />
                  </Typography>
                </Stack>
                {r.text && (
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 1, whiteSpace: 'pre-wrap' }}>
                    {r.text}
                  </Typography>
                )}
              </Box>
            ))}
          </Stack>
        )}
      </CardContent>
    </Card>
  )
}

export default function OfferDetail() {
  const { offerId } = useParams()
  const { activeMarket } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { brand, accent } = useThemeMode()
  const [qty, setQty] = useState(1)
  const [msg, setMsg] = useState<string | null>(null)
  const [imgIdx, setImgIdx] = useState(0)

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
  const discounted = offer.compare_at_price_rials && offer.compare_at_price_rials > offer.price_rials
  const offPercent = discounted ? Math.round((1 - offer.price_rials / (offer.compare_at_price_rials || 1)) * 100) : 0
  const infoChips = [
    { icon: <Inventory2Rounded />, text: `موجودی: ${offer.available_qty.toLocaleString('fa-IR')} ${offer.unit_label ?? ''}` },
    { icon: <AccessTimeRounded />, text: `آماده‌سازی: ~${offer.prep_hours.toLocaleString('fa-IR')} ساعت` },
    { icon: <LocalShippingRounded />, text: offer.delivery_methods.map((m) => DELIVERY_METHOD_LABELS[m] ?? m).join('، ') },
  ]

  return (
    <PageContainer maxWidth="md">
      <Card>
        <CardContent sx={{ p: { xs: 2, sm: 3 } }}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={3}>
            {/* گالری */}
            <Box sx={{ width: { xs: '100%', sm: 264 }, flexShrink: 0 }}>
              <Box sx={{
                width: '100%', height: 224, borderRadius: '16px', position: 'relative', overflow: 'hidden',
                background: brand.gradientSoft,
                backgroundImage: offer.images[imgIdx] ? `url(${offer.images[imgIdx]})` : undefined,
                backgroundSize: 'cover', backgroundPosition: 'center',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                boxShadow: `inset 0 0 0 1px ${brand.border}`,
              }}>
                {!offer.images[0] && (
                  <Typography sx={{ fontSize: '3.4rem', fontWeight: 900, color: brand.mode === 'day' ? BRAND.teal : BRAND.mint, opacity: 0.85 }} aria-hidden>
                    {offer.title.slice(0, 2)}
                  </Typography>
                )}
                {discounted && (
                  <Box sx={{
                    position: 'absolute', top: 10, insetInlineEnd: 10, px: 1.1, py: 0.35, borderRadius: 9,
                    bgcolor: 'rgba(217,119,6,0.92)', color: '#fff', fontSize: '0.7rem', fontWeight: 800,
                  }}>
                    {offPercent.toLocaleString('fa-IR')} درصد تخفیف
                  </Box>
                )}
              </Box>
              {offer.images.length > 1 && (
                <Stack direction="row" spacing={1} sx={{ mt: 1.2 }}>
                  {offer.images.slice(0, 4).map((u, i) => (
                    <Box key={u} component="button" type="button" aria-label={`تصویر ${(i + 1).toLocaleString('fa-IR')}`}
                      onClick={() => setImgIdx(i)}
                      sx={{
                        width: 52, height: 52, borderRadius: '10px', cursor: 'pointer',
                        border: '2px solid', borderColor: i === imgIdx ? brand.teal : 'transparent',
                        p: 0, overflow: 'hidden', background: brand.gradientSoft,
                        backgroundImage: `url(${u})`, backgroundSize: 'cover', backgroundPosition: 'center',
                      }} />
                  ))}
                </Stack>
              )}
            </Box>

            <Box sx={{ flexGrow: 1, minWidth: 0 }}>
              <Stack direction="row" alignItems="center" spacing={1} flexWrap="wrap" useFlexGap sx={{ mb: 0.8 }}>
                <Chip size="small" sx={{ bgcolor: brand.selectedBg, color: brand.selectedInk, fontWeight: 800 }}
                  label={SUPPLY_SOURCE_LABELS[offer.supply_source]} />
                {offer.seller_rating && (
                  <Stack direction="row" alignItems="center" spacing={0.5}
                    component={RouterLink} to={`/sellers/${offer.seller?.id}`}
                    sx={{ textDecoration: 'none', color: 'inherit' }}>
                    <Stars value={offer.seller_rating.avg} size={15} />
                    <Typography variant="caption" dir="ltr" color="text.secondary" sx={{ fontWeight: 800 }}>
                      {offer.seller_rating.avg.toLocaleString('fa-IR')} ({offer.seller_rating.count.toLocaleString('fa-IR')})
                    </Typography>
                  </Stack>
                )}
              </Stack>
              <Typography variant="h5" fontWeight={800}>{offer.title}</Typography>
              {offer.brand && <Typography variant="body2" color="text.secondary" sx={{ mt: 0.4 }}>برند: {offer.brand}</Typography>}

              <Typography variant="body2" color="primary" component={RouterLink} to={`/sellers/${offer.seller?.id}`}
                sx={{ textDecoration: 'none', display: 'inline-block', mt: 1, fontWeight: 700 }}>
                فروشنده: {offer.seller?.display_name} ←
              </Typography>

              <Stack direction="row" spacing={2} alignItems="baseline" sx={{ mt: 1.8, mb: 1.6 }} flexWrap="wrap" useFlexGap>
                <Money value={offer.price_rials} bold sx={{ fontSize: 26, ...accent }} />
                {discounted && (
                  <Typography color="text.secondary" sx={{ textDecoration: 'line-through' }}>
                    <Money value={offer.compare_at_price_rials} />
                  </Typography>
                )}
                <Typography variant="caption" color="text.secondary">/ {offer.unit_label ?? 'عدد'}</Typography>
              </Stack>

              <Stack direction="row" spacing={1.2} flexWrap="wrap" useFlexGap sx={{ rowGap: 0.8 }}>
                {infoChips.map((c) => (
                  <Stack key={c.text} direction="row" alignItems="center" spacing={0.7} sx={{
                    px: 1.4, py: 0.7, borderRadius: '11px', bgcolor: 'action.hover',
                    border: '1px solid', borderColor: 'divider',
                    '& svg': { fontSize: 16, color: brand.mode === 'day' ? BRAND.teal : BRAND.mint },
                  }}>
                    {c.icon}
                    <Typography variant="caption" sx={{ fontWeight: 700 }}>{c.text}</Typography>
                  </Stack>
                ))}
              </Stack>

              <Stack spacing={0.5} sx={{ mt: 2 }}>
                <Typography variant="body2">هزینهٔ تحویل: <Money value={offer.delivery_fee_rials} />
                  {offer.free_delivery_over_rials && <> — رایگان از <Money value={offer.free_delivery_over_rials} /></>}</Typography>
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

      {/* مقایسهٔ واقعی قیمت (بر پایهٔ واحد) + مقایسهٔ قیمت در دستهٔ مشابه */}
      <RealPriceComparison offerId={String(offerId)} />
      <PriceComparison offer={offer} />
      {/* شاهد قیمت بیرونی — بازهٔ نمونه‌هاست، نه تضمین کمترین قیمت (v1.16) */}
      <PriceComparisonCard marketId={activeMarket?.market_id ?? 0} offerId={offer.id} />

      {/* نظرهای خریداران */}
      <ReviewsSection offerId={String(offerId)} />
    </PageContainer>
  )
}
