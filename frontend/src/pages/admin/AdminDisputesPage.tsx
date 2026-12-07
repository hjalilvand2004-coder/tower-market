/** شکایات و رسیدگی مدیر برج */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Dispute, Paged } from '../../api/types'
import { EmptyBox, FaDate, ErrorBox, LoadingBox, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { useAuth } from '../../state/auth'

export default function AdminDisputesPage() {
  const { activeMarket } = useAuth()
  const queryClient = useQueryClient()
  const [target, setTarget] = useState<Dispute | null>(null)
  const [resolution, setResolution] = useState('')
  const [msg, setMsg] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['admin-disputes'],
    queryFn: () => api<Paged<Dispute>>(`/markets/${activeMarket?.market_id}/admin/disputes?status=open`),
    enabled: !!activeMarket,
  })

  const act = useMutation({
    mutationFn: ({ id, body }: { id: number; body: object }) =>
      api(`/markets/${activeMarket?.market_id}/admin/disputes/${id}/resolve`, { body }),
    onSuccess: () => { setMsg(null); queryClient.invalidateQueries({ queryKey: ['admin-disputes'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="شکایات باز" subtitle="رسیدگی در محدودهٔ اختیارات مدیر برج؛ نتیجه به خریدار اعلان می‌شود." />
      {msg && <Alert severity="error" sx={{ mb: 2 }}>{msg}</Alert>}
      {q.data!.items.length === 0 && <EmptyBox title="شکایت بازی وجود ندارد" />}
      <Stack spacing={2}>
        {q.data!.items.map((d) => (
          <Card key={d.id}>
            <CardContent>
              <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}>
                <Stack sx={{ minWidth: 220 }}>
                  <Typography fontWeight={700}>{d.title}</Typography>
                  {d.description && <Typography variant="body2" color="text.secondary">{d.description}</Typography>}
                  <Typography variant="caption" color="text.secondary">
                    سفارش #{d.order_id.toLocaleString('fa-IR')} — {d.against_seller?.display_name ?? ''} — <FaDate value={d.created_at} />
                  </Typography>
                </Stack>
                <Stack direction="row" spacing={1} alignItems="center">
                  <StatusChip status={d.status} />
                  <Button variant="contained" onClick={() => setTarget(d)}>رسیدگی</Button>
                </Stack>
              </Stack>
            </CardContent>
          </Card>
        ))}
      </Stack>

      <Dialog open={!!target} onClose={() => setTarget(null)}>
        <DialogTitle>نتیجهٔ رسیدگی</DialogTitle>
        <DialogContent>
          <TextField fullWidth multiline rows={3} label="شرح نتیجه" value={resolution}
            onChange={(e) => setResolution(e.target.value)} sx={{ mt: 1 }} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTarget(null)}>انصراف</Button>
          <Button variant="outlined" color="error" onClick={() => {
            act.mutate({ id: target!.id, body: { resolution, reject: true } })
            setTarget(null); setResolution('')
          }}>
            رد شکایت
          </Button>
          <Button variant="contained" onClick={() => {
            act.mutate({ id: target!.id, body: { resolution } })
            setTarget(null); setResolution('')
          }}>
            ثبت نتیجه
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
