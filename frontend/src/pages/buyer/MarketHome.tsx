/** فروشگاه بازار: فهرست عرضه‌های فعال با جست‌وجو و فیلتر */
import Box from '@mui/material/Box'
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
import Button from '@mui/material/Button'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { api } from '../../api/client'
import type { Category, Offer, Paged } from '../../api/types'
import { EmptyBox, ErrorBox, LoadingBox, Money, PageContainer, StatusChip } from '../../components/common'
import { DELIVERY_METHOD_LABELS, SUPPLY_SOURCE_LABELS, statusLabel } from '../../lib/format'
import { useAuth } from '../../state/auth'

function ProductCard({ offer }: { offer: Offer }) {
  const discounted = offer.compare_at_price_rials && offer.compare_at_price_rials > offer.price_rials
  return (
    <Card sx={{ height: '100%' }}>
      <CardActionArea component={RouterLink} to={`/offers/${offer.id}`} sx={{ height: '100%' }}>
        <Box sx={{
          height: 140, bgcolor: 'action.hover',
          backgroundImage: offer.images[0] ? `url(${offer.images[0]})` : undefined,
          backgroundSize: 'cover', backgroundPosition: 'center',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          {!offer.images[0] && (
            <Typography color="text.secondary" variant="h5" component="span" aria-hidden>
              {offer.title.slice(0, 2)}
            </Typography>
          )}
        </Box>
        <CardContent sx={{ pb: 2 }}>
          <Typography variant="subtitle1" fontWeight={700} noWrap>{offer.title}</Typography>
          <Typography variant="body2" color="text.secondary" noWrap>
            فروشنده: {offer.seller?.display_name} {offer.variant_label ? `— ${offer.variant_label}` : ''}
          </Typography>
          <Stack direction="row" spacing={1} sx={{ my: 1, flexWrap: 'wrap', gap: 0.5 }}>
            <Chip size="small" variant="outlined"
              label={offer.supply_source === 'supply_chain' ? 'تأمین از زنجیره' : 'موجودی فروشنده'} />
            {offer.delivery_methods.slice(0, 1).map((m) => (
              <Chip size="small" variant="outlined" key={m} label={DELIVERY_METHOD_LABELS[m] ?? m} />
            ))}
          </Stack>
          <Stack direction="row" justifyContent="space-between" alignItems="center">
            <Stack direction="row" spacing={1} alignItems="center">
              {discounted && (
                <Typography variant="body2" color="text.secondary" sx={{ textDecoration: 'line-through' }}>
                  <Money value={offer.compare_at_price_rials} />
                </Typography>
              )}
              <Money value={offer.price_rials} bold />
            </Stack>
            <Typography variant="caption" color={offer.available_qty > 0 ? 'text.secondary' : 'error'}>
              {offer.available_qty > 0 ? `موجودی: ${offer.available_qty.toLocaleString('fa-IR')}` : 'ناموجود'}
            </Typography>
          </Stack>
        </CardContent>
      </CardActionArea>
    </Card>
  )
}

export default function MarketHome() {
  const { activeMarket } = useAuth()
  const [q, setQ] = useState('')
  const [categoryId, setCategoryId] = useState('')
  const [inStock, setInStock] = useState(false)
  const [sort, setSort] = useState('newest')
  const [page, setPage] = useState(1)

  const marketId = activeMarket?.market_id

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
      <Box sx={{ mb: 3 }}>
        <Typography variant="h6" fontWeight={700}>{activeMarket?.market_name} — فروشگاه ساکنان</Typography>
        <Typography variant="body2" color="text.secondary">
          فقط محصولات تأییدشدهٔ مدیریت برج؛ با فروشندگان همان برج.
        </Typography>
      </Box>

      <Stack direction="row" spacing={1.5} sx={{ mb: 3, flexWrap: 'wrap', gap: 1 }}>
        <TextField size="small" label="جست‌وجو" value={q} onChange={(e) => { setQ(e.target.value); setPage(1) }}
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
        <Button variant={inStock ? 'contained' : 'outlined'} onClick={() => { setInStock(!inStock); setPage(1) }}>
          فقط موجودها
        </Button>
      </Stack>

      {offersQuery.isLoading && <LoadingBox />}
      {offersQuery.isError && <ErrorBox message={String(offersQuery.error)} />}
      {offersQuery.data && offersQuery.data.items.length === 0 && (
        <EmptyBox title="هنوز محصولی تأیید نشده" hint="پس از تأیید عرضه‌ها توسط مدیریت برج، اینجا نمایش داده می‌شود." />
      )}

      <Grid container spacing={2}>
        {offersQuery.data?.items.map((o) => (
          <Grid item key={o.id} xs={12} sm={6} md={4} lg={3}>
            <ProductCard offer={o} />
          </Grid>
        ))}
      </Grid>

      {offersQuery.data && offersQuery.data.total > 12 && (
        <Stack alignItems="center" sx={{ mt: 3 }}>
          <Pagination count={Math.ceil(offersQuery.data.total / 12)} page={page}
            onChange={(_, p) => { setPage(p); window.scrollTo(0, 0) }} />
        </Stack>
      )}
    </PageContainer>
  )
}
