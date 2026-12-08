/** مسیر رشد و ارتقای مرحله‌ای — پنج سطح، شروط شفاف سطح بعد، درخواست، آموزش‌ها و توان‌های انتصابی (v1.9) */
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
import Stack from '@mui/material/Stack'
import Step from '@mui/material/Step'
import StepLabel from '@mui/material/StepLabel'
import Stepper from '@mui/material/Stepper'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import SchoolRounded from '@mui/icons-material/SchoolRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { EmptyBox, LoadingBox, PageContainer, PageHeader, StatusChip } from '../../components/common'

interface LevelPolicy {
  level: string; title: string; badge_label: string; order_index: number
  capacity: Record<string, number | boolean>
  promotion_criteria: { min_delivered_orders?: number; min_sales_score?: number; training_courses?: string[] }
  demotion: Record<string, number>
}
interface CriterionCheck {
  key: string; label: string; required: number | string | string[]; actual: number | string | string[] | null
  passed: boolean; note?: string | null; status?: string
}
interface ProgressionResponse {
  level: string; level_title: string; capacity: Record<string, number | boolean>
  path: LevelPolicy[]; next_level: string | null
  next_criteria: { target_level: string; checks: CriterionCheck[]; all_pass: boolean; note: string } | null
  applications: { id: number; target_level: string; status: string; decision_note: string | null; is_demotion: boolean; created_at: string }[]
  trainings: { course_key: string; status: string | null; completed_at: string | null }[]
  capabilities: string[]
  principle: string
}
interface TrainingRow { course_key: string; title: string; status: string | null; completed_at: string | null }

const LEVEL_FA: Record<string, string> = {
  trial: 'فروشندهٔ آزمایشی', verified: 'فروشندهٔ تأییدشده', experienced: 'فروشندهٔ باتجربه',
  welfare_partner: 'همکار رفاهی', selected_partner: 'شریک منتخب',
}
const COURSE_FA: Record<string, string> = {
  responsible_selling: 'فروش مسئولانه', delivery_packaging: 'تحویل و بسته‌بندی',
  privacy_protection: 'حفظ حریم خصوصی', low_tension_comm: 'ارتباط کم‌تنش',
  campaign_accounting: 'حساب‌وکتاب کمپین', special_categories_safety: 'ایمنی دسته‌های خاص کالا',
}
const APP_STATUS_FA: Record<string, string> = {
  submitted: 'ثبت‌شده', in_review: 'در حال بررسی', approved: 'تأییدشده',
  rejected: 'ردشده', withdrawn: 'منصوب‌شده',
}
const CAP_FA: Record<string, string> = {
  withdrawal: 'برداشت وجه', settlement_approval: 'تأیید تسویه', arbitration: 'داوری اختلاف',
  private_data_access: 'مشاهدهٔ اطلاعات خصوصی', supplier_selection: 'انتخاب تأمین‌کننده',
  rules_change: 'تغییر قوانین بازار', score_adjustment: 'اصلاح دستی امتیاز',
}

export default function ProgressionPage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [applyOpen, setApplyOpen] = useState(false)
  const [motivation, setMotivation] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)

  const progQ = useQuery({
    queryKey: ['progression', mid],
    queryFn: () => api<ProgressionResponse>(`/markets/${mid}/me/progression`),
    enabled: !!mid,
  })
  const trainingQ = useQuery({
    queryKey: ['training', mid],
    queryFn: () => api<{ items: TrainingRow[]; note: string }>(`/markets/${mid}/me/training`),
    enabled: !!mid,
  })

  const apply = useMutation({
    mutationFn: (target: string) => api(`/markets/${mid}/me/progression/apply`, {
      method: 'POST', body: { target_level: target, motivation_note: motivation || null },
    }),
    onSuccess: () => {
      setOk('درخواست ارتقا ثبت شد؛ تکمیل شروط فقط شما را واجد بررسی می‌کند و تصمیم با بررسی فاقد تعارض منافع است.')
      setApplyOpen(false); setMotivation(''); setErr(null)
      qc.invalidateQueries({ queryKey: ['progression', mid] })
    },
    onError: (e) => setErr((e as Error).message),
  })
  const completeCourse = useMutation({
    mutationFn: (key: string) => api(`/markets/${mid}/me/training/${key}/complete`, { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['training', mid] }),
    onError: (e) => setErr((e as Error).message),
  })

  if (!mid || progQ.isLoading) {
    return <PageContainer><PageHeader title="مسیر رشد من" /><LoadingBox /></PageContainer>
  }
  const p = progQ.data
  if (!p) return <PageContainer><PageHeader title="مسیر رشد من" /><EmptyBox title="داده‌ای یافت نشد" /></PageContainer>

  const currentIdx = p.path.findIndex((x) => x.level === p.level)
  const nextLevel = p.next_level

  return (
    <PageContainer>
      <PageHeader title="مسیر رشد فروشندگی"
        subtitle="سطح فعلی: «بازی می‌کند» سطح — ارتقا یک‌سطحی، با شروط شفاف و بررسی فاقد تعارض منافع" />
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setOk(null)}>{ok}</Alert>}

      <Card sx={{ mb: 2.4 }}>
        <CardContent>
          <Stepper nonLinear activeStep={currentIdx} alternativeLabel>
            {p.path.map((lv) => (
              <Step key={lv.level} completed={lv.order_index <= currentIdx}>
                <StepLabel icon={lv.level === p.level ? undefined : undefined}
                  optional={lv.level === p.level ? <Typography variant="caption" color="primary" fontWeight={800}>سطح فعلی</Typography> : undefined}>
                  {lv.title}
                </StepLabel>
              </Step>
            ))}
          </Stepper>
          <Stack direction="row" spacing={1} sx={{ mt: 2, flexWrap: 'wrap' }} justifyContent="center">
            {Object.entries(p.capacity).map(([k, v]) => (
              <Chip key={k} size="small" variant="outlined"
                label={`${CAP_FA[k] ?? k}: ${String(v)}`} />
            ))}
          </Stack>
        </CardContent>
      </Card>

      {p.next_criteria && nextLevel && (
        <Card sx={{ mb: 2.4 }}>
          <CardContent>
            <Typography variant="subtitle1" fontWeight={800} sx={{ mb: 1 }}>
              شروط ارتقا به «{LEVEL_FA[nextLevel] ?? nextLevel}»
            </Typography>
            <Stack spacing={1}>
              {p.next_criteria.checks.map((c) => (
                <Stack key={c.key} direction="row" spacing={1.2} alignItems="center" sx={{ flexWrap: 'wrap' }}>
                  <Chip size="small" color={c.passed ? 'success' : 'default'} label={c.passed ? '✓ برآورده' : 'ناکامل'}
                    sx={{ minWidth: 86, fontWeight: 700 }} />
                  <Typography variant="body2" sx={{ flex: 1 }}>{c.label}</Typography>
                  <Typography variant="caption" color="text.secondary">
                    {typeof c.required === 'object' ? c.required.length.toLocaleString('fa-IR') : Number(c.required || 0).toLocaleString('fa-IR')}
                    {' / '}
                    {c.actual !== null && c.actual !== undefined
                      ? (typeof c.actual === 'object' ? c.actual.length.toLocaleString('fa-IR') : Number(c.actual || 0).toLocaleString('fa-IR'))
                      : '—'}
                  </Typography>
                  {c.note && <Typography variant="caption" color="warning.main">{c.note}</Typography>}
                </Stack>
              ))}
            </Stack>
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1.4 }}>
              {p.next_criteria.note}
            </Typography>
            {nextLevel && (
              <Box sx={{ mt: 1.6 }}>
                <Button variant="contained" onClick={() => setApplyOpen(true)}>
                  ثبت درخواست ارتقا
                </Button>
              </Box>
            )}
          </CardContent>
        </Card>
      )}

      <Card sx={{ mb: 2.4 }}>
        <CardContent>
          <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.4 }}>
            <SchoolRounded color="primary" />
            <Typography variant="subtitle1" fontWeight={800}>دوره‌های آموزشی</Typography>
            <Typography variant="caption" color="text.secondary">تکمیل آموزش شرط آمادگی است، جایگزین عملکرد واقعی نمی‌شود.</Typography>
          </Stack>
          <Stack spacing={1}>
            {(trainingQ.data?.items ?? []).map((t) => (
              <Stack key={t.course_key} direction="row" spacing={1.2} alignItems="center">
                <Typography variant="body2" sx={{ flex: 1 }}>{t.title}</Typography>
                {t.status === 'verified' && <Chip size="small" color="success" label="تأییدشده" />}
                {t.status === 'self_reported' && <Chip size="small" label="اعلام‌شده — در انتظار تأیید مسئول" />}
                {!t.status && (
                  <Button size="small" variant="outlined"
                    onClick={() => completeCourse.mutate(t.course_key)}
                    disabled={completeCourse.isPending}>
                    اعلام تکمیل دوره
                  </Button>
                )}
              </Stack>
            ))}
          </Stack>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
            {trainingQ.data?.note}
          </Typography>
        </CardContent>
      </Card>

      {(p.capabilities ?? []).length > 0 && (
        <Alert severity="info" sx={{ mb: 2.4 }}>
          <Typography variant="body2" fontWeight={700}>توان‌های انتصابی فعال شما:</Typography>
          <Typography variant="body2">
            {p.capabilities.map((c) => CAP_FA[c] ?? c).join('، ')} — این مجوزها با انتصاب رسمی داده شده‌اند، نه با امتیاز، و هر زمان قابل لغو هستند.
          </Typography>
        </Alert>
      )}

      {(p.applications ?? []).length > 0 && (
        <Card>
          <CardContent>
            <Typography variant="subtitle2" fontWeight={800} sx={{ mb: 1.2 }}>سابقهٔ درخواست‌ها و تعدیل‌ها</Typography>
            <Stack spacing={1}>
              {p.applications.map((a) => (
                <Box key={a.id} sx={{ p: 1.2, borderRadius: 2, bgcolor: 'action.hover' }}>
                  <Stack direction="row" spacing={1} alignItems="center" sx={{ flexWrap: 'wrap' }}>
                    <StatusChip status={APP_STATUS_FA[a.status] ? a.status : a.status} small />
                    <Typography variant="body2" fontWeight={700}>
                      {a.is_demotion ? 'تعدیل سطح' : `درخواست ارتقا به ${LEVEL_FA[a.target_level] ?? a.target_level}`}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">{a.created_at.slice(0, 10)}</Typography>
                  </Stack>
                  {a.decision_note && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.4 }}>
                      دلیل تصمیم: {a.decision_note}
                    </Typography>
                  )}
                </Box>
              ))}
            </Stack>
          </CardContent>
        </Card>
      )}

      <Dialog open={applyOpen} onClose={() => setApplyOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>درخواست ارتقا به «{nextLevel ? LEVEL_FA[nextLevel] : ''}»</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
            {p.principle}
          </Typography>
          <TextField autoFocus fullWidth multiline minRows={3} value={motivation}
            onChange={(e) => setMotivation(e.target.value)}
            label="انگیزه و توضیح (اختیاری)" />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setApplyOpen(false)}>انصراف</Button>
          <Button variant="contained" disabled={!nextLevel || apply.isPending}
            onClick={() => nextLevel && apply.mutate(nextLevel)}>ثبت درخواست</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
