/** مدیریت عرضه‌های فروشنده: ارسال برای تأیید، قیمت/موجودی، توقف/ادامه/پایان */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { Offer, Paged } from '../../api/types'
import Box from '@mui/material/Box'
import { ErrorBox, LoadingBox, Money, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { FaDate } from '../../components/common'
import { SUPPLY_SOURCE_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'

export default function SellerOffersPage() {
  const { activeMarket } = useAuth()
  const queryClient = useQueryClient()
  const [msg, setMsg] = useState<string | null>(null)
  const [stockDraft, setStockDraft] = useState<Record<number, string>>({})
  const [reviewInfo, setReviewInfo] = useState<{ offerId: number; cases: { id: number; status: string; decision_note: string | null; deadline: string | null; summary: Record<string, unknown> | null }[] } | null>(null)

  const q = useQuery({
    queryKey: ['seller-offers', activeMarket?.market_id],
    queryFn: () => api<Paged<Offer>>(`/markets/${activeMarket?.market_id}/seller/offers?page=1&page_size=100`),
    enabled: !!activeMarket,
  })

  const act = useMutation({
    mutationFn: ({ path, method, body }: { path: string; method?: string; body?: object }) =>
      api(path, { method: method ?? 'POST', body: body ?? {} }),
    onSuccess: () => { setMsg(null); queryClient.invalidateQueries({ queryKey: ['seller-offers'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader
        title="عرضه‌های من"
        subtitle="فقط عرضه‌های تأییدشده در فروشگاه عمومی برج دیده می‌شود."
        action={<Button component={RouterLink} to="/seller-offers/new" variant="contained">عرضهٔ جدید</Button>}
      />
      {msg && <Alert severity="error" sx={{ mb: 2 }}>{msg}</Alert>}

      <Stack spacing={2}>
        {q.data!.items.map((o) => (
          <Card key={o.id}>
            <CardContent>
              <Stack direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}>
                <Stack>
                  <Typography fontWeight={700}>{o.title} {o.variant_label ? `— ${o.variant_label}` : ''}</Typography>
                  <Typography variant="caption" color="text.secondary">
                    {SUPPLY_SOURCE_LABELS[o.supply_source]} — آماده‌سازی {o.prep_hours.toLocaleString('fa-IR')} ساعت
                  </Typography>
                </Stack>
                <Stack direction="row" spacing={1} alignItems="center">
                  <StatusChip status={o.status} />
                  <Money value={o.price_rials} bold />
                </Stack>
              </Stack>

              <Divider orientation="vertical" sx={{ display: 'none' }} />
              <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap alignItems="center" sx={{ mt: 2 }}>
                {o.supply_source === 'seller_own' && (
                  <Stack direction="row" spacing={1} alignItems="center">
                    <TextField size="small" label="موجودی" type="number" sx={{ width: 110 }}
                      value={stockDraft[o.id] ?? String(o.available_qty)}
                      onChange={(e) => setStockDraft({ ...stockDraft, [o.id]: e.target.value })} />
                    <Button size="small" variant="outlined"
                      onClick={() => act.mutate({ path: `/markets/${activeMarket?.market_id}/seller/offers/${o.id}/stock`, body: { on_hand: Number(stockDraft[o.id] ?? o.available_qty) } })}>
                      ثبت موجودی
                    </Button>
                  </Stack>
                )}
                {['draft', 'rejected'].includes(o.status) && (
                  <Button size="small" variant="contained"
                    onClick={() => act.mutate({ path: `/markets/${activeMarket?.market_id}/seller/offers/${o.id}/submit` })}>
                    ارسال برای تأیید
                  </Button>
                )}
                {o.status === 'active' && (
                  <>
                    <Button size="small" variant="outlined"
                      onClick={() => act.mutate({ path: `/markets/${activeMarket?.market_id}/seller/offers/${o.id}/pause` })}>
                      توقف موقت
                    </Button>
                    <Button size="small" variant="outlined" color="error"
                      onClick={() => act.mutate({ path: `/markets/${activeMarket?.market_id}/seller/offers/${o.id}/end` })}>
                      پایان عرضه
                    </Button>
                  </>
                )}
                {o.status === 'paused' && (
                  <Button size="small" variant="contained"
                    onClick={() => act.mutate({ path: `/markets/${activeMarket?.market_id}/seller/offers/${o.id}/resume` })}>
                    ادامهٔ فروش
                  </Button>
                )}
                {o.status === 'pending_review' && (
                  <Typography variant="caption" color="text.secondary">در انتظار تأیید مدیریت برج…</Typography>
                )}
                <Button size="small" variant="outlined"
                  onClick={() => act.mutate({ path: `/markets/${activeMarket?.market_id}/seller/offers/${o.id}/submit-for-review` })}>
                  ارسال برای داوری
                </Button>
                <Button size="small"
                  onClick={async () => {
                    try {
                      const r = await api<{ offer_id: number; cases: { id: number; status: string; decision_note: string | null; deadline: string | null; summary: Record<string, unknown> | null }[] }>(
                        `/markets/${activeMarket?.market_id}/seller/offers/${o.id}/review-status`)
                      setReviewInfo({ offerId: o.id, cases: r.cases })
                    } catch (e) {
                      setMsg(e instanceof ApiError ? e.message : 'خطای شبکه')
                    }
                  }}>
                  وضعیت بررسی
                </Button>
              </Stack>
              {reviewInfo?.offerId === o.id && (
                <Alert severity="info" sx={{ mt: 2 }} onClose={() => setReviewInfo(null)}>
                  {reviewInfo.cases.length === 0
                    ? 'این عرضه وارد مسیر داوری نشده است — بررسی سادهٔ مدیریت برج.'
                    : reviewInfo.cases.map((c) => (
                      <Box key={c.id} sx={{ mt: 0.5 }}>
                        پروندهٔ #{c.id} — وضعیت: {c.status}
                        {c.deadline ? ` · مهلت: ${FaDate({ value: c.deadline })}` : ''}
                        {c.decision_note ? ` · دلیل: ${c.decision_note}` : ''}
                        {c.status === 'decided' || c.status === 'finalized' || c.status === 'halted' ? (
                          <Button size="small" sx={{ ml: 1 }}
                            onClick={() => act.mutate({ path: `/markets/${activeMarket?.market_id}/seller/offers/${o.id}/appeals`, body: { reason: 'درخواست بازبینی مستقل تصمیم' } })}>
                            اعتراض
                          </Button>
                        ) : null}
                      </Box>
                    ))}
                </Alert>
              )}
            </CardContent>
          </Card>
        ))}
        {q.data!.items.length === 0 && (
          <Typography color="text.secondary">هنوز عرضه‌ای ثبت نکرده‌اید.</Typography>
        )}
      </Stack>
    </PageContainer>
  )
}
