/** تاریخچهٔ اقدامات (audit) */
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../api/client'
import { EmptyBox, FaDate, ErrorBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'
import { useAuth } from '../../state/auth'

interface AuditRow {
  id: number
  action: string
  actor_id: number | null
  actor_role: string | null
  entity_type: string | null
  entity_id: number | null
  after: Record<string, unknown> | null
  created_at: string
}

export default function AdminAuditPage() {
  const { activeMarket } = useAuth()
  const q = useQuery({
    queryKey: ['admin-audit'],
    queryFn: () => api<{ items: AuditRow[]; total: number }>(
      `/markets/${activeMarket?.market_id}/admin/audit?page=1&page_size=100`),
    enabled: !!activeMarket,
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="تاریخچهٔ اقدامات" subtitle="تأییدها، تعلیق‌ها، تغییر قیمت و عملیات مالی ثبت می‌شود." />
      {q.data!.items.length === 0 && <EmptyBox title="رخدادی ثبت نشده" />}
      <Stack spacing={1}>
        {q.data!.items.map((a) => (
          <Card key={a.id}>
            <CardContent sx={{ py: 1.25 }}>
              <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}>
                <Typography variant="body2" fontWeight={700} dir="ltr">{a.action}</Typography>
                <Typography variant="caption" color="text.secondary">
                  {a.actor_role ?? ''} #{a.actor_id ?? '—'} — <FaDate value={a.created_at} />
                </Typography>
              </Stack>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                {a.entity_type ?? ''} #{a.entity_id ?? '—'}
                {a.after ? ` — ${JSON.stringify(a.after).slice(0, 140)}` : ''}
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </PageContainer>
  )
}
