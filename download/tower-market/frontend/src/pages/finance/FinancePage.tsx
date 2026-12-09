/** مالی برج — سرفصل‌های هزینه‌ای/درآمدی، ثبت سند، گزارش تراز صندوق و بستانکاری/بدهکاری واحدها (v1.11 — نقش: مدیر برج / حسابدار) */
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
import AccountTreeRounded from '@mui/icons-material/AccountTreeRounded'
import AddCardRounded from '@mui/icons-material/AddCardRounded'
import InsightsRounded from '@mui/icons-material/InsightsRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { api, ApiError } from '../../api/client'
import { LoadingBox, PageContainer, PageHeader, StatCard, StatusChip } from '../../components/common'
import { BarChart, DONUT_COLORS, DonutChart, TrendLine, periodFa } from '../../components/charts'
import { useAuth } from '../../state/auth'

interface Account { id: number; kind: 'expense' | 'income'; name: string; description: string | null; is_active: boolean }
interface Entry {
  id: number; account_name: string | null; direction: 'expense' | 'income'
  amount_rials: number; title: string; occurred_at: string; method: string
  receipt_no: string | null; period_label: string | null; status: string; void_reason: string | null
}
interface FinReport {
  income_rials: number; expense_rials: number; charge_collected_rials: number
  fund_balance_rials: number
  by_account: { account: string; kind: string; total_rials: number }[]
  trend: { period: string; income_rials: number; expense_rials: number }[]
  unit_balances: { unit_number: string; resident_name: string | null; area_m2: number
    debt_rials: number; credit_rials: number; status: string }[]
  current_period_fa: string
}

function toman(r: number | null | undefined): string {
  if (r == null) return '—'
  return `${r.toLocaleString('fa-IR')} تومان`
}

export default function FinancePage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [tab, setTab] = useState(0)
  const [accOpen, setAccOpen] = useState(false)
  const [entryOpen, setEntryOpen] = useState(false)
  const [msg, setMsg] = useState<{ kind: 'success' | 'error'; text: string } | null>(null)
  const [accForm, setAccForm] = useState({ kind: 'expense', name: '', description: '' })
  const [entryForm, setEntryForm] = useState({
    account_id: 0, amount_rials: 0, title: '',
    occurred_at: new Date().toISOString().slice(0, 10), method: 'cash', receipt_no: '',
  })

  const accQ = useQuery({
    queryKey: ['finance-accounts', mid],
    queryFn: () => api<{ items: Account[] }>(`/markets/${mid}/finance/accounts`),
    enabled: !!mid,
  })
  const entriesQ = useQuery({
    queryKey: ['finance-entries', mid],
    queryFn: () => api<{ items: Entry[] }>(`/markets/${mid}/finance/entries`),
    enabled: !!mid,
  })
  const repQ = useQuery({
    queryKey: ['finance-report', mid],
    queryFn: () => api<FinReport>(`/markets/${mid}/finance/report`),
    enabled: !!mid,
  })

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ['finance-accounts', mid] })
    qc.invalidateQueries({ queryKey: ['finance-entries', mid] })
    qc.invalidateQueries({ queryKey: ['finance-report', mid] })
  }

  const createAcc = useMutation({
    mutationFn: () => api(`/markets/${mid}/finance/accounts`,
      { body: { kind: accForm.kind, name: accForm.name, description: accForm.description || undefined } }),
    onSuccess: () => { setAccOpen(false); invalidate(); setMsg({ kind: 'success', text: 'سرفصل ثبت شد ✓' }) },
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })
  const accStatus = useMutation({
    mutationFn: (a: Account) => api(`/markets/${mid}/finance/accounts/${a.id}/status`,
      { body: { is_active: !a.is_active, reason: 'تغییر وضعیت از فرم مالی برج' } }),
    onSuccess: () => invalidate(),
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })
  const createEntry = useMutation({
    mutationFn: () => api(`/markets/${mid}/finance/entries`, { body: entryForm }),
    onSuccess: () => {
      setEntryOpen(false); invalidate()
      setMsg({ kind: 'success', text: 'سند مالی ثبت شد ✓' })
    },
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })
  const voidEntry = useMutation({
    mutationFn: (e: Entry) => api(`/markets/${mid}/finance/entries/${e.id}/void`,
      { body: { reason: 'ابطال از فرم مالی برج — سند اصلاحی جداگانه صادر می‌شود' } }),
    onSuccess: () => invalidate(),
    onError: (e) => setMsg({ kind: 'error', text: e instanceof ApiError ? e.message : 'خطا' }),
  })

  const rep = repQ.data
  const expenseSlices = useMemo(() => (rep?.by_account ?? [])
    .filter((x) => x.kind === 'expense')
    .map((x, i) => ({ label: x.account, value: x.total_rials, color: DONUT_COLORS[i % DONUT_COLORS.length] })), [rep])
  const activeAccounts = (accQ.data?.items ?? []).filter((a) => a.is_active)

  if (!mid || repQ.isLoading) return <PageContainer><PageHeader title="مالی برج" /><LoadingBox /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="مالی برج"
        subtitle="سرفصل‌های هزینه‌ای و درآمدی را تعریف کنید، اسناد مالی را ثبت کنید و اوضاع بستانکاری و بدهکاری برج را ببینید."
        action={
          <Stack direction="row" spacing={1}>
            <Button variant="outlined" startIcon={<AccountTreeRounded />}
              onClick={() => setAccOpen(true)}>سرفصل جدید</Button>
            <Button variant="contained" startIcon={<AddCardRounded />}
              disabled={activeAccounts.length === 0}
              onClick={() => { setEntryForm((f) => ({ ...f, account_id: activeAccounts[0]?.id ?? 0 })); setEntryOpen(true) }}>
              ثبت سند مالی
            </Button>
          </Stack>
        } />
      {msg && <Alert severity={msg.kind} sx={{ mb: 2 }} onClose={() => setMsg(null)}>{msg.text}</Alert>}

      {rep && (
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.4} sx={{ mb: 2.5 }}>
          <StatCard icon={<InsightsRounded />} label="شارژ وصول‌شده" value={rep.charge_collected_rials / 10} />
          <StatCard icon={<InsightsRounded />} label="سایر درآمدها" value={rep.income_rials / 10} />
          <StatCard icon={<InsightsRounded />} label="هزینه‌ها" value={rep.expense_rials / 10} tint="amber" />
          <StatCard icon={<InsightsRounded />} label="تراز صندوق" value={rep.fund_balance_rials / 10}
            tint={rep.fund_balance_rials >= 0 ? 'teal' : 'amber'} />
        </Stack>
      )}

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="سرفصل‌ها" />
        <Tab label="اسناد مالی" />
        <Tab label="گزارش‌ها" />
      </Tabs>

      {/* تب ۱: سرفصل‌ها */}
      {tab === 0 && (
        <Card><CardContent>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.4 }}>
            سرفصل‌های هزینه‌ای و درآمدی را اینجا تعریف و مدیریت کنید — هر سند مالی زیر یک سرفصل ثبت می‌شود.
          </Typography>
          <Stack spacing={0.8}>
            {(accQ.data?.items ?? []).map((a) => (
              <Box key={a.id} sx={{ display: 'flex', alignItems: 'center', gap: 1.4, p: 1.2, borderRadius: 3, bgcolor: 'action.hover', flexWrap: 'wrap' }}>
                <Chip size="small" color={a.kind === 'expense' ? 'warning' : 'success'}
                  label={a.kind === 'expense' ? 'هزینه' : 'درآمد'} variant="outlined" />
                <Typography variant="body2" fontWeight={650} sx={{ flex: 1, minWidth: 140 }}>{a.name}</Typography>
                {a.description && <Typography variant="caption" color="text.secondary">{a.description}</Typography>}
                <Switch size="small" checked={a.is_active} onChange={() => accStatus.mutate(a)} />
              </Box>
            ))}
            {(accQ.data?.items ?? []).length === 0 && (
              <Typography variant="caption" color="text.secondary">هنوز سرفصلی تعریف نشده است.</Typography>
            )}
          </Stack>
        </CardContent></Card>
      )}

      {/* تب ۲: اسناد */}
      {tab === 1 && (
        <Card><CardContent>
          <Stack spacing={0.8}>
            {(entriesQ.data?.items ?? []).map((e) => (
              <Box key={e.id} sx={{ display: 'flex', alignItems: 'center', gap: 1.4, p: 1.2, borderRadius: 3, bgcolor: 'action.hover', flexWrap: 'wrap' }}>
                <StatusChip status={e.status} small />
                <Chip size="small" color={e.direction === 'expense' ? 'warning' : 'success'} variant="outlined"
                  label={e.direction === 'expense' ? 'هزینه' : 'درآمد'} />
                <Box sx={{ flex: 1, minWidth: 180 }}>
                  <Typography variant="body2" fontWeight={650}>{e.title}</Typography>
                  <Typography variant="caption" color="text.secondary">
                    {e.account_name} • {e.occurred_at}{e.receipt_no ? ` • سند: ${e.receipt_no}` : ''}
                    {e.void_reason ? ` • دلیل ابطال: ${e.void_reason}` : ''}
                  </Typography>
                </Box>
                <Typography variant="body2" fontWeight={700}
                  color={e.direction === 'expense' ? 'warning.dark' : 'success.main'}>
                  {e.direction === 'expense' ? '−' : '+'} {toman(e.amount_rials)}
                </Typography>
                {e.status === 'active' && (
                  <Button size="small" color="inherit" onClick={() => voidEntry.mutate(e)}>ابطال</Button>
                )}
              </Box>
            ))}
            {(entriesQ.data?.items ?? []).length === 0 && (
              <Typography variant="caption" color="text.secondary">سندی ثبت نشده است.</Typography>
            )}
          </Stack>
        </CardContent></Card>
      )}

      {/* تب ۳: گزارش‌ها */}
      {tab === 2 && rep && (
        <Stack spacing={2}>
          <Card><CardContent>
            <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }}>روند درآمد و هزینهٔ برج</Typography>
            <TrendLine points={rep.trend.map((x) => ({ label: x.period, a: x.income_rials, b: x.expense_rials }))}
              labelA="درآمد اسناد" labelB="هزینه‌ها" />
            <Typography variant="caption" color="text.secondary">
              شارژ وصول‌شده در تراز صندوق لحاظ شده است؛ این نمودار فقط اسناد ثبت‌شدهٔ مالی را نشان می‌دهد.
            </Typography>
          </CardContent></Card>
          <Card><CardContent>
            <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1.4 }}>هزینه‌ها به تفکیک سرفصل</Typography>
            {expenseSlices.length === 0
              ? <Typography variant="caption" color="text.secondary">هزینه‌ای ثبت نشده است.</Typography>
              : <DonutChart slices={expenseSlices} />}
          </CardContent></Card>
          <Card><CardContent>
            <Typography variant="subtitle1" fontWeight={700} sx={{ mb: 1 }}>بستانکاری و بدهکاری برج</Typography>
            <Stack spacing={0.8}>
              {rep.unit_balances.map((u) => (
                <Box key={u.unit_number} sx={{ display: 'flex', alignItems: 'center', gap: 1.4, p: 1.1, borderRadius: 3, bgcolor: 'action.hover' }}>
                  <Chip size="small" color={u.status === 'debtor' ? 'error' : u.status === 'creditor' ? 'success' : 'default'}
                    label={u.status === 'debtor' ? 'بدهکار' : u.status === 'creditor' ? 'بستانکار' : 'تسویه'} />
                  <Typography variant="body2" fontWeight={650} sx={{ flex: 1 }}>
                    واحد {u.unit_number}{u.resident_name ? ` — ${u.resident_name}` : ''}
                    <span style={{ opacity: 0.6, fontSize: 11 }}> • {u.area_m2.toLocaleString('fa-IR')} متر</span>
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

      {/* دیالوگ سرفصل */}
      <Dialog open={accOpen} onClose={() => setAccOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>سرفصل جدید</DialogTitle>
        <DialogContent>
          <Stack spacing={1.6} sx={{ mt: 0.5 }}>
            <TextField select label="نوع سرفصل" value={accForm.kind}
              onChange={(e) => setAccForm((f) => ({ ...f, kind: e.target.value }))}>
              <MenuItem value="expense">هزینه</MenuItem>
              <MenuItem value="income">درآمد</MenuItem>
            </TextField>
            <TextField label="نام سرفصل" value={accForm.name}
              onChange={(e) => setAccForm((f) => ({ ...f, name: e.target.value }))}
              placeholder="مثلاً: آسانسور، نگهبانی، اجارهٔ فضای مشترک" />
            <TextField label="توضیح (اختیاری)" value={accForm.description}
              onChange={(e) => setAccForm((f) => ({ ...f, description: e.target.value }))} />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAccOpen(false)}>انصراف</Button>
          <Button variant="contained" disabled={!accForm.name || createAcc.isPending}
            onClick={() => createAcc.mutate()}>ثبت سرفصل</Button>
        </DialogActions>
      </Dialog>

      {/* دیالوگ سند */}
      <Dialog open={entryOpen} onClose={() => setEntryOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>ثبت سند مالی</DialogTitle>
        <DialogContent>
          <Stack spacing={1.6} sx={{ mt: 0.5 }}>
            <Stack direction="row" spacing={1.6}>
              <TextField select fullWidth label="سرفصل" value={entryForm.account_id}
                onChange={(e) => setEntryForm((f) => ({ ...f, account_id: Number(e.target.value) }))}>
                {activeAccounts.map((a) => (
                  <MenuItem key={a.id} value={a.id}>
                    {a.name} ({a.kind === 'expense' ? 'هزینه' : 'درآمد'})
                  </MenuItem>
                ))}
              </TextField>
              <TextField type="number" label="مبلغ (ریال)" sx={{ width: 180 }}
                value={entryForm.amount_rials}
                onChange={(e) => setEntryForm((f) => ({ ...f, amount_rials: Number(e.target.value) || 0 }))}
                helperText={toman(entryForm.amount_rials)} />
            </Stack>
            <TextField label="شرح سند" value={entryForm.title}
              onChange={(e) => setEntryForm((f) => ({ ...f, title: e.target.value }))}
              placeholder="مثلاً: سرویس ماهانهٔ آسانسور — شرکت پارس" />
            <Stack direction="row" spacing={1.6}>
              <TextField type="date" label="تاریخ وقوع" size="small" fullWidth
                value={entryForm.occurred_at}
                onChange={(e) => setEntryForm((f) => ({ ...f, occurred_at: e.target.value }))}
                InputLabelProps={{ shrink: true }} />
              <TextField select size="small" label="روش" sx={{ width: 130 }}
                value={entryForm.method}
                onChange={(e) => setEntryForm((f) => ({ ...f, method: e.target.value }))}>
                <MenuItem value="cash">نقدی</MenuItem>
                <MenuItem value="bank">بانکی</MenuItem>
                <MenuItem value="other">سایر</MenuItem>
              </TextField>
            </Stack>
            <TextField size="small" label="شمارهٔ سند / پیگیری (اختیاری)"
              value={entryForm.receipt_no}
              onChange={(e) => setEntryForm((f) => ({ ...f, receipt_no: e.target.value }))} />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEntryOpen(false)}>انصراف</Button>
          <Button variant="contained" disabled={createEntry.isPending || !entryForm.title
            || entryForm.amount_rials <= 0 || !entryForm.account_id}
            onClick={() => createEntry.mutate()}>ثبت سند</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
