/** اعتبار چندبعدی من — امتیاز هر بُعد با توضیح شفاف، روند، استثناها، اعتراض و نشان‌ها (نسخهٔ ۱٫۹) */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Divider from '@mui/material/Divider'
import LinearProgress from '@mui/material/LinearProgress'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import TrendingDownRounded from '@mui/icons-material/TrendingDownRounded'
import TrendingUpRounded from '@mui/icons-material/TrendingUpRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { EmptyBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'

interface Factor { metric: string; label: string; avg: number; count: number; weight: number }
interface Exclusion { reason: string; label: string; count: number }
interface BadgeItem { badge: string; meaning: string }
interface Snapshot {
  id: number; dimension: string; dimension_label?: string; score: number | null
  status: string; sample_count: number; included_count: number; excluded_count: number
  trend_delta: number | null; factors: Factor[]; exclusions: Exclusion[]
  badges: BadgeItem[]; explanation?: string
}
interface ReputationResponse {
  dimensions: Snapshot[]; principle: string; seller_level: string
  fraud_review_flags: { flag: string; note: string }[]
  capabilities: string[]
}
interface AppealRow { id: number; body: string; status: string; resolution_note: string | null; created_at: string }

const STATUS_FA: Record<string, string> = {
  active: 'دادهٔ کافی', insufficient_data: 'دادهٔ ناکافی', suspended: 'موقتاً متوقف',
}
const DIM_FA: Record<string, string> = {
  sales_performance: 'عملکرد فروشندگی', purchase_performance: 'عملکرد خرید',
  executive_cooperation: 'همکاری اجرایی', collective_participation: 'مشارکت جمعی',
  professional_qualification: 'صلاحیت تخصصی',
}
const APPEAL_FA: Record<string, string> = { open: 'در انتظار رسیدگی', accepted: 'پذیرفته‌شده', rejected: 'ردشده' }

function ScoreRing({ snap }: { snap: Snapshot }) {
  if (snap.score === null) {
    return (
      <Box sx={{ textAlign: 'center', minWidth: 96 }}>
        <Typography variant="h5" fontWeight={800} color="text.secondary">—</Typography>
        <Typography variant="caption" color="text.secondary">{STATUS_FA[snap.status] ?? snap.status}</Typography>
      </Box>
    )
  }
  return (
    <Box sx={{ textAlign: 'center', minWidth: 96 }}>
      <Box sx={{ position: 'relative', display: 'inline-flex' }}>
        <LinearProgress variant="determinate" value={snap.score} sx={{
          width: 84, height: 9, borderRadius: 9,
          '& .MuiLinearProgress-bar': { borderRadius: 9 },
        }} />
        <Typography variant="caption" sx={{ position: 'absolute', insetInlineStart: 8, top: -17, fontWeight: 800 }}>
          {snap.score.toLocaleString('fa-IR')}
        </Typography>
      </Box>
      <Typography variant="caption" display="block" color="text.secondary" sx={{ mt: 0.5 }}>
        از {snap.included_count.toLocaleString('fa-IR')} رویداد معتبر
      </Typography>
    </Box>
  )
}

export default function MyReputationPage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [appealFor, setAppealFor] = useState<Snapshot | null>(null)
  const [appealBody, setAppealBody] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)

  const repQ = useQuery({
    queryKey: ['reputation', mid],
    queryFn: () => api<ReputationResponse>(`/markets/${mid}/me/reputation`),
    enabled: !!mid,
  })
  const appealsQ = useQuery({
    queryKey: ['appeals', mid],
    queryFn: () => api<{ items: AppealRow[] }>(`/markets/${mid}/me/reputation/appeals`),
    enabled: !!mid,
  })
  const submitAppeal = useMutation({
    mutationFn: (snap: Snapshot) => api(`/markets/${mid}/me/reputation/appeals`, {
      method: 'POST',
      body: { body: appealBody, snapshot_id: snap.id },
    }),
    onSuccess: () => {
      setOk('اعتراض شما ثبت شد و در نوبت رسیدگی قرار گرفت؛ نتیجه با دلیل اعلام می‌شود.')
      setAppealFor(null); setAppealBody(''); setErr(null)
      qc.invalidateQueries({ queryKey: ['appeals', mid] })
    },
    onError: (e) => setErr((e as Error).message),
  })

  if (!mid) return <PageContainer><PageHeader title="اعتبار من" /><LoadingBox /></PageContainer>
  if (repQ.isLoading) return <PageContainer><PageHeader title="اعتبار من" /><LoadingBox /></PageContainer>

  const dims = repQ.data?.dimensions ?? []
  if (dims.length === 0) {
    return <PageContainer><PageHeader title="اعتبار چندبعدی من" />
      <EmptyBox title="هنوز داده‌ای برای ارزیابی وجود ندارد"
        hint="با انجام تعهدات سفارش‌ها و مشارکت در نظرسنجی‌ها، اعتبار شما در هر بُعد جداگانه ساخته می‌شود." />
    </PageContainer>
  }

  return (
    <PageContainer>
      <PageHeader title="اعتبار مشارکت و عملکرد" subtitle="هر بُعد جدا ارزیابی می‌شود؛ ضعف در یکی، محدودیت نامرتبط در دیگری نمی‌سازد." />
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setOk(null)}>{ok}</Alert>}

      <Alert severity="info" icon={false} sx={{ mb: 2.4 }}>
        <Typography variant="body2">{repQ.data?.principle}</Typography>
      </Alert>

      {(repQ.data?.fraud_review_flags ?? []).length > 0 && (
        <Alert severity="warning" sx={{ mb: 2.4 }}>
          <Typography variant="body2" fontWeight={700}>الگوی غیرعادی برای بررسی انسانی ثبت شده است:</Typography>
          {(repQ.data?.fraud_review_flags ?? []).map((f) => (
            <Typography key={f.flag} variant="body2" sx={{ mt: 0.5 }}>{f.note}</Typography>
          ))}
        </Alert>
      )}

      <Stack spacing={2.2}>
        {dims.map((snap) => (
          <Card key={snap.id}>
            <CardContent>
              <Stack direction="row" alignItems="center" spacing={2} sx={{ flexWrap: 'wrap' }}>
                <ScoreRing snap={snap} />
                <Box sx={{ flex: 1, minWidth: 220 }}>
                  <Stack direction="row" spacing={1} alignItems="center" sx={{ flexWrap: 'wrap', mb: 0.5 }}>
                    <Typography variant="subtitle1" fontWeight={800}>
                      {snap.dimension_label ?? DIM_FA[snap.dimension] ?? snap.dimension}
                    </Typography>
                    {snap.status === 'insufficient_data' && <Chip size="small" label="دادهٔ ناکافی ≠ رتبهٔ ضعیف" />}
                    {snap.trend_delta !== null && (
                      <Chip size="small" color={snap.trend_delta >= 0 ? 'success' : 'warning'} icon={snap.trend_delta >= 0 ? <TrendingUpRounded /> : <TrendingDownRounded />}
                        label={`${snap.trend_delta >= 0 ? '+' : ''}${snap.trend_delta.toLocaleString('fa-IR')} نسبت به قبل`} />
                    )}
                    <Typography variant="caption" color="text.secondary">
                      بازهٔ ارزیابی: {snap.sample_count.toLocaleString('fa-IR')} رویداد
                    </Typography>
                  </Stack>
                  <Typography variant="body2" color="text.secondary">{snap.explanation}</Typography>
                </Box>
              </Stack>

              {(snap.badges ?? []).length > 0 && (
                <Stack direction="row" spacing={1} sx={{ mt: 1.2, flexWrap: 'wrap' }}>
                  {snap.badges.map((b) => (
                    <Chip key={b.badge} size="small" color="primary" label={`🏅 ${b.badge}`}
                      title={b.meaning} sx={{ fontWeight: 700 }} />
                  ))}
                </Stack>
              )}

              {(snap.factors ?? []).length > 0 && (
                <>
                  <Divider sx={{ my: 1.4 }} />
                  <Typography variant="caption" color="text.secondary" sx={{ mb: 0.6, display: 'block' }}>
                    عوامل مؤثر (میانگین وزن‌دار — رویدادهای تازه‌تر وزن بیشتر دارند):
                  </Typography>
                  <Stack spacing={0.8}>
                    {snap.factors.map((f) => (
                      <Box key={f.metric} sx={{ display: 'flex', alignItems: 'center', gap: 1.2 }}>
                        <Typography variant="body2" sx={{ flex: 1 }}>{f.label}</Typography>
                        <LinearProgress variant="determinate" value={f.avg} sx={{ width: 140, height: 7, borderRadius: 7 }} />
                        <Typography variant="caption" sx={{ width: 64, textAlign: 'center' }} fontWeight={700}>
                          {f.avg.toLocaleString('fa-IR')} ({f.count.toLocaleString('fa-IR')}×)
                        </Typography>
                      </Box>
                    ))}
                  </Stack>
                </>
              )}

              {(snap.exclusions ?? []).length > 0 && (
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
                  موارد مستثنا: {(snap.exclusions ?? []).map((e) => `${e.label} ×${e.count.toLocaleString('fa-IR')}`).join('؛ ')}
                </Typography>
              )}

              <Box sx={{ mt: 1.4, textAlign: 'start' }}>
                <Button size="small" variant="outlined" onClick={() => setAppealFor(snap)}>
                  اعتراض یا درخواست اصلاح داده
                </Button>
              </Box>
            </CardContent>
          </Card>
        ))}
      </Stack>

      {(appealsQ.data?.items ?? []).length > 0 && (
        <Card sx={{ mt: 2.4 }}>
          <CardContent>
            <Typography variant="subtitle2" fontWeight={800} sx={{ mb: 1 }}>اعتراض‌های من</Typography>
            <Stack spacing={1}>
              {(appealsQ.data?.items ?? []).map((a) => (
                <Box key={a.id} sx={{ p: 1.2, borderRadius: 2, bgcolor: 'action.hover' }}>
                  <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.4 }}>
                    <Chip size="small" label={APPEAL_FA[a.status] ?? a.status}
                      color={a.status === 'accepted' ? 'success' : a.status === 'rejected' ? 'error' : 'default'} />
                    <Typography variant="caption" color="text.secondary">{a.created_at.slice(0, 10)}</Typography>
                  </Stack>
                  <Typography variant="body2">{a.body}</Typography>
                  {a.resolution_note && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.4 }}>
                      نتیجهٔ رسیدگی: {a.resolution_note}
                    </Typography>
                  )}
                </Box>
              ))}
            </Stack>
          </CardContent>
        </Card>
      )}

      <Dialog open={!!appealFor} onClose={() => setAppealFor(null)} fullWidth maxWidth="sm">
        <DialogTitle>اعتراض به امتیاز «{appealFor ? (appealFor.dimension_label ?? DIM_FA[appealFor.dimension]) : ''}»</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
            شرح اعتراض و مدارک خود را بنویسید؛ در صورت پذیرش، رویدادهای اشتباه مستثنا و امتیاز بازمحاسبه می‌شود.
          </Typography>
          <TextField autoFocus fullWidth multiline minRows={4} value={appealBody}
            onChange={(e) => setAppealBody(e.target.value)}
            helperText={`${appealBody.length} نویسه — حداقل ۲۰ نویسه`} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAppealFor(null)}>انصراف</Button>
          <Button variant="contained" disabled={appealBody.trim().length < 20 || submitAppeal.isPending}
            onClick={() => appealFor && submitAppeal.mutate(appealFor)}>ثبت اعتراض</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
