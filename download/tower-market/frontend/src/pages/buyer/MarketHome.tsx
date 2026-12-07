/** فروشگاه بازار v2 — بنر گرادیانی با بافت و آمار، اسکلتون بارگذاری، کارت‌های محصول لوکس */
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Grid from '@mui/material/Grid'
import MenuItem from '@mui/material/MenuItem'
import Pagination from '@mui/material/Pagination'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import SearchRounded from '@mui/icons-material/SearchRounded'
import StorefrontRounded from '@mui/icons-material/StorefrontRounded'
import WorkspacesRounded from '@mui/icons-material/WorkspacesRounded'
import BoltRounded from '@mui/icons-material/BoltRounded'
import Inventory2Rounded from '@mui/icons-material/Inventory2Rounded'
import CategoryRounded from '@mui/icons-material/CategoryRounded'
import QrCode2Rounded from '@mui/icons-material/QrCode2Rounded'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate, Link as RouterLink } from 'react-router-dom'
import { api } from '../../api/client'
import type { Category, Offer, Paged } from '../../api/types'
import { EmptyBox, ErrorBox, Money, PageContainer } from '../../components/common'
import { DELIVERY_METHOD_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'
import { useThemeMode } from '../../state/themeMode'
import { BRAND } from '../../theme'
import StarRounded from '@mui/icons-material/StarRounded'

function ProductCardSkeleton() {
  return (
    <Card sx={{ height: '100%', overflow: 'hidden' }}>
      <Skeleton variant="rectangular" height={150} sx={{ borderRadius: 0 }} />
      <CardContent>
        <Skeleton height={24} width="85%" />
        <Skeleton height={18} width="60%" />
        <Skeleton height={30} width="75%" sx={{ mt: 1.4 }} />
      </CardContent>
    </Card>
  )
}

function ProductCard({ offer }: { offer: Offer }) {
  const { accent, brand } = useThemeMode()
  const discounted = offer.compare_at_price_rials && offer.compare_at_price_rials > offer.price_rials
  const soldOut = offer.available_qty <= 0
  return (
    <Card sx={{
      height: '100%', overflow: 'hidden', transition: 'transform .25s ease, box-shadow .25s ease',
      '&:hover': { transform: 'translateY(-5px)', boxShadow: brand.shadowHover },
      // زوم تصویر با هاور
      '& .offer-img': { transition: 'transform .35s ease' },
      '&:hover .offer-img': { transform: 'scale(1.06)' },
    }}>
      <CardActionArea component={RouterLink} to={`/offers/${offer.id}`} sx={{ height: '100%' }}>
        <Box sx={{
          height: 152, position: 'relative', overflow: 'hidden',
          background: brand.gradientSoft,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          {offer.images[0] ? (
            <Box className="offer-img" sx={{
              position: 'absolute', inset: 0,
              backgroundImage: `url(${offer.images[0]})`,
              backgroundSize: 'cover', backgroundPosition: 'center',
            }} />
          ) : (
            <>
              {/* بافت نقطه‌ای پشت مونوگرام */}
              <Box className="offer-img" sx={{
                position: 'absolute', inset: 0, opacity: 0.6,
                backgroundImage: `radial-gradient(${brand.dotTexture} 1.2px, transparent 1.6px)`,
                backgroundSize: '18px 18px',
              }} />
              <Box className="offer-img" sx={{
                width: 60, height: 60, borderRadius: '19px', display: 'flex', alignItems: 'center',
                justifyContent: 'center', position: 'relative',
                background: brand.mode === 'day' ? 'rgba(255,255,255,0.85)' : brand.paper,
                backdropFilter: 'blur(6px)',
                boxShadow: '0 8px 22px rgba(13,148,136,0.18)',
                border: `1px solid ${brand.border}`,
              }}>
                <Typography color={brand.mode === 'day' ? BRAND.tealDark : BRAND.mint} variant="h5" fontWeight={900} component="span" aria-hidden>
                  {offer.title.slice(0, 2)}
                </Typography>
              </Box>
            </>
          )}
          {soldOut ? (
            <Box sx={{
              position: 'absolute', top: 10, left: 10, px: 1.3, py: 0.45, borderRadius: 9,
              bgcolor: 'rgba(220,38,38,0.92)', color: '#fff', fontSize: '0.7rem', fontWeight: 800,
              backdropFilter: 'blur(4px)', boxShadow: '0 4px 12px rgba(220,38,38,0.3)',
            }}>ناموجود</Box>
          ) : (
            <Box sx={{
              position: 'absolute', top: 10, left: 10, px: 1.1, py: 0.4, borderRadius: 8,
              bgcolor: brand.mode === 'day' ? 'rgba(255,255,255,0.88)' : brand.paper,
              color: brand.mode === 'day' ? BRAND.tealDeep : BRAND.mint, fontSize: '0.66rem',
              fontWeight: 800, backdropFilter: 'blur(4px)',
              border: `1px solid ${brand.border}`,
            }}>
              موجودی {offer.available_qty.toLocaleString('fa-IR')}
            </Box>
          )}
        </Box>
        <CardContent sx={{ pb: 2 }}>
          <Typography variant="subtitle1" fontWeight={800} noWrap sx={{ fontSize: '0.95rem' }}>{offer.title}</Typography>
          <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mt: 0.2 }}>
            <Typography variant="body2" color="text.secondary" noWrap sx={{ fontSize: '0.76rem' }}>
              فروشنده: {offer.seller?.display_name} {offer.variant_label ? `— ${offer.variant_label}` : ''}
            </Typography>
            {offer.seller_rating && (
              <Stack direction="row" alignItems="center" spacing={0.3} sx={{ flexShrink: 0 }}
                title={`${offer.seller_rating.count} نظر`}>
                <StarRounded sx={{ fontSize: 14, color: brand.amberLight }} />
                <Typography variant="caption" sx={{ fontSize: '0.7rem', fontWeight: 800, color: 'text.secondary' }} dir="ltr">
                  {offer.seller_rating.avg.toLocaleString('fa-IR')}
                </Typography>
              </Stack>
            )}
          </Stack>
          <Stack direction="row" spacing={0.8} sx={{ my: 1.3, flexWrap: 'wrap', gap: 0.5 }}>
            <Chip size="small"
              sx={{ bgcolor: 'rgba(13,148,136,0.09)', color: BRAND.tealDeep, fontSize: '0.68rem', height: 23, border: '1px solid rgba(13,148,136,0.14)' }}
              label={offer.supply_source === 'supply_chain' ? 'تأمین از زنجیره' : 'موجودی فروشنده'} />
            {offer.delivery_methods.slice(0, 1).map((m) => (
              <Chip size="small" variant="outlined" key={m}
                sx={{ fontSize: '0.68rem', height: 23 }} label={DELIVERY_METHOD_LABELS[m] ?? m} />
            ))}
          </Stack>
          <Stack direction="row" justifyContent="space-between" alignItems="baseline" sx={{ pt: 0.4 }}>
            <Stack direction="row" spacing={1} alignItems="baseline">
              {discounted && (
                <Typography variant="body2" color="text.secondary" sx={{ textDecoration: 'line-through', fontSize: '0.74rem' }}>
                  <Money value={offer.compare_at_price_rials} />
                </Typography>
              )}
              <Money value={offer.price_rials} bold sx={{ fontSize: '1.02rem', ...accent }} />
            </Stack>
          </Stack>
        </CardContent>
      </CardActionArea>
    </Card>
  )
}

export default function MarketHome() {
  const { activeMarket, rolesForMarket } = useAuth()
  const { brand } = useThemeMode()
  const navigate = useNavigate()
  const [q, setQ] = useState('')
  const [categoryId, setCategoryId] = useState('')
  const [inStock, setInStock] = useState(false)
  const [sort, setSort] = useState('newest')
  const [page, setPage] = useState(1)

  const marketId = activeMarket?.market_id
  const roles = marketId ? rolesForMarket(marketId) : []
  const canSell = roles.includes('seller')

  const catsQuery = useQuery({
    queryKey: ['categories', marketId],
    queryFn: () => api<{ items: Category[] }>(`/markets/${marketId}/categories`),
    enabled: !!marketId,
  })

  const offersQuery = useQuery({
    queryKey: ['offers', marketId, q, categoryId, inStock, sort, page],
    queryFn: () => {
      const p = new URLSearchParams({ page: String(page), page_size: '12', sort })
      if (q.trim()) p.set('q', q.trim())
      if (categoryId) p.set('category_id', categoryId)
      if (inStock) p.set('in_stock', 'true')
      return api<Paged<Offer>>(`/markets/${marketId}/offers?${p.toString()}`)
    },
    enabled: !!marketId,
  })

  if (!marketId) return <EmptyBox title="ابتدا عضو یک برج شوید" hint="از منوی «عضویت در برج‌ها» با کد عضویت مدیر، وارد برج خود شوید." />
  const allowedCats = (catsQuery.data?.items ?? []).filter((c) => c.is_allowed)
  const heroStats = [
    { icon: <Inventory2Rounded />, label: 'محصول فعال', value: offersQuery.data?.total },
    { icon: <CategoryRounded />, label: 'دستهٔ فروش', value: allowedCats.length },
  ]

  return (
    <PageContainer>
      {/* بنر گرادیانی برج */}
      <Box sx={{
        borderRadius: '28px', px: { xs: 2.6, md: 4.2 }, py: { xs: 3.2, md: 4.2 }, mb: 3.5,
        position: 'relative', overflow: 'hidden', color: '#ecfdf5',
        background: BRAND.gradientHero,
        boxShadow: '0 24px 60px rgba(6,78,59,0.35)',
        // حلقه‌های تزئینی
        '&::before': {
          content: '""', position: 'absolute', width: 460, height: 460, borderRadius: '50%',
          top: -180, left: -120, border: '1.5px solid rgba(255,255,255,0.10)',
        },
        '&::after': {
          content: '""', position: 'absolute', width: 300, height: 300, borderRadius: '50%',
          bottom: -140, left: '30%', border: '1.5px dashed rgba(255,255,255,0.10)',
        },
      }}>
        {/* بافت نقطه‌ای */}
        <Box sx={{
          position: 'absolute', inset: 0, opacity: 0.55,
          backgroundImage: 'radial-gradient(rgba(255,255,255,0.09) 1px, transparent 1.4px)',
          backgroundSize: '24px 24px',
          maskImage: 'radial-gradient(ellipse at 85% 20%, black 0%, transparent 70%)',
          WebkitMaskImage: 'radial-gradient(ellipse at 85% 20%, black 0%, transparent 70%)',
        }} />
        <Stack direction={{ xs: 'column', md: 'row' }} alignItems={{ xs: 'stretch', md: 'flex-end' }}
          justifyContent="space-between" spacing={2.5} sx={{ position: 'relative' }}>
          <Box>
            <Stack direction="row" alignItems="center" spacing={1.2} sx={{ mb: 1.2, flexWrap: 'wrap', gap: 0.8 }}>
              <StorefrontRounded sx={{ fontSize: 20, opacity: 0.92 }} />
              <Typography variant="caption" sx={{ letterSpacing: 1.4, opacity: 0.85, fontWeight: 800, fontSize: '0.66rem' }}>
                فروشگاه ساکنان
              </Typography>
              <Chip size="small" icon={<QrCode2Rounded sx={{ fontSize: 14 }} />} dir="ltr"
                label={activeMarket?.market_code}
                sx={{ bgcolor: 'rgba(255,255,255,0.14)', color: '#ecfdf5', fontWeight: 800, fontFamily: 'monospace', '& .MuiChip-icon': { color: '#ecfdf5' } }} />
            </Stack>
            <Typography variant="h4" fontWeight={900} sx={{ color: '#fff', fontSize: { xs: '1.5rem', md: '1.9rem' }, letterSpacing: -0.5 }}>
              {activeMarket?.market_name}
            </Typography>
            <Typography variant="body2" sx={{ mt: 1, opacity: 0.85, maxWidth: 560, lineHeight: 2 }}>
              فقط محصولات تأییدشدهٔ مدیریت برج؛ از فروشندگان همان برج — سفارش بدهید، در لابی تحویل بگیرید.
            </Typography>
            {/* آمار شیشه‌ای */}
            <Stack direction="row" spacing={1.4} sx={{ mt: 2.4, flexWrap: 'wrap', gap: 1 }}>
              {heroStats.map((s) => (
                <Stack key={s.label} direction="row" alignItems="center" spacing={1.1} sx={{
                  px: 1.8, py: 0.9, borderRadius: '13px', bgcolor: 'rgba(255,255,255,0.10)',
                  backdropFilter: 'blur(10px)', WebkitBackdropFilter: 'blur(10px)',
                  border: '1px solid rgba(255,255,255,0.16)',
                }}>
                  <Box sx={{ '& svg': { fontSize: 18, opacity: 0.9 } }}>{s.icon}</Box>
                  <Typography variant="subtitle2" sx={{ color: '#fff' }}>
                    {s.value != null ? s.value.toLocaleString('fa-IR') : '—'}
                  </Typography>
                  <Typography variant="caption" sx={{ opacity: 0.75 }}>{s.label}</Typography>
                </Stack>
              ))}
            </Stack>
          </Box>
          {!canSell && (
            <Button
              onClick={() => navigate('/apply')}
              startIcon={<WorkspacesRounded />}
              sx={{
                bgcolor: 'rgba(255,255,255,0.94)', color: BRAND.tealDeep, fontWeight: 800,
                px: 2.8, py: 1.35, borderRadius: '15px', flexShrink: 0, alignSelf: { xs: 'stretch', md: 'auto' },
                boxShadow: '0 10px 26px rgba(3,48,42,0.3)',
                '&:hover': { bgcolor: '#ffffff', transform: 'translateY(-2px)', boxShadow: '0 14px 34px rgba(3,48,42,0.38)' },
              }}
            >
              فروشندهٔ خرد شوید
            </Button>
          )}
        </Stack>
      </Box>

      {/* فیلترها — نوار شیشه‌ای */}
      <Stack direction="row" spacing={1.5} sx={{
        mb: 3.2, flexWrap: 'wrap', gap: 1.2, p: 1.6, borderRadius: '20px',
        bgcolor: brand.paperGlassSoft, backdropFilter: 'blur(10px)', WebkitBackdropFilter: 'blur(10px)',
        border: `1px solid ${brand.border}`, boxShadow: brand.shadow,
      }}>
        <TextField size="small" label="جست‌وجو" value={q} onChange={(e) => { setQ(e.target.value); setPage(1) }}
          InputProps={{ startAdornment: <SearchRounded sx={{ fontSize: 18, color: BRAND.teal, ml: 0.5 }} /> }}
          sx={{ minWidth: 220, flexGrow: 1 }} />
        <TextField size="small" select label="دسته" value={categoryId}
          onChange={(e) => { setCategoryId(e.target.value); setPage(1) }} sx={{ minWidth: 160 }}>
          <MenuItem value="">همه</MenuItem>
          {allowedCats.map((c) => <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>)}
        </TextField>
        <TextField size="small" select label="مرتب‌سازی" value={sort}
          onChange={(e) => setSort(e.target.value)} sx={{ minWidth: 150 }}>
          <MenuItem value="newest">جدیدترین</MenuItem>
          <MenuItem value="price_asc">ارزان‌ترین</MenuItem>
          <MenuItem value="price_desc">گران‌ترین</MenuItem>
        </TextField>
        <Button variant={inStock ? 'contained' : 'outlined'} color={inStock ? 'primary' : 'inherit'}
          onClick={() => { setInStock(!inStock); setPage(1) }}
          startIcon={<BoltRounded />}
          sx={inStock ? {} : { bgcolor: brand.mode === 'day' ? '#fff' : 'transparent', borderColor: brand.border }}>
          فقط موجودها
        </Button>
      </Stack>

      {offersQuery.isLoading && (
        <Grid container spacing={2.2}>
          {Array.from({ length: 8 }).map((_, i) => (
            <Grid item key={i} xs={12} sm={6} md={4} lg={3}>
              <ProductCardSkeleton />
            </Grid>
          ))}
        </Grid>
      )}
      {offersQuery.isError && <ErrorBox message={String(offersQuery.error)} />}
      {offersQuery.data && offersQuery.data.items.length === 0 && (
        <EmptyBox title="هنوز محصولی تأیید نشده" hint="پس از تأیید عرضه‌ها توسط مدیریت برج، اینجا نمایش داده می‌شود." />
      )}

      <Grid container spacing={2.2}>
        {offersQuery.data?.items.map((o) => (
          <Grid item key={o.id} xs={12} sm={6} md={4} lg={3}>
            <ProductCard offer={o} />
          </Grid>
        ))}
      </Grid>

      {offersQuery.data && offersQuery.data.total > 12 && (
        <Stack alignItems="center" sx={{ mt: 3.5 }}>
          <Pagination count={Math.ceil(offersQuery.data.total / 12)} page={page}
            onChange={(_, p) => { setPage(p); window.scrollTo(0, 0) }} />
        </Stack>
      )}
    </PageContainer>
  )
}
