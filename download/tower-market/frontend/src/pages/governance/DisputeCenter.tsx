/** مرکز اختلاف — ثبت پرونده در تمام مراحل، رسیدگی، اعتراض و بررسی مرحلهٔ دوم */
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
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { EmptyBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'

const CATEGORIES = [
  { v: 'financial', l: 'مالی (بازپرداخت/مبلغ اشتباه)' },
  { v: 'fulfillment', l: 'انجام سفارش (تأخیر/کسری/عدم تحویل)' },
  { v: 'quality_safety', l: 'کیفیت و ایمنی' },
  { v: 'behavioral', l: 'رفتاری (توهین/فشار/مزاحمت)' },
  { v: 'privacy', l: 'حریم خصوصی (افشای اطلاعات)' },
  { v: 'management', l: 'مدیریتی (جانبداری/تعارض منافع)' },
  { v: 'abuse', l: 'سوءاستفاده (نظر جعلی/سفارش صوری)' },
]
const STATUS_FA: Record<string, string> = {
  submitted: 'ثبت‌شده', triaged: 'دسته‌بندی‌شده', assigned: 'تخصیص‌یافته',
  awaiting_response: 'در انتظار پاسخ طرفین', settlement_proposed: 'پیشنهاد حل‌وفصل',
  decided: 'تصمیم ثبت‌شده', appealed: 'در حال اعتراض', second_review: 'بررسی مرحلهٔ دوم',
  closed: 'بسته‌شده',
}

interface CaseRow { id: number; case_number: string; market_id: number; category: string; status: string; title: string; response_deadline?: string; order_id?: number }
interface CaseDetail { id: number; case_number: string; category: string; priority: string; title: string; status: string; response_deadline?: string; is_complainant: boolean; evidence: { id: number; author_role: string; kind: string; body: string; created_at: string }[]; decisions: { decision: string; rationale: string; policy_basis?: string; refund_rials: number; created_at: string }[]; appeals: { body: string; status: string; review_note?: string }[]; refund_rials: number; outcome_note?: string; can_appeal: boolean }

export default function DisputeCenter() {
  const { activeMarketId, rolesForMarket } = useAuth()
  const mid = activeMarketId
  const qc = useQueryClient()
  const [snack, setSnack] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [openNew, setOpenNew] = useState(false)
  const [selected, setSelected] = useState<number | null>(null)
  const roles = mid ? rolesForMarket(mid) : []
  const isOfficer = roles.some((r) => ['market_admin', 'dispute_resolver', 'auditor'].includes(r))
  const isAuditor = roles.includes('auditor')

  const casesQ = useQuery({
    queryKey: ['dispute-cases', mid],
    queryFn: () => api<{ items: CaseRow[] }>('/me/dispute-cases'),
    enabled: !!mid,
  })
  const detailQ = useQuery({
    queryKey: ['dispute-case', selected],
    queryFn: () => api<CaseDetail>(`/dispute-cases/${selected}`),
    enabled: !!selected,
  })

  const notify = (m: string) => { setSnack(m); setErr(null); qc.invalidateQueries() }
  const fail = (e: unknown) => setErr((e as Error).message)

  const newCase = useMutation({
    mutationFn: (body: Record<string, unknown>) =>
      api(`/markets/${mid}/dispute-cases`, { method: 'POST', body }),
    onSuccess: () => { notify('پرونده ثبت شد'); setOpenNew(false) },
    onError: fail,
  })
  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body: Record<string, unknown> }) =>
      api(path, { method: 'POST', body }),
    onSuccess: () => notify('انجام شد'),
    onError: fail,
  })

  const m = mid ?? 0
  return (
    <PageContainer>
      <PageHeader title="مرکز اختلاف بازار" />
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        هر اختلاف تجاری در تمام مراحل (پیش/حین/پس از تحویل) قابل ثبت است. رسیدگی توسط شخص فاقد تعارض منافع انجام و تصمیم با دلیل و مسیر اعتراض مستند می‌شود.
      </Typography>
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {snack && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSnack(null)}>{snack}</Alert>}
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Button variant="contained" onClick={() => setOpenNew(true)}>ثبت پروندهٔ جدید</Button>
        {isOfficer && (
          <Button variant="outlined" href={`/admin-governance`}>پنل رسیدگی</Button>
        )}
      </Stack>

      {casesQ.isLoading && <LoadingBox />}
      {casesQ.data && casesQ.data.items.length === 0 && (
        <EmptyBox title="پرونده‌ای ثبت نکرده‌اید و طرف هیچ پرونده‌ای نیستید" />
      )}
      <Stack spacing={1.2}>
        {casesQ.data?.items.map((c) => (
          <Card key={c.id} onClick={() => setSelected(c.id)} sx={{ cursor: 'pointer' }}>
            <CardContent sx={{ py: 1.6, '&:last-child': { pb: 1.6 } }}>
              <Stack direction="row" alignItems="center" spacing={1} flexWrap="wrap">
                <Chip size="small" label={c.case_number} />
                <Typography variant="subtitle2" sx={{ flex: 1 }}>{c.title}</Typography>
                <Chip size="small" color={c.status === 'closed' ? 'default' : 'warning'} label={STATUS_FA[c.status] ?? c.status} />
              </Stack>
              <Typography variant="caption" color="text.secondary">
                دسته: {CATEGORIES.find((x) => x.v === c.category)?.l ?? c.category}
                {c.response_deadline ? ` — مهلت پاسخ‌گویی: ${new Date(c.response_deadline).toLocaleString('fa-IR')}` : ''}
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Stack>

      {/* جزئیات پرونده */}
      <Dialog open={!!selected} onClose={() => setSelected(null)} maxWidth="md" fullWidth>
        <DialogTitle>
          {detailQ.data ? `پروندهٔ ${detailQ.data.case_number} — ${detailQ.data.title}` : 'پرونده'}
        </DialogTitle>
        <DialogContent dividers>
          {detailQ.isLoading && <LoadingBox />}
          {detailQ.data && (
            <Stack spacing={2}>
              <Typography variant="caption" color="text.secondary">
                وضعیت: {STATUS_FA[detailQ.data.status]} — مهلت پاسخ‌گویی: {detailQ.data.response_deadline ? new Date(detailQ.data.response_deadline).toLocaleString('fa-IR') : '—'}
              </Typography>
              <Divider />
              <Typography variant="subtitle2">زمان‌بندی و مدارک</Typography>
              {detailQ.data.evidence.map((e) => (
                <Box key={e.id} sx={{ bgcolor: 'action.hover', borderRadius: 2, p: 1.4 }}>
                  <Typography variant="caption" color="text.secondary">
                    {e.author_role === 'complainant' ? 'شاکی' : e.author_role === 'respondent' ? 'پاسخ‌دهنده' : 'رسیدگی‌کننده'}
                    {' — '}{new Date(e.created_at).toLocaleString('fa-IR')}
                  </Typography>
                  <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>{e.body}</Typography>
                </Box>
              ))}
              <EvidenceForm onSubmit={(b, conf) => action.mutate({
                path: `/dispute-cases/${selected}/evidence`,
                body: { body: b, is_confidential: conf },
              })} busy={action.isPending} />

              {detailQ.data.decisions.map((d, i) => (
                <Alert key={i} severity="info">
                  تصمیم: {d.decision} — بازپرداخت: {d.refund_rials.toLocaleString('fa-IR')} ریال
                  <Typography variant="caption" sx={{ display: 'block' }}>{d.rationale}{d.policy_basis ? ` (مبنا: ${d.policy_basis})` : ''}</Typography>
                </Alert>
              ))}
              {detailQ.data.appeals.map((a, i) => (
                <Alert key={i} severity={a.status === 'pending' ? 'warning' : 'success'}>
                  اعتراض: {a.status === 'pending' ? 'در انتظار بررسی ناظر' : a.status === 'upheld' ? 'اعتراض تأیید شد' : 'اعتراض رد شد'}
                  <Typography variant="caption" sx={{ display: 'block' }}>{a.review_note ?? a.body}</Typography>
                </Alert>
              ))}
              {detailQ.data.outcome_note && <Alert severity="success">{detailQ.data.outcome_note}</Alert>}

              {detailQ.data.can_appeal && (
                <AppealForm busy={action.isPending} onSubmit={(b) => action.mutate({
                  path: `/dispute-cases/${selected}/appeal`, body: { body: b },
                })} />
              )}
              {isAuditor && detailQ.data.status === 'appealed' && (
                <AppealReview busy={action.isPending} onSubmit={(uphold, note) => action.mutate({
                  path: `/dispute-cases/${selected}/appeals/1/review`, body: { uphold, review_note: note },
                })} />
              )}
            </Stack>
          )}
        </DialogContent>
        <DialogActions><Button onClick={() => setSelected(null)}>بستن</Button></DialogActions>
      </Dialog>

      {/* ثبت پروندهٔ جدید */}
      <NewCaseDialog open={openNew} onClose={() => setOpenNew(false)} busy={newCase.isPending}
        onSubmit={(body) => newCase.mutate(body)} />
    </PageContainer>
  )

  function EvidenceForm({ onSubmit, busy }: { onSubmit: (b: string, conf: boolean) => void; busy: boolean }) {
    const [body, setBody] = useState('')
    const [conf, setConf] = useState(false)
    return (
      <Stack spacing={1}>
        <Typography variant="subtitle2">ثبت توضیح/مدرک</Typography>
        <TextField size="small" multiline minRows={2} value={body} onChange={(e) => setBody(e.target.value)}
          label="متن (فقط مربوط به این پرونده)" />
        <Stack direction="row" spacing={1} alignItems="center">
          <Chip size="small" clickable color={conf ? 'primary' : 'default'} label="محرمانه (فایل/اطلاعات حساس)"
            onClick={() => setConf(!conf)} />
          <Button size="small" variant="contained"
            disabled={body.trim().length < 3} onClick={() => { onSubmit(body.trim(), conf); setBody('') }}>
            ثبت
          </Button>
        </Stack>
      </Stack>
    )
  }

  function AppealForm({ onSubmit, busy }: { onSubmit: (b: string) => void; busy: boolean }) {
    const [b, setB] = useState('')
    return (
      <Stack spacing={1}>
        <Typography variant="subtitle2">اعتراض به تصمیم (مرحلهٔ دوم توسط ناظر مستقل بررسی می‌شود)</Typography>
        <TextField size="small" multiline minRows={2} value={b} onChange={(e) => setB(e.target.value)} />
        <Button size="small" variant="contained" disabled={b.trim().length < 10}
          onClick={() => { onSubmit(b.trim()); setB('') }}>ثبت اعتراض</Button>
      </Stack>
    )
  }

  function AppealReview({ onSubmit, busy }: { onSubmit: (uphold: boolean, note: string) => void; busy: boolean }) {
    const [note, setNote] = useState('')
    return (
      <Stack spacing={1}>
        <Typography variant="subtitle2">بررسی اعتراض (ناظر مستقل)</Typography>
        <TextField size="small" multiline minRows={2} value={note} onChange={(e) => setNote(e.target.value)}
          label="نظر نهایی بررسی" />
        <Stack direction="row" spacing={1}>
          <Button size="small" variant="contained" color="success"
            disabled={note.trim().length < 5} onClick={() => onSubmit(true, note)}>پذیرش اعتراض</Button>
          <Button size="small" variant="contained" color="error"
            disabled={note.trim().length < 5} onClick={() => onSubmit(false, note)}>رد اعتراض</Button>
        </Stack>
      </Stack>
    )
  }
}

function NewCaseDialog({ open, onClose, onSubmit, busy }: {
  open: boolean; onClose: () => void; onSubmit: (b: Record<string, unknown>) => void; busy: boolean
}) {
  const [category, setCategory] = useState('fulfillment')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [orderId, setOrderId] = useState('')
  const [priority, setPriority] = useState('normal')
  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>ثبت پروندهٔ اختلاف</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={1.6} sx={{ mt: 0.5 }}>
          <TextField select size="small" label="دستهٔ پرونده" value={category}
            onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map((c) => <MenuItem key={c.v} value={c.v}>{c.l}</MenuItem>)}
          </TextField>
          <TextField select size="small" label="فوریت" value={priority}
            onChange={(e) => setPriority(e.target.value)}>
            {['low', 'normal', 'high', 'urgent'].map((p) => <MenuItem key={p} value={p}>{
              { low: 'کم', normal: 'معمولی', high: 'بالا', urgent: 'فوری' }[p]}</MenuItem>)}
          </TextField>
          <TextField size="small" label="عنوان" value={title} onChange={(e) => setTitle(e.target.value)} />
          <TextField size="small" label="شمارهٔ سفارش (اختیاری)" value={orderId}
            onChange={(e) => setOrderId(e.target.value.replace(/\D/g, ''))} />
          <TextField size="small" multiline minRows={3} label="شرح" value={description}
            onChange={(e) => setDescription(e.target.value)} />
          <Typography variant="caption" color="text.secondary">
            گزارش رفتاری، حریم خصوصی و سوءاستفاده بدون سفارش هم قابل ثبت است. توهین، تهدید و افشای اطلاعات شخصی طبق منشور ممنوع است.
          </Typography>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>انصراف</Button>
        <Button variant="contained" disabled={title.trim().length < 3}
          onClick={() => onSubmit({
            category, title: title.trim(), description: description.trim() || null,
            order_id: orderId ? Number(orderId) : null, priority,
          })}>ثبت پرونده</Button>
      </DialogActions>
    </Dialog>
  )
}
