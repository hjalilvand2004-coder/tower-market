/** سفارش‌های خریدار */
import { useQuery } from '@tanstack/react-query'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import Button from '@mui/material/Button'
import { Link as RouterLink, useNavigate } from 'react-router-dom'
import { api } from '../../api/client'
import type { Order, Paged } from '../../api/types'
import { EmptyBox, ErrorBox, FaDate, LoadingBox, Money, PageContainer, StatusChip } from '../../components/common'

export default function OrdersPage() {
  const q = useQuery({
    queryKey: ['orders'],
    queryFn: () => api<Paged<Order>>('/me/orders?page=1&page_size=50'),
  })
  const navigate = useNavigate()

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="md">
      <Typography variant="h6" sx={{ mb: 2 }}>سفارش‌های من</Typography>
      {q.data!.items.length === 0 && <EmptyBox title="هنوز سفارشی ثبت نکرده‌اید" />}
      <Stack spacing={2}>
        {q.data!.items.map((o) => (
          <Card key={o.id} onClick={() => navigate(`/orders/${o.id}`)} sx={{ cursor: 'pointer' }}>
            <CardContent sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
              <Stack sx={{ flexGrow: 1, minWidth: 180 }}>
                <Typography fontWeight={700} dir="ltr">{o.order_number}</Typography>
                <Typography variant="body2" color="text.secondary">
                  <FaDate value={o.created_at} /> — {o.seller_orders.length.toLocaleString('fa-IR')} فروشنده
                </Typography>
              </Stack>
              <StatusChip status={o.status} />
              <Money value={o.total_rials} bold />
              <Button component={RouterLink} to={`/orders/${o.id}`} variant="outlined" size="small">
                جزئیات و پیگیری
              </Button>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </PageContainer>
  )
}
