/** تأیید فروشندگان، عرضه‌ها و تغییرات عرضه */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import Typography from '@mui/material/Typography'
import Checkbox from '@mui/material/Checkbox'
import FormControlLabel from '@mui/material/FormControlLabel'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Approval, Category, Paged } from '../../api/types'
import { EmptyBox, ErrorBox, FaDate, LoadingBox, Money, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { statusLabel } from '../../lib/format'
import { useAuth } from '../../state/auth'

const TAB_TYPES: { type: string; label: string }[] = [
  { type: 'seller_application', label: 'درخواست فروشندگی' },
  { type: 'offer', label: 'عرضه‌های جدید' },
  { type: 'offer_change', label: 'تغییرات عرضه' },
]

export default function AdminApprovalsPage() {
  const { activeMarket } = useAuth()
  const queryClient = useQueryClient()
  const [tab, setTab] = useState(0)
  const [msg, setMsg] = useState<string | null>(null)
  const [catsDialog, setCatsDialog] = useState<Approval | null>(null)
  const [selectedCats, setSelectedCats] = useState<number[]>([])

  const catsQ = useQuery({
    queryKey: ['categories', activeMarket?.market_id],
    queryFn: () => api<{ items: Category[] }>(`/markets/${activeMarket?.market_id}/categories`),
    enabled: !!activeMarket,
  })

  const q = useQuery({
    queryKey: ['admin-approvals', TAB_TYPES[tab].type],
    queryFn: () => api<Paged<Approval>>(
      `/markets/${activeMarket?.market_id}/admin/approvals?status=pending&type=${TAB_TYPES[tab].type}&page=1&page_size=50`),
    enabled: !!activeMarket,
  })

  const act = useMutation({
    mutationFn: ({ id, action, approvedCategories }: { id: number; action: string; approvedCategories?: number[] }) =>
      api(`/markets/${activeMarket?.market_id}/admin/approvals/${id}/${action}`,
        { body: approvedCategories ? { approved_categories: approvedCategories } : {} }),
    onSuccess: () => {
      setMsg(null)
      queryClient.invalidateQueries({ queryKey: ['admin-approvals'] })
      queryClient.invalidateQueries({ queryKey: ['admin-dashboard'] })
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="تأییدها" subtitle="تأیید مدیریت برج به معنی مجوز عرضه در بازار است؛ نه تضمین کیفیت کالا." />
      {msg && <Alert severity="error" sx={{ mb: 2 }}>{msg}</Alert>}
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        {TAB_TYPES.map((t) => <Tab key={t.type} label={t.label} />)}
      </Tabs>

      {q.data!.items.length === 0 && <EmptyBox title="درخواستی در انتظار نیست" />}
      <Stack spacing={2}>
        {q.data!.items.map((a) => (
          <Card key={a.id}>
            <CardContent>
              {a.type === 'seller_application' && a.seller && (
                <>
                  <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}>
                    <Stack>
                      <Typography fontWeight={700}>{a.seller.display_name}</Typography>
                      <Typography variant="body2" color="text.secondary">
                        {a.seller.user.full_name} ({a.seller.user.phone}) — <FaDate value={a.requested_at} withTime={false} />
                      </Typography>
                      {a.seller.description && (
                        <Typography variant="body2" sx={{ mt: 0.5 }}>{a.seller.description}</Typography>
                      )}
                    </Stack>
                    <Stack direction="row" spacing={1}>
                      <Button variant="contained" color="success" onClick={() => { setSelectedCats([]); setCatsDialog(a) }}>
                        تأیید با انتخاب دسته‌ها
                      </Button>
                      <Button variant="outlined" color="error" onClick={() => act.mutate({ id: a.id, action: 'reject' })}>
                        رد
                      </Button>
                    </Stack>
                  </Stack>
                  <Stack direction="row" spacing={1} sx={{ mt: 1.5, flexWrap: 'wrap', gap: 0.5 }}>
                    {(a.seller.proposed_categories ?? []).map((c) => <StatusChip key={c} status={c} small />)}
                  </Stack>
                </>
              )}

              {a.type === 'offer' && a.offer && (
                <>
                  <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}>
                    <Stack>
                      <Typography fontWeight={700}>{a.offer.title}</Typography>
                      <Typography variant="body2" color="text.secondary">
                        فروشنده: {a.offer.seller?.display_name} — <FaDate value={a.requested_at} withTime={false} />
                      </Typography>
                    </Stack>
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Money value={a.offer.price_rials} bold />
                      <Button variant="contained" color="success" onClick={() => act.mutate({ id: a.id, action: 'approve' })}>
                        تأیید و انتشار
                      </Button>
                      <Button variant="outlined" color="error" onClick={() => act.mutate({ id: a.id, action: 'reject' })}>
                        رد
                      </Button>
                    </Stack>
                  </Stack>
                  <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
                    منبع تأمین: {a.offer.supply_source === 'supply_chain' ? 'زنجیرهٔ تأمین' : 'موجودی شخصی'} —
                    موجودی: {a.offer.available_qty.toLocaleString('fa-IR')}
                  </Typography>
                </>
              )}

              {a.type === 'offer_change' && (
                <>
                  <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}>
                    <Stack>
                      <Typography fontWeight={700}>
                        تغییر عرضهٔ «{a.offer?.title ?? a.offer?.id}»
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        فیلدهای پیشنهادی تغییر: {Object.keys(a.payload ?? {}).join('، ')}
                      </Typography>
                    </Stack>
                    <Stack direction="row" spacing={1}>
                      <Button variant="contained" color="success" onClick={() => act.mutate({ id: a.id, action: 'approve' })}>
                        تأیید و اعمال
                      </Button>
                      <Button variant="outlined" color="error" onClick={() => act.mutate({ id: a.id, action: 'reject' })}>
                        رد
                      </Button>
                    </Stack>
                  </Stack>
                </>
              )}
            </CardContent>
          </Card>
        ))}
      </Stack>

      <Dialog open={!!catsDialog} onClose={() => setCatsDialog(null)}>
        <DialogTitle>انتخاب دسته‌های مجاز برای فروشنده</DialogTitle>
        <DialogContent>
          {(catsQ.data?.items ?? []).filter((c) => c.is_allowed).map((c) => (
            <FormControlLabel
              key={c.id}
              control={<Checkbox checked={selectedCats.includes(c.id)}
                onChange={(e) => setSelectedCats(e.target.checked
                  ? [...selectedCats, c.id]
                  : selectedCats.filter((x) => x !== c.id))} />}
              label={c.name}
            />
          ))}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCatsDialog(null)}>انصراف</Button>
          <Button variant="contained" disabled={selectedCats.length === 0} onClick={() => {
            act.mutate({ id: catsDialog!.id, action: 'approve', approvedCategories: selectedCats })
            setCatsDialog(null)
          }}>
            تأیید فروشندگی
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
