/** پنل مدیریت رشد و مشارکت — نظرسنجی‌ها، اعتراض‌های امتیاز، درخواست‌های ارتقا، انتصاب توان و تأیید آموزش (v1.9) */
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
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { EmptyBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'

interface SurveyRow { id: number; title: string; status: string; kind_label: string; confidentiality_label: string; ends_at: string | null; question_count: number }
interface Appeal { id: number; user_id: number; body: string; status: string; snapshot_id: number | null; event_id: number | null; resolution_note: string | null }
interface AppRow { id: number; user_id: number; current_level: string; target_level: string; status: string; criteria_check: { all_pass?: boolean } | null; decision_note: string | null }
interface Grant { id: number; user_id: number; capability: string; appointment_ref: string; reason: string; is_active: boolean; expires_at: string | null }
interface TextRow { response_id: number; text: string; note?: string }

type ActVars = { path: string; method?: string; body?: unknown }
type ActMutation = ReturnType<typeof useMutation<unknown, Error, ActVars>>

const LEVEL_FA: Record<string, string> = {
  trial: 'آزمایشی', verified: 'تأییدشده', experienced: 'باتجربه',
  welfare_partner: 'همکار رفاهی', selected_partner: 'شریک منتخب',
}
const CAP_FA: Record<string, string> = {
  withdrawal: 'برداشت وجه', settlement_approval: 'تأیید تسویه', arbitration: 'داوری',
  private_data_access: 'اطلاعات خصوصی', supplier_selection: 'انتخاب تأمین‌کننده',
  rules_change: 'تغییر قوانین', score_adjustment: 'اصلاح امتیاز',
}
const FOLLOWUP_FA: Record<string, string> = {
  under_review: 'در حال بررسی', accepted: 'پذیرفته‌شده', pilot: 'اجرای آزمایشی',
  implemented: 'اجراشده', rejected: 'ردشده با دلیل', stopped: 'متوقف‌شده',
}

export default function AdminGrowthPage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [tab, setTab] = useState(0)
  const [err, setErr] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [createOpen, setCreateOpen] = useState(false)
  const [grantOpen, setGrantOpen] = useState(false)

  const surveysQ = useQuery({ queryKey: ['admin-surveys', mid], queryFn: () => api<{ items: SurveyRow[] }>(`/markets/${mid}/surveys`), enabled: !!mid })
  const appealsQ = useQuery({ queryKey: ['admin-appeals', mid], queryFn: () => api<{ items: Appeal[] }>(`/markets/${mid}/admin/reputation/appeals`), enabled: !!mid })
  const appsQ = useQuery({ queryKey: ['admin-promotions', mid], queryFn: () => api<{ items: AppRow[] }>(`/markets/${mid}/admin/progression/applications`), enabled: !!mid })
  const grantsQ = useQuery({ queryKey: ['admin-grants', mid], queryFn: () => api<{ items: Grant[] }>(`/markets/${mid}/admin/progression/capabilities`), enabled: !!mid })

  const act = useMutation({
    mutationFn: ({ path, method = 'POST', body }: { path: string; method?: string; body?: unknown }) =>
      api(path, { method, body }),
    onSuccess: (_d, vars) => {
      setOk('انجام شد ✓'); setErr(null)
      for (const k of ['admin-surveys', 'admin-appeals', 'admin-promotions', 'admin-grants', 'surveys', 'survey', 'reputation', 'progression']) {
        qc.invalidateQueries({ queryKey: [k, mid] })
      }
      if (vars.path.includes('survey')) qc.invalidateQueries({ queryKey: ['survey', mid] })
    },
    onError: (e) => setErr((e as Error).message),
  })

  if (!mid) return <PageContainer><PageHeader title="رشد و مشارکت" /><LoadingBox /></PageContainer>

  return (
    <PageContainer>
      <PageHeader title="مدیریت رشد و مشارکت"
        subtitle="نتیجهٔ نظرسنجی مشورتی الزام‌آور نیست؛ توان پرریسک فقط با انتصاب رسمی داده می‌شود و همهٔ تصمیم‌ها مستند هستند."
        action={<Stack direction="row" spacing={1}>
          <Button variant="contained" onClick={() => setCreateOpen(true)}>نظرسنجی جدید</Button>
          <Button variant="outlined" onClick={() => setGrantOpen(true)}>انتصاب توان پرریسک</Button>
        </Stack>} />
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setOk(null)}>{ok}</Alert>}

      <Tabs value={tab} onChange={(_e, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="نظرسنجی‌ها" /><Tab label="اعتراض امتیاز" />
        <Tab label="درخواست ارتقا" /><Tab label="انتصاب‌ها و آموزش" />
      </Tabs>

      {tab === 0 && (
        <Stack spacing={1.6}>
          {(surveysQ.data?.items ?? []).map((s) => (
            <Card key={s.id}><CardContent>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ flexWrap: 'wrap' }}>
                <Chip size="small" color={s.status === 'open' ? 'success' : 'default'} label={s.status === 'open' ? 'باز' : s.status === 'published' ? 'منتشرشده' : s.status === 'closed' ? 'بسته' : 'پیش‌نویس'} />
                <Typography variant="subtitle2" fontWeight={800} sx={{ flex: 1 }}>{s.title}</Typography>
              </Stack>
              <Stack direction="row" spacing={1} sx={{ mt: 1.2, flexWrap: 'wrap' }}>
                {s.status === 'draft' && (
                  <Button size="small" variant="contained" disabled={act.isPending}
                    onClick={() => act.mutate({ path: `/markets/${mid}/surveys/${s.id}/open?hours=168` })}>
                    باز کردن + تثبیت واجدان
                  </Button>
                )}
                {s.status === 'open' && (
                  <Button size="small" variant="outlined" disabled={act.isPending}
                    onClick={() => act.mutate({ path: `/markets/${mid}/surveys/${s.id}/close` })}>
                    بستن رأی‌گیری
                  </Button>
                )}
                {(s.status === 'open' || s.status === 'closed') && (
                  <Button size="small" variant="outlined" disabled={act.isPending}
                    onClick={() => act.mutate({ path: `/markets/${mid}/surveys/${s.id}/publish-results?approve_texts=true` })}>
                    انتشار نتیجه
                  </Button>
                )}
              </Stack>
              <FollowupEditor mid={mid} sid={s.id} onAct={act} />
            </CardContent></Card>
          ))}
          {(surveysQ.data?.items ?? []).length === 0 && <EmptyBox title="نظرسنجی‌ای ثبت نشده است" />}
        </Stack>
      )}

      {tab === 1 && (
        <Stack spacing={1.6}>
          {(appealsQ.data?.items ?? []).map((a) => (
            <Card key={a.id}><CardContent>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.6 }}>
                <Chip size="small" label={a.status === 'open' ? 'باز' : a.status === 'accepted' ? 'پذیرفته‌شده' : 'ردشده'}
                  color={a.status === 'accepted' ? 'success' : a.status === 'rejected' ? 'error' : 'warning'} />
                <Typography variant="caption" color="text.secondary">کاربر #{a.user_id.toLocaleString('fa-IR')}</Typography>
              </Stack>
              <Typography variant="body2" sx={{ mb: 1 }}>{a.body}</Typography>
              {a.status === 'open' && <AppealDecider mid={mid} a={a} onAct={act} />}
              {a.resolution_note && <Typography variant="caption" color="text.secondary">نتیجه: {a.resolution_note}</Typography>}
            </CardContent></Card>
          ))}
          {(appealsQ.data?.items ?? []).length === 0 && <EmptyBox title="اعتراضی در نوبت رسیدگی نیست" />}
        </Stack>
      )}

      {tab === 2 && (
        <Stack spacing={1.6}>
          {(appsQ.data?.items ?? []).map((a) => (
            <Card key={a.id}><CardContent>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ flexWrap: 'wrap', mb: 0.6 }}>
                <Chip size="small" label={`کاربر #${a.user_id.toLocaleString('fa-IR')}`} />
                <Typography variant="body2">
                  {LEVEL_FA[a.current_level] ?? a.current_level} → <b>{LEVEL_FA[a.target_level] ?? a.target_level}</b>
                </Typography>
                {a.criteria_check?.all_pass && <Chip size="small" color="success" label="شروط کامل" />}
                <Chip size="small" label={a.status === 'submitted' ? 'ثبت‌شده' : a.status === 'approved' ? 'تأییدشده' : a.status === 'rejected' ? 'ردشده' : a.status === 'in_review' ? 'در بررسی' : 'منصوب'} />
              </Stack>
              {a.status === 'submitted' && (
                <ReviewDecider mid={mid} a={a} onAct={act} />
              )}
              {a.decision_note && <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>دلیل: {a.decision_note}</Typography>}
            </CardContent></Card>
          ))}
          {(appsQ.data?.items ?? []).length === 0 && <EmptyBox title="درخواست ارتقایی ثبت نشده است" />}
        </Stack>
      )}

      {tab === 3 && (
        <Stack spacing={1.6}>
          <Card><CardContent>
            <Typography variant="subtitle2" fontWeight={800} sx={{ mb: 1 }}>انتصاب‌های توان پرریسک</Typography>
            {(grantsQ.data?.items ?? []).map((g) => (
              <Stack key={g.id} direction="row" spacing={1} alignItems="center" sx={{ py: 0.6, flexWrap: 'wrap' }}>
                <Chip size="small" color={g.is_active ? 'success' : 'default'} label={CAP_FA[g.capability] ?? g.capability} />
                <Typography variant="body2">کاربر #{g.user_id.toLocaleString('fa-IR')}</Typography>
                <Typography variant="caption" color="text.secondary" sx={{ flex: 1 }}>{g.appointment_ref}</Typography>
                {g.is_active && (
                  <Button size="small" color="error" variant="text" disabled={act.isPending}
                    onClick={() => act.mutate({ path: `/markets/${mid}/admin/progression/capabilities/${g.id}/revoke`, body: { note: 'لغو با تصمیم مدیریت — ثبت در ممیزی' } })}>
                    لغو انتصاب
                  </Button>
                )}
              </Stack>
            ))}
            {(grantsQ.data?.items ?? []).length === 0 && <Typography variant="body2" color="text.secondary">انتصابی ثبت نشده است.</Typography>}
            <TrainingVerifier mid={mid} onAct={act} />
          </CardContent></Card>
        </Stack>
      )}

      {/* ساخت نظرسنجی */}
      <CreateSurveyDialog mid={mid} open={createOpen} onClose={() => setCreateOpen(false)} onAct={act} />
      <GrantDialog mid={mid} open={grantOpen} onClose={() => setGrantOpen(false)} onAct={act} />
    </PageContainer>
  )
}

function FollowupEditor({ mid, sid, onAct }: { mid: number; sid: number; onAct: ActMutation }) {
  const [status, setStatus] = useState('under_review')
  const [summary, setSummary] = useState('')
  const [budget, setBudget] = useState('')
  const [timeline, setTimeline] = useState('')
  const followQ = useQuery({
    queryKey: ['followup', mid, sid],
    queryFn: () => api<{ status: string | null; summary?: string }>(`/markets/${mid}/surveys/${sid}/followup`),
  })
  if (followQ.isLoading) return null
  return (
    <Box sx={{ mt: 1.4, p: 1.4, borderRadius: 2, bgcolor: 'action.hover' }}>
      <Typography variant="caption" fontWeight={700}>اقدام پس از نظرسنجی (الزامی — بستن حلقهٔ مشارکت):</Typography>
      <Stack direction="row" spacing={1} sx={{ mt: 0.8, flexWrap: 'wrap' }}>
        <TextField select size="small" label="وضعیت" value={status} onChange={(e) => setStatus(e.target.value)} sx={{ minWidth: 150 }}>
          {Object.entries(FOLLOWUP_FA).map(([k, v]) => <MenuItem key={k} value={k}>{v}</MenuItem>)}
        </TextField>
        <TextField size="small" label="خلاصهٔ تصمیم" value={summary} onChange={(e) => setSummary(e.target.value)} sx={{ minWidth: 260 }} />
        <TextField size="small" label="بودجه (اختیاری)" value={budget} onChange={(e) => setBudget(e.target.value)} />
        <TextField size="small" label="زمان‌بندی (اختیاری)" value={timeline} onChange={(e) => setTimeline(e.target.value)} />
        <Button size="small" variant="contained" disabled={summary.trim().length < 10 || onAct.isPending}
          onClick={() => onAct.mutate({ path: `/markets/${mid}/surveys/${sid}/followup`, method: 'PUT', body: { status, summary, budget_note: budget || null, timeline_note: timeline || null } })}>
          ثبت اقدام
        </Button>
      </Stack>
      {followQ.data?.status && (
        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.6 }}>
          ثبت‌شده: {FOLLOWUP_FA[followQ.data.status] ?? followQ.data.status}{followQ.data.summary ? ` — ${followQ.data.summary}` : ''}
        </Typography>
      )}
    </Box>
  )
}

function AppealDecider({ mid, a, onAct }: { mid: number; a: Appeal; onAct: ActMutation }) {
  const [note, setNote] = useState('')
  const [events, setEvents] = useState(a.event_id ? String(a.event_id) : '')
  return (
    <Stack direction="row" spacing={1} sx={{ mt: 1, flexWrap: 'wrap' }}>
      <TextField size="small" label="نتیجهٔ رسیدگی" value={note} onChange={(e) => setNote(e.target.value)} sx={{ minWidth: 240 }} />
      <TextField size="small" label="شناسهٔ رویداد مستثنا (اختیاری)" value={events} onChange={(e) => setEvents(e.target.value)} />
      <Button size="small" variant="contained" color="success" disabled={note.trim().length < 5 || onAct.isPending}
        onClick={() => onAct.mutate({ path: `/markets/${mid}/admin/reputation/appeals/${a.id}/decision`, body: { decision: 'accepted', note, exclude_event_ids: events ? [Number(events)] : null } })}>
        پذیرش + بازمحاسبه
      </Button>
      <Button size="small" variant="outlined" color="error" disabled={note.trim().length < 5 || onAct.isPending}
        onClick={() => onAct.mutate({ path: `/markets/${mid}/admin/reputation/appeals/${a.id}/decision`, body: { decision: 'rejected', note } })}>
        رد با دلیل
      </Button>
    </Stack>
  )
}

function ReviewDecider({ mid, a, onAct }: { mid: number; a: AppRow; onAct: ActMutation }) {
  const [note, setNote] = useState('')
  return (
    <Stack direction="row" spacing={1} sx={{ mt: 1, flexWrap: 'wrap' }}>
      <TextField size="small" label="یادداشت رسیدگی‌کننده" value={note} onChange={(e) => setNote(e.target.value)} sx={{ minWidth: 240 }} />
      <Button size="small" variant="contained" color="success" disabled={note.trim().length < 5 || onAct.isPending}
        onClick={() => onAct.mutate({ path: `/markets/${mid}/admin/progression/applications/${a.id}/review`, body: { decision: 'approve', note } })}>
        تأیید ارتقا
      </Button>
      <Button size="small" variant="outlined" color="error" disabled={note.trim().length < 5 || onAct.isPending}
        onClick={() => onAct.mutate({ path: `/markets/${mid}/admin/progression/applications/${a.id}/review`, body: { decision: 'reject', note } })}>
        رد با دلیل
      </Button>
    </Stack>
  )
}

function TrainingVerifier({ mid, onAct }: { mid: number; onAct: ActMutation }) {
  const [userId, setUserId] = useState('')
  const [course, setCourse] = useState('responsible_selling')
  return (
    <Box sx={{ mt: 2, pt: 2, borderTop: '1px solid', borderColor: 'divider' }}>
      <Typography variant="caption" fontWeight={700}>تأیید تکمیل دورهٔ عضو (برای شمردن در شرایط ارتقا):</Typography>
      <Stack direction="row" spacing={1} sx={{ mt: 0.8, flexWrap: 'wrap' }}>
        <TextField size="small" label="شناسهٔ کاربر" value={userId} onChange={(e) => setUserId(e.target.value)} sx={{ width: 130 }} />
        <TextField select size="small" label="دوره" value={course} onChange={(e) => setCourse(e.target.value)} sx={{ minWidth: 200 }}>
          <MenuItem value="responsible_selling">فروش مسئولانه</MenuItem>
          <MenuItem value="delivery_packaging">تحویل و بسته‌بندی</MenuItem>
          <MenuItem value="privacy_protection">حفظ حریم خصوصی</MenuItem>
          <MenuItem value="low_tension_comm">ارتباط کم‌تنش</MenuItem>
          <MenuItem value="campaign_accounting">حساب‌وکتاب کمپین</MenuItem>
        </TextField>
        <Button size="small" variant="contained" disabled={!userId || onAct.isPending}
          onClick={() => onAct.mutate({ path: `/markets/${mid}/admin/progression/training/verify`, body: { user_id: Number(userId), course_key: course } })}>
          تأیید دوره
        </Button>
      </Stack>
    </Box>
  )
}

function CreateSurveyDialog({ mid, open, onClose, onAct }: {
  mid: number; open: boolean; onClose: () => void; onAct: ActMutation
}) {
  const [kind, setKind] = useState('consultative')
  const [title, setTitle] = useState('')
  const [purpose, setPurpose] = useState('')
  const [description, setDescription] = useState('')
  const [conf, setConf] = useState('identified')
  const [qtype, setQtype] = useState('single_choice')
  const [prompt, setPrompt] = useState('')
  const [optionsRaw, setOptionsRaw] = useState('گزینهٔ اول\nگزینهٔ دوم')
  const [unitBased, setUnitBased] = useState(false)
  const [quorum, setQuorum] = useState('')

  const submit = () => {
    const opts = optionsRaw.split('\n').map((l) => l.trim()).filter(Boolean)
      .map((l, i) => ({ key: `o${i + 1}`, label: l }))
    const questions = [{ qtype, prompt, options: qtype === 'text' ? null : opts, allow_no_opinion: true, is_required: true }]
    onAct.mutate({
      path: `/markets/${mid}/surveys`,
      body: {
        kind, title, purpose, description, confidentiality: conf,
        unit_based: kind === 'formal_vote' ? true : unitBased,
        allow_edit_until_end: true, live_results: false,
        quorum_percent: quorum ? Number(quorum) : null,
        questions,
      },
    })
    onClose()
  }
  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>نظرسنجی جدید (تک‌سؤالی — پس از ساخت قابل باز کردن است)</DialogTitle>
      <DialogContent>
        <Stack spacing={1.4} sx={{ mt: 0.5 }}>
          <TextField select label="نوع مشارکت" value={kind} onChange={(e) => setKind(e.target.value)}>
            <MenuItem value="consultative">مشورتی — نتیجه الزام‌آور نیست</MenuItem>
            <MenuItem value="prioritization">اولویت‌بندی</MenuItem>
            <MenuItem value="interest_declaration">اعلام علاقه‌مندی</MenuItem>
            <MenuItem value="formal_vote">رأی‌گیری رسمی (واحد‌محور)</MenuItem>
          </TextField>
          <TextField label="عنوان" value={title} onChange={(e) => setTitle(e.target.value)} />
          <TextField label="هدف (بدون جهت‌گیری)" value={purpose} onChange={(e) => setPurpose(e.target.value)} />
          <TextField label="توضیح بی‌طرفانه برای اعضا" multiline minRows={2} value={description} onChange={(e) => setDescription(e.target.value)} />
          <TextField select label="محرمانگی" value={conf} onChange={(e) => setConf(e.target.value)}>
            <MenuItem value="identified">پاسخ مشخص</MenuItem>
            <MenuItem value="confidential">محرمانه (فقط اشخاص مجاز)</MenuItem>
            <MenuItem value="anonymous">ناشناس</MenuItem>
          </TextField>
          <TextField select label="نوع سؤال" value={qtype} onChange={(e) => setQtype(e.target.value)}>
            <MenuItem value="single_choice">تک‌انتخابی</MenuItem>
            <MenuItem value="multi_choice">چندانتخابی</MenuItem>
            <MenuItem value="ranking">رتبه‌بندی</MenuItem>
            <MenuItem value="text">متن</MenuItem>
          </TextField>
          <TextField label="متن سؤال" value={prompt} onChange={(e) => setPrompt(e.target.value)} />
          {qtype !== 'text' && (
            <TextField label="گزینه‌ها (هر خط یکی)" multiline minRows={2} value={optionsRaw} onChange={(e) => setOptionsRaw(e.target.value)} />
          )}
          {kind === 'formal_vote' && (
            <TextField label="حد نصاب درصدی" value={quorum} onChange={(e) => setQuorum(e.target.value)} placeholder="مثلاً ۵۰" />
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>انصراف</Button>
        <Button variant="contained" disabled={!title || !purpose || !description || !prompt || onAct.isPending} onClick={submit}>
          ثبت پیش‌نویس
        </Button>
      </DialogActions>
    </Dialog>
  )
}

function GrantDialog({ mid, open, onClose, onAct }: {
  mid: number; open: boolean; onClose: () => void; onAct: ActMutation
}) {
  const [userId, setUserId] = useState('')
  const [capability, setCapability] = useState('settlement_approval')
  const [ref, setRef] = useState('')
  const [reason, setReason] = useState('')
  const [days, setDays] = useState('')
  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>انتصاب رسمی توان پرریسک</DialogTitle>
      <DialogContent>
        <Alert severity="warning" sx={{ mb: 1.4 }}>
          این مجوزها هرگز با امتیاز فعال نمی‌شوند؛ مرجع انتصاب رسمی (مصوبه/انتخابات) الزامی است و در ممیزی ثبت می‌شود.
        </Alert>
        <Stack spacing={1.4}>
          <TextField label="شناسهٔ کاربر" value={userId} onChange={(e) => setUserId(e.target.value)} />
          <TextField select label="توان" value={capability} onChange={(e) => setCapability(e.target.value)}>
            {Object.entries(CAP_FA).map(([k, v]) => <MenuItem key={k} value={k}>{v}</MenuItem>)}
          </TextField>
          <TextField label="مرجع انتصاب رسمی" value={ref} onChange={(e) => setRef(e.target.value)} placeholder="مثلاً مصوبهٔ شورای برج ۱۴۰۴-۰۹" />
          <TextField label="دلیل" value={reason} onChange={(e) => setReason(e.target.value)} />
          <TextField label="مدت (روز — خالی = بدون انقضا)" value={days} onChange={(e) => setDays(e.target.value)} />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>انصراف</Button>
        <Button variant="contained" disabled={!userId || !ref || reason.trim().length < 10 || onAct.isPending}
          onClick={() => { onAct.mutate({ path: `/markets/${mid}/admin/progression/capabilities`, body: { user_id: Number(userId), capability, appointment_ref: ref, reason, days: days ? Number(days) : null } }); onClose() }}>
          ثبت انتصاب
        </Button>
      </DialogActions>
    </Dialog>
  )
}
