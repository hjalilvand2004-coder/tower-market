/** پنل حکمرانی — رسیدگی به پرونده‌ها، اقدامات انضباطی، محدودیت تعامل، ممیزی مشاهده و دفتر مالی */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Divider from '@mui/material/Divider'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { EmptyBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'

const fa = (n?: number) => (n ?? 0).toLocaleString('fa-IR')
const STATUS_FA: Record<string, string> = {
  submitted: 'ثبت‌شده', triaged: 'دسته‌بندی‌شده', assigned: 'تخصیص‌یافته',
  awaiting_response: 'در انتظار پاسخ', settlement_proposed: 'پیشنهاد حل‌وفصل',
  decided: 'تصمیم‌گرفته', appealed: 'اعتراض‌شده', second_review: 'بررسی دوم', closed: 'بسته',
}

interface CaseRow { id: number; case_number: string; category: string; priority: string; status: string; title: string; response_deadline?: string; raised_by_id: number; against_user_id?: number }

export default function AdminGovernancePage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [tab, setTab] = useState(0)
  const [snack, setSnack] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [ledgerReason, setLedgerReason] = useState('')

  const notify = (m: string) => { setSnack(m); setErr(null); qc.invalidateQueries() }
  const fail = (e: unknown) => setErr((e as Error).message)
  const act = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: Record<string, unknown> }) =>
      api(path, { method: 'POST', body: body ?? {} }),
    onSuccess: () => notify('انجام شد'),
    onError: fail,
  })

  const casesQ = useQuery({
    queryKey: ['gov-cases', mid],
    queryFn: () => api<{ items: CaseRow[] }>(`/markets/${mid}/dispute-cases`),
    enabled: !!mid, refetchInterval: 30_000,
  })
  const modQ = useQuery({
    queryKey: ['gov-mod', mid],
    queryFn: () => api<{ items: { id: number; action_type: string; reason: string; status: string; is_emergency: boolean }[] }>(`/markets/${mid}/admin/moderation-actions`),
    enabled: !!mid,
  })
  const resQ = useQuery({
    queryKey: ['gov-res', mid],
    queryFn: () => api<{ items: { id: number; user_a_id: number; user_b_id: number; reason: string; status: string; until?: string }[] }>(`/markets/${mid}/admin/interaction-restrictions`),
    enabled: !!mid,
  })
  const logQ = useQuery({
    queryKey: ['gov-logs', mid],
    queryFn: () => api<{ items: { id: number; viewer_id: number; entity_type: string; entity_id?: number; reason: string; created_at: string }[] }>(`/markets/${mid}/admin/sensitive-access-logs`),
    enabled: !!mid,
  })
  const ledgerQ = useQuery({
    queryKey: ['gov-ledger', mid, ledgerReason],
    queryFn: () => api<{ items: { id: number; entry_group: string; from: string; to: string; amount_rials: number; note?: string }[] }>(
      `/markets/${mid}/admin/ledger?reason=${encodeURIComponent(ledgerReason)}`),
    enabled: !!mid && ledgerReason.trim().length >= 5,
  })
  const reportQ = useQuery({
    queryKey: ['gov-report', mid],
    queryFn: () => api<{ balances: Record<string, number>; commission_total: number; refund_total: number }>(
      `/markets/${mid}/admin/financial-report`),
    enabled: !!mid,
  })

  const TABS = ['پرونده‌های اختلاف', 'اقدامات انضباطی', 'محدودیت تعامل', 'ممیزی مشاهده', 'دفتر مالی جدا']
  return (
    <PageContainer>
      <PageHeader title="حکمرانی و رسیدگی مستقل" />
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
        تفکیک مدیریت فروش از داوری و امور مالی: تخصیص فاقد تعارض، تصمیم مستند با مسیر اعتراض، اقدام متناسب و مشاهدهٔ ممیزی‌شده.
      </Typography>
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {snack && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSnack(null)}>{snack}</Alert>}
      <Tabs value={tab} onChange={(_e, v) => setTab(v)} sx={{ mb: 2 }} variant="scrollable">
        {TABS.map((t) => <Tab key={t} label={t} />)}
      </Tabs>

      {/* ── پرونده‌ها ── */}
      {tab === 0 && (
        <Stack spacing={1.5}>
          {casesQ.isLoading && <LoadingBox />}
          {casesQ.data?.items.length === 0 && <EmptyBox title="پرونده‌ای در این برج نیست" />}
          {casesQ.data?.items.map((c) => <CaseRow key={c.id} c={c} mid={mid} act={act} />)}
        </Stack>
      )}

      {/* ── اقدامات انضباطی ── */}
      {tab === 1 && (
        <Stack spacing={2}>
          <ModerationForm mid={mid} act={act} />
          <Divider />
          {modQ.data?.items.map((a) => (
            <Box key={a.id} sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 2, p: 1.4 }}>
              <Stack direction="row" spacing={1} alignItems="center">
                <Chip size="small" color={a.status === 'active' ? 'warning' : 'default'} label={a.action_type} />
                {a.is_emergency && <Chip size="small" color="error" label="اضطراری" />}
                <Typography variant="caption" sx={{ flex: 1 }}>{a.reason}</Typography>
                {a.status === 'active' && (
                  <Button size="small" onClick={() => act.mutate({
                    path: `/markets/${mid}/admin/moderation-actions/${a.id}/revoke`,
                    body: { note: 'بازبینی شد و لغو گردید' },
                  })}>لغو</Button>
                )}
              </Stack>
            </Box>
          ))}
        </Stack>
      )}

      {/* ── محدودیت تعامل ── */}
      {tab === 2 && (
        <Stack spacing={2}>
          <RestrictionForm mid={mid} act={act} />
          <Divider />
          {resQ.data?.items.map((r) => (
            <Box key={r.id} sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 2, p: 1.4 }}>
              <Stack direction="row" spacing={1} alignItems="center">
                <Chip size="small" color={r.status === 'active' ? 'warning' : 'default'}
                  label={`کاربر ${fa(r.user_a_id)} ↔ کاربر ${fa(r.user_b_id)}`} />
                <Typography variant="caption" sx={{ flex: 1 }}>{r.reason}</Typography>
                {r.status === 'active' && (
                  <Button size="small" onClick={() => act.mutate({
                    path: `/markets/${mid}/admin/interaction-restrictions/${r.id}/revoke`,
                    body: { note: 'بازبینی شد' },
                  })}>لغو</Button>
                )}
              </Stack>
            </Box>
          ))}
        </Stack>
      )}

      {/* ── ممیزی مشاهده ── */}
      {tab === 3 && (
        <Stack spacing={1}>
          {logQ.data?.items.length === 0 && <EmptyBox title="موردی ثبت نشده است" />}
          {logQ.data?.items.map((l) => (
            <Box key={l.id} sx={{ bgcolor: 'action.hover', borderRadius: 2, p: 1.2 }}>
              <Typography variant="caption">
                {new Date(l.created_at).toLocaleString('fa-IR')} — کاربر {fa(l.viewer_id)} —
                {' '}{l.entity_type}{l.entity_id ? `#${fa(l.entity_id)}` : ''} — دلیل: {l.reason}
              </Typography>
            </Box>
          ))}
        </Stack>
      )}

      {/* ── دفتر مالی جدا ── */}
      {tab === 4 && (
        <Stack spacing={2}>
          <Alert severity="info">
            وجوه خریداران، بدهی فروشندگان و درآمد برج حساب‌های جدایند؛ مشاهده نیازمند ثبت دلیل عملیاتی است و ممیزی می‌شود.
          </Alert>
          <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
            <TextField size="small" sx={{ flex: 1, minWidth: 240 }} label="دلیل عملیاتی مشاهدهٔ دفتر"
              value={ledgerReason} onChange={(e) => setLedgerReason(e.target.value)} />
            <Button variant="contained" disabled={ledgerReason.trim().length < 5}
              onClick={() => qc.invalidateQueries({ queryKey: ['gov-ledger', mid] })}>
              نمایش دفتر
            </Button>
          </Stack>
          {reportQ.data && (
            <Stack direction="row" spacing={1} flexWrap="wrap">
              {Object.entries(reportQ.data.balances).map(([acc, v]) => (
                <Chip key={acc} size="small" label={`${acc}: ${fa(v)} ریال`} variant="outlined" />
              ))}
              <Chip size="small" color="primary" label={`کارمزد تسویه‌شده: ${fa(reportQ.data.commission_total)} ریال`} />
            </Stack>
          )}
          {ledgerQ.data?.items.slice(0, 50).map((e) => (
            <Box key={e.id} sx={{ bgcolor: 'action.hover', borderRadius: 2, p: 1.2 }}>
              <Typography variant="caption">
                {e.entry_group} — {e.from} → {e.to} — {fa(e.amount_rials)} ریال{e.note ? ` — ${e.note}` : ''}
              </Typography>
            </Box>
          ))}
        </Stack>
      )}
    </PageContainer>
  )

  function CaseRow({ c, mid, act }: { c: CaseRow; mid: number; act: { mutate: (a: { path: string; body?: Record<string, unknown> }) => void; isPending: boolean } }) {
    const [assignee, setAssignee] = useState('')
    const [declared, setDeclared] = useState(false)
    const [decision, setDecision] = useState('partial')
    const [rationale, setRationale] = useState('')
    const [refund, setRefund] = useState('0')
    const [open, setOpen] = useState(false)
    return (
      <Box sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 2, p: 1.5 }}>
        <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
          <Chip size="small" label={c.case_number} />
          <Typography variant="subtitle2" sx={{ flex: 1 }}>{c.title}</Typography>
          <Chip size="small" color={c.status === 'closed' ? 'default' : 'warning'} label={STATUS_FA[c.status] ?? c.status} />
          <Button size="small" onClick={() => setOpen(!open)}>{open ? 'بستن' : 'اقدام'}</Button>
        </Stack>
        {open && (
          <Stack spacing={1.5} sx={{ mt: 1.4 }}>
            <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
              <TextField size="small" sx={{ width: 140 }} label="شناسه رسیدگی‌کننده"
                value={assignee} onChange={(e) => setAssignee(e.target.value.replace(/\D/g, ''))} />
              <Chip size="small" clickable color={declared ? 'primary' : 'default'} label="تعارض اظهاری"
                onClick={() => setDeclared(!declared)} />
              <Button size="small" variant="contained"
                disabled={!assignee}
                onClick={() => act.mutate({ path: `/dispute-cases/${c.id}/assign`, body: { assignee_id: Number(assignee), declared_conflict: declared } })}>
                تخصیص
              </Button>
            </Stack>
            {c.status !== 'closed' && (
              <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                <TextField size="small" select sx={{ width: 150 }} label="تصمیم" value={decision}
                  SelectProps={{ native: true }}
                  onChange={(e) => setDecision(e.target.value)}>
                  {['favor_complainant', 'favor_respondent', 'partial', 'dismissed'].map((d) => (
                    <option key={d} value={d}>{{
                      favor_complainant: 'به نفع شاکی', favor_respondent: 'به نفع پاسخ‌دهنده',
                      partial: 'جزئی', dismissed: 'مردود',
                    }[d]}</option>
                  ))}
                </TextField>
                <TextField size="small" sx={{ width: 150 }} label="بازپرداخت (ریال)"
                  value={refund} onChange={(e) => setRefund(e.target.value.replace(/\D/g, ''))} />
                <TextField size="small" sx={{ flex: 1, minWidth: 200 }} label="دلیل تصمیم (الزامی)"
                  value={rationale} onChange={(e) => setRationale(e.target.value)} />
                <Button size="small" variant="contained"
                  disabled={rationale.trim().length < 10}
                  onClick={() => act.mutate({ path: `/dispute-cases/${c.id}/decide`, body: { decision, rationale: rationale.trim(), refund_rials: Number(refund || 0) } })}>
                  ثبت تصمیم
                </Button>
              </Stack>
            )}
          </Stack>
        )}
      </Box>
    )
  }

  function ModerationForm({ mid, act }: { mid: number; act: { mutate: (a: { path: string; body?: Record<string, unknown> }) => void; isPending: boolean } }) {
    const [f, setF] = useState({ action_type: 'confidential_warning', target_user_id: '', reason: '', hours: '' })
    return (
      <Stack direction="row" spacing={1} flexWrap="wrap" alignItems="center">
        <TextField size="small" select sx={{ width: 190 }} label="نوع اقدام" value={f.action_type}
          SelectProps={{ native: true }}
          onChange={(e) => setF({ ...f, action_type: e.target.value })}>
          {['confidential_warning', 'require_intermediary_delivery', 'restrict_messaging', 'pause_offer',
            'suspend_selling', 'revoke_seller', 'emergency_suspension'].map((t) => (
            <option key={t} value={t}>{{
              confidential_warning: 'اخطار محرمانه', require_intermediary_delivery: 'الزام تحویل واسطه‌ای',
              restrict_messaging: 'محدودیت پیام', pause_offer: 'توقف عرضه',
              suspend_selling: 'تعلیق فروشندگی', revoke_seller: 'لغو مجوز فروش',
              emergency_suspension: 'تعلیق اضطراری',
            }[t]}</option>
          ))}
        </TextField>
        <TextField size="small" sx={{ width: 130 }} label="شناسهٔ کاربر" value={f.target_user_id}
          onChange={(e) => setF({ ...f, target_user_id: e.target.value.replace(/\D/g, '') })} />
        <TextField size="small" sx={{ width: 110 }} label="مدت (ساعت)" value={f.hours}
          onChange={(e) => setF({ ...f, hours: e.target.value.replace(/\D/g, '') })} />
        <TextField size="small" sx={{ flex: 1, minWidth: 180 }} label="دلیل" value={f.reason}
          onChange={(e) => setF({ ...f, reason: e.target.value })} />
        <Button size="small" variant="contained"
          disabled={f.reason.trim().length < 5 || !f.target_user_id}
          onClick={() => act.mutate({
            path: `/markets/${mid}/admin/moderation-actions`,
            body: { action_type: f.action_type, reason: f.reason.trim(), target_user_id: Number(f.target_user_id), hours: f.hours ? Number(f.hours) : null },
          })}>ثبت اقدام</Button>
      </Stack>
    )
  }

  function RestrictionForm({ mid, act }: { mid: number; act: { mutate: (a: { path: string; body?: Record<string, unknown> }) => void; isPending: boolean } }) {
    const [f, setF] = useState({ user_a_id: '', user_b_id: '', reason: '', days: '7' })
    return (
      <Stack direction="row" spacing={1} flexWrap="wrap" alignItems="center">
        <TextField size="small" sx={{ width: 120 }} label="کاربر اول" value={f.user_a_id}
          onChange={(e) => setF({ ...f, user_a_id: e.target.value.replace(/\D/g, '') })} />
        <TextField size="small" sx={{ width: 120 }} label="کاربر دوم" value={f.user_b_id}
          onChange={(e) => setF({ ...f, user_b_id: e.target.value.replace(/\D/g, '') })} />
        <TextField size="small" sx={{ width: 100 }} label="مدت (روز)" value={f.days}
          onChange={(e) => setF({ ...f, days: e.target.value.replace(/\D/g, '') })} />
        <TextField size="small" sx={{ flex: 1, minWidth: 180 }} label="دلیل (محرمانه)" value={f.reason}
          onChange={(e) => setF({ ...f, reason: e.target.value })} />
        <Button size="small" variant="contained"
          disabled={f.reason.trim().length < 5 || !f.user_a_id || !f.user_b_id}
          onClick={() => act.mutate({
            path: `/markets/${mid}/admin/interaction-restrictions`,
            body: { user_a_id: Number(f.user_a_id), user_b_id: Number(f.user_b_id), reason: f.reason.trim(), days: Number(f.days) },
          })}>ثبت محدودیت</Button>
      </Stack>
    )
  }
}
