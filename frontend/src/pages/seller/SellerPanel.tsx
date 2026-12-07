/** داشبورد فروشنده: خلاصهٔ فروش، وضعیت تسویه، هشدارهای تأمین */
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import Grid from '@mui/material/Grid'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import Button from '@mui/material/Button'
import { useQuery } from '@tanstack/react-query'
import { Link as RouterLink } from 'react-router-dom'
import { api } from '../../api/client'
import { EmptyBox, LoadingBox, Money, PageContainer, PageHeader } from '../../components/common'
import { statusLabel } from '../../lib/format'
import { useAuth } from '../../state/auth'

interface SellerSummary {
  market_id: number
  display_name: string
  orders_by_status: Record<string, number>
  delivered_gross_rials: number
  pending_settlement_count: number
  pending_settlement_net_rials: number
}

export default function SellerPanel() {
  const { activeMarket } = useAuth()
  const q = useQuery({
    queryKey: ['seller-summary'],
    queryFn: () => api<{ items: SellerSummary[] }>('/seller/summary'),
  })

  if (q.isLoading) return <LoadingBox />
  const mine = q.data?.items.find((s) => s.market_id === activeMarket?.market_id)

  return (
    <PageContainer maxWidth="lg">
      <PageHeader
        title="پنل فروشنده"
        subtitle="وضعیت فروش و تسویهٔ شما در این برج"
        action={
          <Stack direction="row" spacing={1}>
            <Button component={RouterLink} to="/seller-offers/new" variant="contained">عرضهٔ جدید</Button>
            <Button component={RouterLink} to="/seller-orders" variant="outlined">سفارش‌های دریافتی</Button>
          </Stack>
        }
      />

      {!mine ? <EmptyBox title="پروفایل فروشندگی یافت نشد" />
        : (
          <Grid container spacing={2}>
            <Grid item xs={12} md={4}>
              <Card><CardContent>
                <Typography variant="body2" color="text.secondary">فروش تحویل‌شده</Typography>
                <Money value={mine.delivered_gross_rials} bold sx={{ fontSize: 22 }} />
              </CardContent></Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card><CardContent>
                <Typography variant="body2" color="text.secondary">تسویهٔ در انتظار</Typography>
                <Money value={mine.pending_settlement_net_rials} bold sx={{ fontSize: 22 }} />
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                  {mine.pending_settlement_count.toLocaleString('fa-IR')} زیرسفارش
                </Typography>
              </CardContent></Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <Card><CardContent>
                <Typography variant="body2" color="text.secondary">سفارش‌ها به تفکیک وضعیت</Typography>
                {Object.entries(mine.orders_by_status).map(([s, c]) => (
                  <Stack key={s} direction="row" justifyContent="space-between" sx={{ py: 0.25 }}>
                    <Typography variant="body2">{statusLabel(s)}</Typography>
                    <Typography variant="body2" fontWeight={700}>{c.toLocaleString('fa-IR')}</Typography>
                  </Stack>
                ))}
                {Object.keys(mine.orders_by_status).length === 0 && (
                  <Typography variant="body2" color="text.secondary">سفارشی ثبت نشده.</Typography>
                )}
              </CardContent></Card>
            </Grid>
          </Grid>
        )}
      <Divider sx={{ my: 3 }} />
      <Typography variant="body2" color="text.secondary">
        یادآوری: مجوز فروش شما شامل دسته‌های تأییدشده است؛ تغییر ماهیت محصول یا منبع تأمین نیازمند تأیید مجدد مدیریت برج است.
      </Typography>
    </PageContainer>
  )
}
