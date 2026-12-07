/** فروشگاه بازار: بنر برج، فهرست عرضه‌های فعال با جست‌وجو و فیلتر، کارت‌های محصول برندمحور */
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardActionArea from '@mui/material/CardActionArea'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Grid from '@mui/material/Grid'
import MenuItem from '@mui/material/MenuItem'
import Pagination from '@mui/material/Pagination'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import SearchRounded from '@mui/icons-material/SearchRounded'
import StorefrontRounded from '@mui/icons-material/StorefrontRounded'
import WorkspacesRounded from '@mui/icons-material/WorkspacesRounded'
import BoltRounded from '@mui/icons-material/BoltRounded'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate, Link as RouterLink } from 'react-router-dom'
import { api } from '../../api/client'
import type { Category, Offer, Paged } from '../../api/types'
import { EmptyBox, ErrorBox, LoadingBox, Money, PageContainer } from '../../components/common'
import { DELIVERY_METHOD_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'
import { BRAND } from '../../theme'

function ProductCard({ offer }: { offer: Offer }) {
  const discounted = offer.compare_at_price_rials && offer.compare_at_price_rials > offer.price_rials
  const soldOut = offer.available_qty <= 0
  return (
    <Card sx={{
      height: '100%', overflow: 'hidden', transition: 'transform .2s ease, box-shadow .2s ease',
      '&:hover': { transform: 'translateY(-4px)', boxShadow: '0 14px 34px rgba(13,60,50,0.13)' },
    }}>
      <CardActionArea component={RouterLink} to={`/offers/${offer.id}`} sx={{ height: '100%' }}>
        <Box sx={{
          height: 150, position: 'relative',
          backgroundImage: offer.images[0] ? `url(${offer.images[0]})` : BRAND.gradientSoft,
          backgroundColor: offer.images[0] ? undefined : '#e7f3ef',
          backgroundSize: 'cover', backgroundPosition: 'center',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          {!offer.images[0] && (
            <Box sx={{
              width: 56, height: 56, borderRadius: '18px', display: 'flex', alignItems: 'center',
              justifyContent: 'center', bgcolor: 'rgba(255,255,255,0.75)',
              boxShadow: '0 4px 14px rgba(15,118,110,0.14)',
            }}>
              <Typography color={BRAND.tealDark} variant="h6" fontWeight={800} component="span" aria-hidden>
                {offer.title.slice(0, 2)}
              </Typography>
            </Box>
          )}
          {soldOut && (
            <Box sx={{
              position: 'absolute', top: 10, left: 10, px: 1.2, py: 0.4, borderRadius: 8,
              bgcolor: 'rgba(220,38,38,0.92)', color: '#fff', fontSize: '0.7rem', fontWeight: 800,
            }}>ناموجود</Box>
          )}
        </Box>
        <CardContent sx={{ pb: 2 }}>
          <Typography variant="subtitle1" fontWeight={800} noWrap sx={{ fontSize: '0.95rem' }}>{offer.title}</Typography>
          <Typography variant="body2" color="text.secondary" noWrap sx={{ fontSize: '0.78rem' }}>
            فروشنده: {offer.seller?.display_name} {offer.variant_label ? `— ${offer.variant_label}` : ''}
          </Typography>
          <Stack direction="row" spacing={0.8} sx={{ my: 1.2, flexWrap: 'wrap', gap: 0.5 }}>
            <Chip size="small"
              sx={{ bgcolor: 'rgba(15,118,110,0.08)', color: BRAND.tealDark, fontSize: '0.68rem', height: 22 }}
              label={offer.supply_source === 'supply_chain' ? 'تأمین از زنجیره' : 'موجودی فروشنده'} />
            {offer.delivery_methods.slice(0, 1).map((m) => (
              <Chip size="small" variant="outlined" key={m}
                sx={{ fontSize: '0.68rem', height: 22 }} label={DELIVERY_METHOD_LABELS[m] ?? m} />
            ))}
          </Stack>
          <Stack direction="row" justifyContent="space-between" alignItems="baseline">
            <Stack direction="row" spacing={1} alignItems="baseline">
              {discounted && (
                <Typography variant="body2" color="text.secondary" sx={{ textDecoration: 'line-through', fontSize: '0.75rem' }}>
                  <Money value={offer.compare_at_price_rials} />
                </Typography>
              )}
              <Money value={offer.price_rials} bold sx={{ color: BRAND.tealDark }} />
            </Stack>
            {!soldOut && (
              <Typography variant="caption" color="text.secondary">
                موجودی: {offer.available_qty.toLocaleString('fa-IR')}
              </Typography>
            )}
          </Stack>
        </CardContent>
      </CardActionArea>
    </Card>
  )
}

export default function MarketHome() {
  const { activeMarket, rolesForMarket } = useAuth()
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

  if (!marketId) return <LoadingBox />
  const allowedCats = (catsQuery.data?.items ?? []).filter((c) => c.is_allowed)

  return (
    <PageContainer>
      {/* بنر برج */}
      <Box sx={{
        borderRadius: '24px', px: { xs: 2.4, md: 4 }, py: { xs: 3, md: 4 }, mb: 3.5,
        position: 'relative', overflow: 'hidden', color: '#ecfdf5',
        background: BRAND.gradientPrimary,
        boxShadow: '0 18px 44px rgba(15,118,110,0.30)',
      }}>
        {/* حباب‌های تزئینی */}
        <Box sx={{ position: 'absolute', width: 280, height: 280, borderRadius: '50%', top: -110, left: -60, bgcolor: 'rgba(255,255,255,0.10)' }} />
        <Box sx={{ position: 'absolute', width: 170, height: 170, borderRadius: '50%', bottom: -70, left: '32%', bgcolor: 'rgba(255,255,255,0.07)' }} />
        <Stack direction={{ xs: 'column', md: 'row' }} alignItems={{ md: 'flex-end' }} justifyContent="space-between" spacing={2}
          sx={{ position: 'relative' }}>
          <Box>
            <Stack direction="row" alignItems="center" spacing={1.2} sx={{ mb: 1 }}>
              <StorefrontRounded sx={{ fontSize: 22, opacity: 0.9 }} />
              <Typography variant="caption" sx={{ letterSpacing: 1, opacity: 0.85, fontWeight: 700 }}>
                فروشگاه ساکنان
              </Typography>
            </Stack>
            <Typography variant="h5" fontWeight={800} sx={{ color: '#fff' }}>
              {activeMarket?.market_name}
            </Typography>
            <Typography variant="body2" sx={{ mt: 0.8, opacity: 0.85, maxWidth: 520, lineHeight: 1.9 }}>
              فقط محصولات تأییدشدهٔ مدیریت برج؛ از فروشندگان همان برج — سفارش بدهید، در لابی تحویل بگیرید.
            </Typography>
          </Box>
          {!canSell && (
            <Button
              onClick={() => navigate('/apply')}
              startIcon={<WorkspacesRounded />}
              sx={{
                bgcolor: 'rgba(255,255,255,0.92)', color: BRAND.tealDark, fontWeight: 800,
                px: 2.6, py: 1.2, borderRadius: '14px', flexShrink: 0,
                boxShadow: '0 8px 22px rgba(3,48,42,0.25)',
                '&:hover': { bgcolor: '#ffffff', transform: 'translateY(-1px)' },
              }}
            >
              فروشندهٔ خرد شوید
            </Button>
          )}
        </Stack>
      </Box>

      {/* فیلترها */}
      <Stack direction="row" spacing={1.5} sx={{ mb: 3, flexWrap: 'wrap', gap: 1 }}>
        <TextField size="small" label="جست‌وجو" value={q} onChange={(e) => { setQ(e.target.value); setPage(1) }}
          InputProps={{ startAdornment: <SearchRounded sx={{ fontSize: 18, color: 'text.secondary', ml: 0.5 }} /> }}
          sx={{ minWidth: 220, flexGrow: 1, bgcolor: '#fff', borderRadius: '12px' }} />
        <TextField size="small" select label="دسته" value={categoryId}
          onChange={(e) => { setCategoryId(e.target.value); setPage(1) }} sx={{ minWidth: 160, bgcolor: '#fff', borderRadius: '12px' }}>
          <MenuItem value="">همه</MenuItem>
          {allowedCats.map((c) => <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>)}
        </TextField>
        <TextField size="small" select label="مرتب‌سازی" value={sort}
          onChange={(e) => setSort(e.target.value)} sx={{ minWidth: 150, bgcolor: '#fff', borderRadius: '12px' }}>
          <MenuItem value="newest">جدیدترین</MenuItem>
          <MenuItem value="price_asc">ارزان‌ترین</MenuItem>
          <MenuItem value="price_desc">گران‌ترین</MenuItem>
        </TextField>
        <Button variant={inStock ? 'contained' : 'outlined'} color={inStock ? 'primary' : 'inherit'}
          onClick={() => { setInStock(!inStock); setPage(1) }}
          startIcon={<BoltRounded />}
          sx={inStock ? {} : { bgcolor: '#fff', borderColor: 'rgba(15,46,40,0.15)' }}>
          فقط موجودها
        </Button>
      </Stack>

      {offersQuery.isLoading && <LoadingBox />}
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
