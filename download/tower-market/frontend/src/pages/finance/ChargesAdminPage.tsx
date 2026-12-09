/** مدیریت شارژ ماهانهٔ برج — تعرفه به تفکیک متراژ، زمان‌بندی تولید خودکار، قبض‌ها، ثبت پرداخت نقدی و گزارش روند (v1.11) */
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
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import Switch from '@mui/material/Switch'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import AutoModeRounded from '@mui/icons-material/AutoModeRounded'
import PaymentsRounded from '@mui/icons-material/PaymentsRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import { LoadingBox, PageContainer, PageHeader, StatCard, StatusChip } from '../../components/common'
import { TrendLine } from '../../components/charts'
import { useAuth } from '../../state/auth'

interface Tariff {
  id: number; title: string; mode: 'fixed' | 'per_m2'; min_area_m2: number
  max_area_m2: number | null; amount_rials: number; is_active: boolean
}
interface Schedule { day_of_month: number; due_days: number; enabled: boolean; last_period: string | null }
interface AssessmentRow {
  id: number; unit_number: string; resident_name: string | null; period_label: string
  amount_rials: number; paid_rials: number; remaining_rials: number; status: string
  due_date: string; area_m2: number; tariff_title: string | null
}
interface ChargeReport {
  trend: { period: string; assessed_rials: number; collected_rials: number; count: number; rate: number }[]
  delinquents: { unit_number: string; resident_name: string | null; area_m2: number; debt_rials: number; overdue_rials: number }[]
  units: { unit_number: string; resident_name: string | null; area_m2: number; debt_rials: number; credit_rials: number; status: string }[]
  totals: { assessed_rials: number; collected_rials: number; remaining_rials: number; overdue_rials: number; collection_rate: number }
  current_period_fa: string
}

function toman(r: number | null | undefined): string {
  if (r == null) return '—'
  return `${r.toLocaleString('fa-IR')} تومان`
}

export default function ChargesAdminPage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [tab, setTab] = useState(0)
  const [tariffOpen, setTariffOpen] = useState(false)
  const [cashTarget, setCashTarget] = useState<AssessmentRow | null>(null)
  const [cashAmount, setCashAmount] = useState(0)
  const [msg, setMsg] = useState<{ kind: 'success' | 'error'; text: string } | null>(null)
  const [period, setPeriod] = useState('')

  const tariffsQ = useQuery({
    queryKey: ['charge-tariffs', mid],
    queryFn: () => api<{ items: Tariff[] }>(`/markets/${mid}/admin/charge-tariffs`),
    enabled: !!mid,
  })
  const schedQ = useQuery({
    queryKey: ['charge-schedule', mid],
    queryFn: () => api<Schedule>(`/markets/${mid}/admin/charge-schedule`),
    enabled: !!mid,
  })
  const chargesQ = useQuery({
    queryKey: ['admin-charges', mid, period],
    queryFn: () => api<{ items: AssessmentRow[]; periods: string[]; current_period_fa: string }>(
      `/markets/${mid}/admin/charges${period ? `?period=${period}` : ''}`),
    enabled: !!mid,
  })
  const reportQ = useQuery({
    queryKey: ['charge-report', mid],
    queryFn: () => api<ChargeReport>(`/markets/${mid}/admin/charges/report`),
    enabled: !!mid,
  })

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ['admin-charges', mid] })
    qc.invalidateQueries({ queryKey: ['charge-report', mid] })
    qc.invalidateQueries({ queryKey: ['charge-tariffs', mid] })
    qc.invalidateQueries({ queryKey: ['charge-schedule', mid] })
  }

  const saveTariff = useMutation({
    mutationFn: (body: Record<string, unknown>) =>
      api(`/markets/${mid}/admin/charge-tariffs`, { body }),
    onSuccess: () => { setTariffOpen(false); invalidate(); setMsg({ kind: 'success', text: 'تعرفه ثبت شد ✓' }) },
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })
  const tariffStatus = useMutation({
    mutationFn: (t: Tariff) =>
      api(`/markets/${mid}/admin/charge-tariffs/${t.id}/status`,
        { body: { is_active: !t.is_active, reason: 'تغییر وضعیت از فرم مدیریت شارژ' } }),
    onSuccess: () => invalidate(),
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })
  const saveSchedule = useMutation({
    mutationFn: (body: Record<string, unknown>) =>
      api(`/markets/${mid}/admin/charge-schedule`, { method: 'PUT', body }),
    onSuccess: () => { invalidate(); setMsg({ kind: 'success', text: 'زمان‌بندی ذخیره شد ✓' }) },
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })
  const generate = useMutation({
    mutationFn: () => api<{ created: number; skipped_existing: number; skipped_no_tariff: string[]; period_label_fa: string }>(
      `/markets/${mid}/admin/charges/generate`, { body: {} }),
    onSuccess: (r: { created: number; skipped_existing: number; skipped_no_tariff: string[]; period_label_fa: string }) => {
      invalidate()
      setMsg({ kind: 'success', text: `صدور «${r.period_label_fa}»: ${r.created.toLocaleString('fa-IR')} قبض جدید، ${r.skipped_existing.toLocaleString('fa-IR')} قبلاً صادر شده${r.skipped_no_tariff.length ? `، بدون تعرفه: ${r.skipped_no_tariff.join('، ')}` : ''}` })
    },
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })
  const cashPay = useMutation({
    mutationFn: () => api<{ payment_id: number }>(
      `/markets/${mid}/admin/charges/${cashTarget!.id}/cash-payment`,
      { body: { amount_rials: cashAmount, note: 'ثبت حضوری' } }),
    onSuccess: () => { setCashTarget(null); invalidate(); setMsg({ kind: 'success', text: 'پرداخت نقدی ثبت شد ✓' }) },
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })

  if (!mid || tariffsQ.isLoading) return <PageContainer><PageHeader title="شارژ ماهانهٔ برج" /><LoadingBox /></PageContainer>
  const sched = schedQ.data
  const t = reportQ.data

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="شارژ ماهانهٔ برج"
        subtitle="تعرفهٔ شارژ را به تفکیک متراژ تعیین کنید، تولید خودکار را زمان‌بندی کنید و روند وصول را ببینید."
        action={
          <Button variant="contained" startIcon={<AutoModeRounded />}
            disabled={generate.isPending} onClick={() => generate.mutate()}>
            صدور شارژ دورهٔ جاری ({t?.current_period_fa})
          </Button>
        } />
      {msg && <Alert severity={msg.kind} sx={{ mb: 2 }} onClose={() => setMsg(null)}>{msg.text}</Alert>}

      {/* کارت‌های خلاصه */}
      {t && (
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.4} sx={{ mb: 2.5 }}>
          <StatCard icon={<PaymentsRounded />} label="کل قبض‌شده" value={t.totals.assessed_rials / 10} tint="teal" />
          <StatCard icon={<PaymentsRounded />} label="وصول‌شده" value={t.totals.collected_rials / 10} />
          <StatCard icon={<AutoModeRounded />} label="ماندهٔ مطالبات" value={t.totals.remaining_rials / 10} tint="amber" />
          <StatCard icon={<AutoModeRounded />} label="نرخ وصول ٪" value={t.totals.collection_rate} />
        </Stack>
      )}

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="تعرفه‌ها و زمان‌بندی" />
        <Tab label="قبض‌های دوره" />
        <Tab label="گزارش روند و تراز واحدها" />
      </Tabs>

      {/* تب ۱: تعرفه‌ها + زمان‌بندی */}
      {tab === 0 && (
        <Stack spacing={2}>
          <Card>
            <CardContent>
              <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
                <Typography variant="subtitle1" fontWeight={700}>تعرفهٔ شارژ به تفکیک باند متراژ</Typography>
                <Button variant="contained" size="small" onClick={() => setTariffOpen(true)}>تعرفهٔ جدید</Button>
              </Stack>
              <Stack spacing={0.8}>
                {(tariffsQ.data?.items ?? []).map((tf) => (
                  <Box key={tf.id} sx={{
                    display: 'flex', alignItems: 'center', gap: 1.4, flexWrap: 'wrap', p: 1.2,
                    borderRadius: 3, bgcolor: 'action.hover',
                  }}>
                    <Chip size="small" color={tf.is_active ? 'primary' : 'default'}
                      label={tf.is_active ? 'فعال' : 'غیرفعال'} />
                    <Typography variant="body2" fontWeight={650} sx={{ flex: 1, minWidth: 160 }}>{tf.title}</Typography>
                    <Typography variant="caption" color="text.secondary">
                      متراژ {tf.min_area_m2.toLocaleString('fa-IR')}
                      {tf.max_area_m2 ? ` تا ${tf.max_area_m2.toLocaleString('fa-IR')}` : ' به بالا'} متر
                    </Typography>
                    <Typography variant="body2" fontWeight={700}>
                      {toman(tf.amount_rials)}{tf.mode === 'per_m2' ? ' / هر متر' : ' ماهانه'}
                    </Typography>
                    <Switch checked={tf.is_active} size="small"
                      onChange={() => tariffStatus.mutate(tf)} />
                  </Box>
                ))}
                {(tariffsQ.data?.items ?? []).length === 0 && (
                  <Typography variant="caption" color="text.secondary">
                    هنوز تعرفه‌ای تعریف نشده — با «تعرفهٔ جدید» باند متراژ و مبلغ را مشخص کنید.
                  </Typography>
                )}
              </Stack>
            </CardContent>
          </Card>

          {sched && (
            <Card><CardContent>
              <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1.5 }}>
                تولید خودکار شارژ ماهانه
              </Typography>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.6} alignItems="center">
                <TextField select size="small" label="روز تولید در ماه" sx={{ width: 170 }}
                  value={sched.day_of_month}
                  onChange={(e) => saveSchedule.mutate({
                    day_of_month: Number(e.target.value), due_days: sched.due_days,
                    enabled: sched.enabled, reason: 'به‌روزرسانی زمان‌بندی از فرم مدیریت',
                  })}>
                  {Array.from({ length: 28 }, (_, i) => (
                    <MenuItem key={i} value={i + 1}>روز {(i + 1).toLocaleString('fa-IR')} ماه</MenuItem>
                  ))}
                </TextField>
                <TextField select size="small" label="مهلت پرداخت" sx={{ width: 150 }}
                  value={sched.due_days}
                  onChange={(e) => saveSchedule.mutate({
                    day_of_month: sched.day_of_month, due_days: Number(e.target.value),
                    enabled: sched.enabled, reason: 'به‌روزرسانی زمان‌بندی از فرم مدیریت',
                  })}>
                  {Array.from({ length: 28 }, (_, i) => (
                    <MenuItem key={i} value={i + 1}>{(i + 1).toLocaleString('fa-IR')} روز بعد</MenuItem>
                  ))}
                </TextField>
                <Stack direction="row" alignItems="center">
                  <Switch checked={sched.enabled} onChange={(e) => saveSchedule.mutate({
                    day_of_month: sched.day_of_month, due_days: sched.due_days,
                    enabled: e.target.checked, reason: 'تغییر وضعیت تولید خودکار از فرم مدیریت',
                  })} />
                  <Typography variant="body2">تولید خودکار {sched.enabled ? 'فعال' : 'خاموش'}</Typography>
                </Stack>
                {sched.last_period && (
                  <Chip size="small" label={`آخرین تولید: ${sched.last_period}`} variant="outlined" />
                )}
              </Stack>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
                در روز انتخاب‌شدهٔ هر ماه، قبض همهٔ واحدهای دارای متراژ به‌صورت خودکار صادر می‌شود (ایدمپوتنت — تکراری ساخته نمی‌شود).
              </Typography>
            </CardContent></Card>
          )}
        </Stack>
      )}

      {/* تب ۲: قبض‌ها */}
      {tab === 1 && (
        <Card>
          <CardContent>
            <Stack direction="row" spacing={1.4} alignItems="center" sx={{ mb: 1.6, flexWrap: 'wrap' }}>
              <TextField select size="small" label="دوره" sx={{ width: 190 }}
                value={period} onChange={(e) => setPeriod(e.target.value)}>
                <MenuItem value="">همهٔ دوره‌ها</MenuItem>
                {(chargesQ.data?.periods ?? []).map((p) => (
                  <MenuItem key={p} value={p}>{p}</MenuItem>
                ))}
              </TextField>
              <Typography variant="caption" color="text.secondary" sx={{ flex: 1 }}>
                {(chargesQ.data?.current_period_fa) && `دورهٔ جاری: ${chargesQ.data.current_period_fa}`}
              </Typography>
            </Stack>
            <Stack spacing={0.8}>
              {(chargesQ.data?.items ?? []).map((a) => (
                <Box key={a.id} sx={{
                  display: 'flex', alignItems: 'center', gap: 1.4, flexWrap: 'wrap', p: 1.3,
                  borderRadius: 3, bgcolor: 'action.hover',
                }}>
                  <StatusChip status={a.status} small />
                  <Typography variant="body2" fontWeight={700} sx={{ minWidth: 88 }}>{a.period_label}</Typography>
                  <Typography variant="body2" sx={{ flex: 1, minWidth: 150 }}>
                    واحد {a.unit_number}{a.resident_name ? ` — ${a.resident_name}` : ''}
                    <span style={{ opacity: 0.6, fontSize: 11 }}> • {a.area_m2.toLocaleString('fa-IR')} متر</span>
                  </Typography>
                  <Typography variant="body2" fontWeight={700}>{toman(a.amount_rials)}</Typography>
                  {a.remaining_rials > 0 && a.status !== 'void' ? (
                    <>
                      <Typography variant="caption" color="error.main">
                        مانده: {toman(a.remaining_rials)}
                      </Typography>
                      <Button size="small" variant="outlined" startIcon={<PaymentsRounded />}
                        onClick={() => { setCashTarget(a); setCashAmount(a.remaining_rials) }}>
                        ثبت پرداخت نقدی
                      </Button>
                    </>
                  ) : a.status === 'paid'
                    ? <Chip size="small" label="تسویه‌شده ✓" color="success" variant="outlined" />
                    : null}
                </Box>
              ))}
              {(chargesQ.data?.items ?? []).length === 0 && (
                <Typography variant="caption" color="text.secondary">قبضی برای این دوره صادر نشده است.</Typography>
              )}
            </Stack>
          </CardContent>
        </Card>
      )}

      {/* تب ۳: گزارش */}
      {tab === 2 && t && (
        <Stack spacing={2}>
          <Card><CardContent>
            <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }}>روند وصول شارژ برج</Typography>
            <TrendLine points={t.trend.map((x) => ({ label: x.period, a: x.assessed_rials, b: x.collected_rials }))}
              labelA="قبض‌شده" labelB="وصول‌شده" />
          </CardContent></Card>
          <Card><CardContent>
            <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }}>معوق‌ترین واحدها</Typography>
            {t.delinquents.length === 0
              ? <Typography variant="caption" color="text.secondary">معوقی وجود ندارد ✓</Typography>
              : <Stack spacing={0.8}>
                {t.delinquents.map((d) => (
                  <Box key={d.unit_number} sx={{ display: 'flex', alignItems: 'center', gap: 1.4, p: 1.1, borderRadius: 3, bgcolor: 'action.hover' }}>
                    <Typography variant="body2" fontWeight={700} sx={{ minWidth: 70 }}>واحد {d.unit_number}</Typography>
                    <Typography variant="caption" color="text.secondary" sx={{ flex: 1 }}>
                      {d.resident_name ?? '—'} • {d.area_m2.toLocaleString('fa-IR')} متر
                      {d.overdue_rials > 0 ? ` • گذشته از مهلت: ${toman(d.overdue_rials)}` : ''}
                    </Typography>
                    <Typography variant="body2" fontWeight={700} color="error.main">{toman(d.debt_rials)}</Typography>
                  </Box>
                ))}
              </Stack>}
          </CardContent></Card>
          <Card><CardContent>
            <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }}>تراز همهٔ واحدها (بستانکاری / بدهکاری)</Typography>
            <Stack spacing={0.8}>
              {t.units.map((u) => (
                <Box key={u.unit_number} sx={{ display: 'flex', alignItems: 'center', gap: 1.4, p: 1.1, borderRadius: 3, bgcolor: 'action.hover' }}>
                  <Chip size="small" color={u.status === 'debtor' ? 'error' : u.status === 'creditor' ? 'success' : 'default'}
                    label={u.status === 'debtor' ? 'بدهکار' : u.status === 'creditor' ? 'بستانکار' : 'تسویه'} />
                  <Typography variant="body2" fontWeight={650} sx={{ flex: 1 }}>
                    واحد {u.unit_number}{u.resident_name ? ` — ${u.resident_name}` : ''}
                  </Typography>
                  <Typography variant="body2" fontWeight={700}
                    color={u.debt_rials > 0 ? 'error.main' : u.credit_rials > 0 ? 'success.main' : 'text.secondary'}>
                    {u.debt_rials > 0 ? toman(u.debt_rials) : u.credit_rials > 0 ? `+ ${toman(u.credit_rials)}` : '—'}
                  </Typography>
                </Box>
              ))}
            </Stack>
          </CardContent></Card>
        </Stack>
      )}

      {/* دیالوگ تعرفهٔ جدید */}
      <TariffDialog open={tariffOpen} onClose={() => setTariffOpen(false)} onSave={(b) => saveTariff.mutate(b)} />
      {/* دیالوگ پرداخت نقدی */}
      <Dialog open={!!cashTarget} onClose={() => setCashTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>ثبت پرداخت نقدی — واحد {cashTarget?.unit_number}</DialogTitle>
        <DialogContent>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.4 }}>
            شارژ {cashTarget?.period_label} — مانده: {toman(cashTarget?.remaining_rials)}
          </Typography>
          <TextField fullWidth type="number" label="مبلغ دریافتی (ریال)" value={cashAmount}
            onChange={(e) => setCashAmount(Number(e.target.value) || 0)}
            helperText={`معادل ${toman(cashAmount)}`} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCashTarget(null)}>انصراف</Button>
          <Button variant="contained" disabled={cashPay.isPending || cashAmount <= 0}
            onClick={() => cashPay.mutate()}>
            ثبت دریافت
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}

function TariffDialog({ open, onClose, onSave }: {
  open: boolean; onClose: () => void; onSave: (b: Record<string, unknown>) => void
}) {
  const [form, setForm] = useState<{ title: string; mode: 'fixed' | 'per_m2'; min_area_m2: number; max_area_m2: number | null; amount_rials: number }>({ title: '', mode: 'fixed', min_area_m2: 0, max_area_m2: 90, amount_rials: 1_000_000 })
  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>تعرفهٔ شارژ جدید — باند متراژ</DialogTitle>
      <DialogContent>
        <Stack spacing={1.6} sx={{ mt: 0.5 }}>
          <TextField size="small" label="عنوان تعرفه" value={form.title}
            onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
            placeholder="مثلاً: واحد متوسط ۹۱ تا ۱۲۰ متر" />
          <Stack direction="row" spacing={1.6}>
            <TextField size="small" type="number" label="از متراژ (متر)" value={form.min_area_m2}
              onChange={(e) => setForm((f) => ({ ...f, min_area_m2: Number(e.target.value) || 0 }))} />
            <TextField size="small" type="number" label="تا متراژ (خالی = به بالا)"
              value={form.max_area_m2 ?? ''}
              onChange={(e) => setForm((f) => ({
                ...f, max_area_m2: e.target.value === '' ? null : Number(e.target.value),
              }))} />
          </Stack>
          <Stack direction="row" spacing={1.6}>
            <TextField select size="small" label="نحوهٔ محاسبه" sx={{ width: 200 }}
              value={form.mode}
              onChange={(e) => setForm((f) => ({ ...f, mode: e.target.value as 'fixed' | 'per_m2' }))}>
              <MenuItem value="fixed">مبلغ ثابت ماهانه</MenuItem>
              <MenuItem value="per_m2">مبلغ هر متر مربع</MenuItem>
            </TextField>
            <TextField size="small" type="number" label="مبلغ (ریال)" value={form.amount_rials}
              onChange={(e) => setForm((f) => ({ ...f, amount_rials: Number(e.target.value) || 0 }))}
              helperText={`معادل ${toman(form.amount_rials)}${form.mode === 'per_m2' ? ' برای هر متر' : ''}`} />
          </Stack>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>انصراف</Button>
        <Button variant="contained" disabled={!form.title || form.amount_rials <= 0}
          onClick={() => { onSave(form); onClose() }}>
          ثبت تعرفه
        </Button>
      </DialogActions>
    </Dialog>
  )
}
