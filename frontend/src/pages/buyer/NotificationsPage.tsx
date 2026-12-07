/** اعلان‌ها */
import Badge from '@mui/material/Badge'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import Button from '@mui/material/Button'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../api/client'
import type { Notification, Paged } from '../../api/types'
import { EmptyBox, FaDate, ErrorBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'

export default function NotificationsPage() {
  const queryClient = useQueryClient()
  const q = useQuery({
    queryKey: ['notifications'],
    queryFn: () => api<Paged<Notification>>('/me/notifications?page=1&page_size=100'),
  })

  const markRead = useMutation({
    mutationFn: (id: number) => api(`/me/notifications/${id}/read`, { body: {} }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })

  const markAll = useMutation({
    mutationFn: () => api('/me/notifications/read-all', { body: {} }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="md">
      <PageHeader
        title="اعلان‌ها"
        subtitle={`خوانده‌نشده: ${(q.data!.unread ?? 0).toLocaleString('fa-IR')}`}
        action={<Button variant="outlined" onClick={() => markAll.mutate()}>علامت‌گذاری همه به‌عنوان خوانده‌شده</Button>}
      />
      {q.data!.items.length === 0 && <EmptyBox title="اعلانی ندارید" />}
      <Stack spacing={1.5}>
        {q.data!.items.map((n) => (
          <Card key={n.id} onClick={() => !n.read && markRead.mutate(n.id)}
            sx={{ cursor: 'pointer', bgcolor: n.read ? 'background.paper' : 'action.selected' }}>
            <CardContent sx={{ py: 1.5 }}>
              <Stack direction="row" spacing={1.5} alignItems="center">
                <Badge color="primary" variant="dot" invisible={n.read} />
                <Stack sx={{ flexGrow: 1, minWidth: 0 }}>
                  <Typography variant="body1" fontWeight={n.read ? 400 : 700}>{n.title}</Typography>
                  {n.body && <Typography variant="body2" color="text.secondary">{n.body}</Typography>}
                </Stack>
                <Typography variant="caption" color="text.secondary"><FaDate value={n.created_at} /></Typography>
              </Stack>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </PageContainer>
  )
}
