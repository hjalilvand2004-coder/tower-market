/** صفحهٔ فروشنده — نمای عمومی بدون اطلاعات خصوصی */
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import Grid from '@mui/material/Grid'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { Link as RouterLink, useParams } from 'react-router-dom'
import { api } from '../../api/client'
import type { Offer, SellerPublic } from '../../api/types'
import { ErrorBox, LoadingBox, Money, PageContainer } from '../../components/common'
import { useAuth } from '../../state/auth'

export default function SellerPage() {
  const { sellerId } = useParams()
  const { activeMarket } = useAuth()

  const q = useQuery({
    queryKey: ['seller-public', sellerId],
    queryFn: () => api<SellerPublic & { offers: Offer[] }>(`/markets/${activeMarket?.market_id}/sellers/${sellerId}`),
    enabled: !!activeMarket,
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>
  const s = q.data!

  return (
    <PageContainer maxWidth="lg">
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" fontWeight={700}>{s.display_name}</Typography>
          {s.description && <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>{s.description}</Typography>}
          <Stack direction="row" spacing={2} sx={{ mt: 1.5, flexWrap: 'wrap', gap: 1 }}>
            <Typography variant="body2">دسته‌های مجاز: {s.categories.join('، ')}</Typography>
            {s.working_hours?.start && s.working_hours?.end && (
              <Typography variant="body2" dir="ltr">
                ساعات فعالیت: {s.working_hours.start} تا {s.working_hours.end}
              </Typography>
            )}
          </Stack>
          <Divider sx={{ my: 2 }} />
          <Typography variant="caption" color="text.secondary">
            مشخصات تماس و واحد ساکنان عمومی نیست؛ ارتباط سفارش از طریق سامانه انجام می‌شود.
          </Typography>
        </CardContent>
      </Card>

      <Typography variant="subtitle1" sx={{ mb: 2 }}>عرضه‌های فعال</Typography>
      <Grid container spacing={2}>
        {(s.offers ?? []).map((o) => (
          <Grid item key={o.id} xs={12} sm={6} md={4}>
            <Card component={RouterLink} to={`/offers/${o.id}`} sx={{ textDecoration: 'none', color: 'inherit', height: '100%' }}>
              <CardContent>
                <Typography fontWeight={700} noWrap>{o.title}</Typography>
                <Typography variant="body2" color="text.secondary">
                  موجودی: {o.available_qty.toLocaleString('fa-IR')}
                </Typography>
                <Typography sx={{ mt: 1 }}><Money value={o.price_rials} bold /></Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
        {(s.offers ?? []).length === 0 && <Typography color="text.secondary">عرضهٔ فعالی ندارد.</Typography>}
      </Grid>
    </PageContainer>
  )
}
