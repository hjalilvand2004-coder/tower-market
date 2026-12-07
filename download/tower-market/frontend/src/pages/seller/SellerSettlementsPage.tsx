/** گزارش فروش و تسویهٔ فروشنده */
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../api/client'
import type { Paged, Settlement } from '../../api/types'
import { EmptyBox, FaDate, ErrorBox, LoadingBox, Money, PageContainer, PageHeader, StatusChip } from '../../components/common'

export default function SellerSettlementsPage() {
  const q = useQuery({
    queryKey: ['seller-settlements'],
    queryFn: () => api<Paged<Settlement>>('/seller/settlements?page=1&page_size=100'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="گزارش فروش و تسویه" subtitle="وضعیت تسویه با شما جدا از پرداخت خریدار است." />
      {q.data!.items.length === 0 && <EmptyBox title="تسویه‌ای ثبت نشده" />}
      <Stack spacing={2}>
        {q.data!.items.map((s) => (
          <Card key={s.id}>
            <CardContent sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
              <Stack sx={{ flexGrow: 1, minWidth: 200 }}>
                <Typography variant="body2" color="text.secondary">
                  زیرسفارش #{s.seller_order_id.toLocaleString('fa-IR')} — دورهٔ {s.period_label}
                </Typography>
                <Typography variant="caption" color="text.secondary"><FaDate value={s.created_at} /></Typography>
              </Stack>
              <Typography variant="body2">ناخالص: <Money value={s.gross_rials} /></Typography>
              <Typography variant="body2">کارمزد: <Money value={s.commission_rials} /></Typography>
              <Typography variant="body1">خالص شما: <Money value={s.net_rials} bold /></Typography>
              <StatusChip status={s.status} />
            </CardContent>
          </Card>
        ))}
      </Stack>
    </PageContainer>
  )
}
