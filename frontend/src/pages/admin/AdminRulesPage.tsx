/** قوانین بازار و دسته‌ها */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import Switch from '@mui/material/Switch'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Category, MarketRules as RulesType } from '../../api/types'
import { ErrorBox, LoadingBox, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { DELIVERY_METHOD_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'

export default function AdminRulesPage() {
  const { activeMarket } = useAuth()
  const queryClient = useQueryClient()
  const [msg, setMsg] = useState<string | null>(null)
  const [rules, setRules] = useState<Partial<RulesType>>({})
  const [newCat, setNewCat] = useState('')

  const q = useQuery({
    queryKey: ['admin-rules', activeMarket?.market_id],
    queryFn: () => api<RulesType | null>(`/markets/${activeMarket?.market_id}/admin/rules`),
    enabled: !!activeMarket,
  })

  const catsQ = useQuery({
    queryKey: ['admin-categories', activeMarket?.market_id],
    queryFn: () => api<{ items: Category[] }>(`/markets/${activeMarket?.market_id}/admin/categories`),
    enabled: !!activeMarket,
  })

  useEffect(() => {
    if (q.data) setRules(q.data)
  }, [q.data])

  const save = useMutation({
    mutationFn: () => api(`/markets/${activeMarket?.market_id}/admin/rules`, { method: 'PUT', body: rules }),
    onSuccess: () => { setMsg('قوانین ذخیره شد ✓'); queryClient.invalidateQueries({ queryKey: ['admin-rules'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const addCat = useMutation({
    mutationFn: (allowed: boolean) => api(`/markets/${activeMarket?.market_id}/admin/categories`,
      { body: { name: newCat.trim(), is_allowed: allowed } }),
    onSuccess: () => { setNewCat(''); queryClient.invalidateQueries({ queryKey: ['admin-categories'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const toggleCat = useMutation({
    mutationFn: ({ id, is_allowed }: { id: number; is_allowed: boolean }) =>
      api(`/markets/${activeMarket?.market_id}/admin/categories/${id}`, { method: 'PATCH', body: { is_allowed } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-categories'] }),
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="قوانین بازار" subtitle="کارمزد، مهلت پرداخت، روش‌های تحویل و دسته‌های مجاز/ممنوع." />
      {msg && <Alert severity={msg.endsWith('✓') ? 'success' : 'error'} sx={{ mb: 2 }}>{msg}</Alert>}

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
            <TextField label="کارمزد (درصد)" type="number" dir="ltr" sx={{ width: 150 }}
              value={rules.commission_percent ?? ''}
              onChange={(e) => setRules({ ...rules, commission_percent: Number(e.target.value) })} />
            <TextField label="مهلت پرداخت (دقیقه)" type="number" dir="ltr" sx={{ width: 170 }}
              value={rules.payment_deadline_minutes ?? ''}
              onChange={(e) => setRules({ ...rules, payment_deadline_minutes: Number(e.target.value) })} />
            <TextField select label="تحویل رایگان از" sx={{ width: 120 }} value={0} hiddenLabel onChange={() => undefined} disabled>
              <MenuItem value={0}>—</MenuItem>
            </TextField>
          </Stack>
          <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap sx={{ mt: 2 }}>
            <Stack direction="row" alignItems="center">
              <Switch checked={!!rules.allow_reviews}
                onChange={(e) => setRules({ ...rules, allow_reviews: e.target.checked })} />
              <Typography variant="body2">امکان ثبت نظر پس از خرید</Typography>
            </Stack>
            <Stack direction="row" alignItems="center">
              <Switch checked={!!rules.allow_supply_chain}
                onChange={(e) => setRules({ ...rules, allow_supply_chain: e.target.checked })} />
              <Typography variant="body2">فروش از زنجیرهٔ تأمین</Typography>
            </Stack>
            <Stack direction="row" alignItems="center">
              <Switch checked={!!rules.offer_edit_requires_reapproval}
                onChange={(e) => setRules({ ...rules, offer_edit_requires_reapproval: e.target.checked })} />
              <Typography variant="body2">تغییر قیمت/موجودی نیاز به تأیید مجدد</Typography>
            </Stack>
          </Stack>
          <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 2 }}>
            {Object.entries(DELIVERY_METHOD_LABELS).map(([k, label]) => (
              <Stack key={k} direction="row" alignItems="center">
                <Switch checked={(rules.delivery_methods ?? []).includes(k)}
                  onChange={(e) => {
                    const list = e.target.checked
                      ? [...(rules.delivery_methods ?? []), k]
                      : (rules.delivery_methods ?? []).filter((m) => m !== k)
                    setRules({ ...rules, delivery_methods: list })
                  }} />
                <Typography variant="body2">{label}</Typography>
              </Stack>
            ))}
          </Stack>
          <Stack sx={{ mt: 2 }}>
            <Button variant="contained" onClick={() => save.mutate()} disabled={save.isPending} sx={{ maxWidth: 220 }}>
              ذخیرهٔ قوانین
            </Button>
          </Stack>
        </CardContent>
      </Card>

      <Card>
        <CardContent>
          <Typography variant="subtitle1" sx={{ mb: 1 }}>دسته‌ها</Typography>
          <Stack spacing={1}>
            {(catsQ.data?.items ?? []).map((c) => (
              <Stack key={c.id} direction="row" justifyContent="space-between" alignItems="center">
                <Typography variant="body2">{c.name}</Typography>
                <Stack direction="row" spacing={1} alignItems="center">
                  <StatusChip status={c.is_allowed ? 'active' : 'rejected'} small />
                  <Button size="small" variant="outlined"
                    onClick={() => toggleCat.mutate({ id: c.id, is_allowed: !c.is_allowed })}>
                    {c.is_allowed ? 'ممنوع کردن' : 'مجاز کردن'}
                  </Button>
                </Stack>
              </Stack>
            ))}
          </Stack>
          <Divider sx={{ my: 2 }} />
          <Stack direction="row" spacing={1}>
            <TextField size="small" label="دستهٔ جدید" value={newCat} onChange={(e) => setNewCat(e.target.value)} />
            <Button variant="outlined" disabled={!newCat.trim() || addCat.isPending}
              onClick={() => addCat.mutate(true)}>مجاز</Button>
            <Button variant="outlined" color="error" disabled={!newCat.trim() || addCat.isPending}
              onClick={() => addCat.mutate(false)}>ممنوع</Button>
          </Stack>
        </CardContent>
      </Card>
    </PageContainer>
  )
}
