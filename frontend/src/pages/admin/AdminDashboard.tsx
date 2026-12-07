/** داشبورد مدیر برج */
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Grid from '@mui/material/Grid'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../api/client'
import { ErrorBox, LoadingBox, Money, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { statusLabel } from '../../lib/format'
import { useAuth } from '../../state/auth'

interface Dashboard {
  memberships: { pending: number; active: number }
  sellers: { pending_applications: number; approved: number }
  approvals_pending: number
  offers: { active: number }
  orders: Record<string, number>
  revenue: { paid_rials: number }
  settlements: { pending_count: number }
  disputes_open: number
  integration_events_dead: number
}

function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <Card sx={{ height: '100%' }}>
      <CardContent>
        <Typography variant="body2" color="text.secondary">{label}</Typography>
        <Typography variant="h6" fontWeight={700} sx={{ mt: 0.5 }}>{value}</Typography>
      </CardContent>
    </Card>
  )
}

export default function AdminDashboard() {
  const { activeMarket } = useAuth()
  const q = useQuery({
    queryKey: ['admin-dashboard', activeMarket?.market_id],
    queryFn: () => api<Dashboard>(`/markets/${activeMarket?.market_id}/admin/dashboard`),
    enabled: !!activeMarket,
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>
  const d = q.data!

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="داشبورد بازار" subtitle="نمای کلی برج شما؛ فقط دادهٔ همین برج قابل مشاهده است." />

      <Grid container spacing={2}>
        <Grid item xs={12} sm={6} md={3}>
          <Stat label="درخواست عضویت در انتظار" value={d.memberships.pending.toLocaleString('fa-IR')} />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Stat label="اعضای فعال" value={d.memberships.active.toLocaleString('fa-IR')} />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Stat label="درخواست فروشندگی جدید" value={d.sellers.pending_applications.toLocaleString('fa-IR')} />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Stat label="تأییدهای در انتظار (عرضه/تغییر)" value={d.approvals_pending.toLocaleString('fa-IR')} />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Stat label="عرضه‌های فعال" value={d.offers.active.toLocaleString('fa-IR')} />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Stat label="درآمد پرداخت‌شده" value={<Money value={d.revenue.paid_rials} bold />} />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Stat label="تسویهٔ در انتظار" value={d.settlements.pending_count.toLocaleString('fa-IR')} />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Stat label="شکایت باز" value={d.disputes_open.toLocaleString('fa-IR')} />
        </Grid>
      </Grid>

      {d.integration_events_dead > 0 && (
        <Stack sx={{ mt: 3 }}>
          <StatusChip status="failed" />
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            {d.integration_events_dead.toLocaleString('fa-IR')} رخداد یکپارچه‌سازی در صف رسیدگی (DLQ) است؛ ابرمدیر سامانه را مطلع کنید.
          </Typography>
        </Stack>
      )}

      <Stack sx={{ mt: 3 }}>
        <Typography variant="subtitle1" sx={{ mb: 1 }}>سفارش‌ها به تفکیک وضعیت</Typography>
        {Object.entries(d.orders).map(([s, c]) => (
          <Stack key={s} direction="row" justifyContent="space-between" sx={{ py: 0.5 }}>
            <Typography variant="body2">{statusLabel(s)}</Typography>
            <Typography variant="body2" fontWeight={700}>{c.toLocaleString('fa-IR')}</Typography>
          </Stack>
        ))}
        {Object.keys(d.orders).length === 0 && (
          <Typography variant="body2" color="text.secondary">سفارشی ثبت نشده.</Typography>
        )}
      </Stack>
    </PageContainer>
  )
}
