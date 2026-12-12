/** نظرسنجی و مشارکت جمعی — چهار نوع مشارکت، رأی با ضد مضاعف، نتیجهٔ محافظت‌شده و اقدام پس از نظرسنجی (v1.9) */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Checkbox from '@mui/material/Checkbox'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import FormControlLabel from '@mui/material/FormControlLabel'
import LinearProgress from '@mui/material/LinearProgress'
import Radio from '@mui/material/Radio'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { EmptyBox, FaDate, LoadingBox, PageContainer, PageHeader } from '../../components/common'

interface Question {
  id: number; position: number; qtype: string; prompt: string
  options: { key: string; label: string }[] | null
  allow_no_opinion: boolean; is_required: boolean
}
interface SurveyRow {
  id: number; kind: string; kind_label: string; title: string; purpose: string; description: string
  status: string; confidentiality: string; confidentiality_label: string; unit_based: boolean
  allow_edit_until_end: boolean; quorum_percent: number | null
  starts_at: string | null; ends_at: string | null; results_published_at: string | null
  question_count: number
}
interface Results {
  eligible?: number; participants?: number; participation_percent?: number | null
  quorum_percent?: number | null; quorum_reached?: boolean
  results_hidden?: boolean; hidden_note?: string
  small_group_suppressed?: boolean; small_group_note?: string
  min_group_size?: number
  questions?: {
    question_id: number; prompt: string; qtype: string; respondents: number
    no_opinion_count: number; suppressed?: boolean
    options?: { key: string; label: string; count: number; percent: number }[]
    ranking?: { key: string; label: string; avg_rank: number | null }[]
    published_texts?: string[]; texts_pending_review?: number
  }[]
  trend?: Record<string, number>
  units_voted?: number | null; total_units?: number | null
}
interface Followup {
  status: string | null; status_label?: string; summary?: string
  limitation_note?: string; budget_note?: string; timeline_note?: string; report?: string
  note?: string
  /* مسیر زمانی «پیشنهاد تا اقدام» — بدون شناسایی رأی‌دهنده (v1.15) */
  history?: { at: string; status: string; summary: string }[]
  updated_at?: string | null
}
interface SurveyDetail extends SurveyRow {
  questions: Question[]
  my_ballot: { ballot_id: number; answers: { question_id: number; answer: Record<string, unknown>; no_opinion: boolean }[] } | null
  results: Results
  followup?: Followup
  kinds_note: string
}
type Answer = { question_id: number; answer: Record<string, unknown>; no_opinion?: boolean }

const STATUS_FA: Record<string, string> = { draft: 'پیش‌نویس', open: 'در حال رأی‌گیری', closed: 'پایان‌یافته', published: 'نتیجه منتشر شد' }
const FOLLOWUP_FA: Record<string, string> = {
  under_review: 'در حال بررسی', accepted: 'پذیرفته‌شده', pilot: 'اجرای آزمایشی',
  implemented: 'اجراشده', rejected: 'ردشده با دلیل', stopped: 'متوقف‌شده با دلیل',
}
const TOKEN_KEY = 'tower_survey_tokens'

function loadTokens(): Record<string, string> {
  try { return JSON.parse(localStorage.getItem(TOKEN_KEY) ?? '{}') as Record<string, string> } catch { return {} }
}
function saveToken(sid: number, token: string | null) {
  if (!token) return
  const t = loadTokens(); t[String(sid)] = token
  localStorage.setItem(TOKEN_KEY, JSON.stringify(t))
}

export default function SurveysPage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [openId, setOpenId] = useState<number | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)

  const listQ = useQuery({
    queryKey: ['surveys', mid],
    queryFn: () => api<{ items: SurveyRow[] }>(`/markets/${mid}/surveys`),
    enabled: !!mid,
  })
  const detailQ = useQuery({
    queryKey: ['survey', mid, openId],
    queryFn: () => {
      const tok = loadTokens()[String(openId)]
      return api<SurveyDetail>(`/markets/${mid}/surveys/${openId}${tok ? `?voter_token=${encodeURIComponent(tok)}` : ''}`)
    },
    enabled: !!mid && !!openId,
  })

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ['surveys', mid] })
    qc.invalidateQueries({ queryKey: ['survey', mid, openId] })
    qc.invalidateQueries({ queryKey: ['reputation', mid] })
  }

  const vote = useMutation({
    mutationFn: ({ sid, answers, token, isEdit }: { sid: number; answers: Answer[]; token?: string | null; isEdit?: boolean }) =>
      api<{ voter_token: string | null; edit_allowed: boolean }>(
        `/markets/${mid}/surveys/${sid}/vote`,
        { method: isEdit ? 'PUT' : 'POST', body: { answers, voter_token: token ?? null } }),
    onSuccess: (res, vars) => {
      saveToken(vars.sid, res.voter_token)
      setOk(vars.isEdit ? 'پاسخ شما به‌روزرسانی شد.' : 'رأی شما ثبت شد؛ مشارکت شما سابقهٔ مثبت دارد اما رأی‌های همه هم‌وزن است.')
      setErr(null); invalidate()
    },
    onError: (e) => setErr((e as Error).message),
  })

  if (!mid) return <PageContainer><PageHeader title="نظرسنجی‌ها" /><LoadingBox /></PageContainer>

  return (
    <PageContainer>
      <PageHeader title="نظرسنجی و مشارکت جمعی"
        subtitle="مشارکت داوطلبانه است؛ عدم مشارکت هیچ امتیاز منفی ندارد و حق رأی همهٔ اعضا برابر است." />
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setOk(null)}>{ok}</Alert>}

      {listQ.isLoading && <LoadingBox />}
      {(listQ.data?.items ?? []).length === 0 && !listQ.isLoading && (
        <EmptyBox title="هنوز نظرسنجی فعالی وجود ندارد" hint="مدیریت برج می‌تواند از پنل مدیریت، نظرسنجی جدید باز کند." />
      )}
      <Stack spacing={1.8}>
        {(listQ.data?.items ?? []).map((s) => (
          <Card key={s.id} onClick={() => setOpenId(s.id)} sx={{ cursor: 'pointer', '&:hover': { bgcolor: 'action.hover' } }}>
            <CardContent>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ flexWrap: 'wrap', mb: 0.6 }}>
                <Chip size="small" color={s.status === 'open' ? 'success' : 'default'} label={STATUS_FA[s.status] ?? s.status} />
                <Chip size="small" variant="outlined" label={s.kind_label} />
                <Chip size="small" label={s.confidentiality_label} />
                {s.unit_based && <Chip size="small" label="واحد‌محور" />}
              </Stack>
              <Typography variant="subtitle1" fontWeight={800}>{s.title}</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.4 }}>
                {s.purpose} — {s.question_count.toLocaleString('fa-IR')} سؤال
                {s.ends_at ? ` — مهلت: ${s.ends_at.slice(0, 16).replace('T', ' ')}` : ''}
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Stack>

      <Dialog open={!!openId} onClose={() => setOpenId(null)} fullWidth maxWidth="md">
        <DialogTitle>
          {detailQ.data?.title}
          {detailQ.data && (
            <Stack direction="row" spacing={1} sx={{ mt: 1, flexWrap: 'wrap' }}>
              <Chip size="small" label={detailQ.data.kind_label} variant="outlined" />
              <Chip size="small" label={detailQ.data.confidentiality_label} />
            </Stack>
          )}
        </DialogTitle>
        <DialogContent dividers>
          {detailQ.isLoading && <LoadingBox />}
          {detailQ.data && <SurveyDetailBody detail={detailQ.data} vote={vote} onErr={setErr} />}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenId(null)}>بستن</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}

function SurveyDetailBody({ detail, vote, onErr }: {
  detail: SurveyDetail
  vote: ReturnType<typeof useMutation<{ voter_token: string | null; edit_allowed: boolean }, Error, { sid: number; answers: Answer[]; token?: string | null; isEdit?: boolean }>>
  onErr: (m: string | null) => void
}) {
  const initial: Record<number, Answer> = {}
  if (detail.my_ballot) {
    for (const a of detail.my_ballot.answers) initial[a.question_id] = a
  }
  const [answers, setAnswers] = useState<Record<number, Answer>>(initial)
  const [textDraft, setTextDraft] = useState<Record<number, string>>(() => {
    const d: Record<number, string> = {}
    if (detail.my_ballot) {
      for (const a of detail.my_ballot.answers) {
        const t = (a.answer as { text?: string }).text
        if (typeof t === 'string') d[a.question_id] = t
      }
    }
    return d
  })
  const s = detail

  const setAnswer = (q: Question, a: Answer) => setAnswers((prev) => ({ ...prev, [q.id]: a }))
  const canVote = s.status === 'open' && !vote.isPending
  const hasBallot = !!s.my_ballot
  const canEdit = s.status === 'open' && s.allow_edit_until_end

  const buildAnswers = () => Object.values(answers).map((a) => {
    const q = s.questions.find((x) => x.id === a.question_id)
    if (q?.qtype === 'text' && !a.no_opinion) {
      return { question_id: q.id, answer: { text: textDraft[q.id] ?? '' }, no_opinion: false }
    }
    return a
  })

  return (
    <>
      <Alert severity="info" icon={false} sx={{ mb: 2 }}>
        <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>{s.description}</Typography>
        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>{s.kinds_note}</Typography>
      </Alert>
      {hasBallot && (
        <Alert severity="success" sx={{ mb: 2 }}>
          رأی شما ثبت شده است{s.allow_edit_until_end && s.status === 'open' ? ' — تا پایان مهلت قابل ویرایش است.' : '.'}
        </Alert>
      )}

      <Stack spacing={2.2}>
        {s.questions.map((q) => (
          <Box key={q.id} sx={{ p: 1.6, borderRadius: 2, border: '1px solid', borderColor: 'divider' }}>
            <Typography variant="body1" fontWeight={700} sx={{ mb: 1 }}>
              {q.prompt}
              {!q.is_required && <Typography component="span" variant="caption" color="text.secondary"> (اختیاری)</Typography>}
            </Typography>
            {q.qtype === 'single_choice' && (q.options ?? []).map((o) => (
              <FormControlLabel key={o.key} sx={{ display: 'flex' }} control={
                <Radio checked={(answers[q.id]?.answer as { choice?: string })?.choice === o.key}
                  disabled={!canVote}
                  onChange={() => setAnswer(q, { question_id: q.id, answer: { choice: o.key } })} />}
                label={o.label} />
            ))}
            {q.qtype === 'multi_choice' && (q.options ?? []).map((o) => {
              const chosen = (answers[q.id]?.answer as { choices?: string[] })?.choices ?? []
              return (
                <FormControlLabel key={o.key} sx={{ display: 'flex' }} control={
                  <Checkbox checked={chosen.includes(o.key)} disabled={!canVote}
                    onChange={(e) => {
                      const next = e.target.checked ? [...chosen, o.key] : chosen.filter((k) => k !== o.key)
                      setAnswer(q, { question_id: q.id, answer: { choices: next } })
                    }} />}
                  label={o.label} />
              )
            })}
            {q.qtype === 'text' && (
              <TextField fullWidth multiline minRows={2} disabled={!canVote}
                value={textDraft[q.id] ?? ''}
                onChange={(e) => setTextDraft((d) => ({ ...d, [q.id]: e.target.value }))}
                helperText="پاسخ متنی پیش از انتشار نتیجه توسط مسئول بررسی می‌شود و هویت شما منتشر نمی‌شود." />
            )}
            {q.allow_no_opinion && (
              <FormControlLabel sx={{ mt: 0.6 }} control={
                <Checkbox checked={!!answers[q.id]?.no_opinion} disabled={!canVote}
                  onChange={(e) => setAnswer(q, { question_id: q.id, answer: {}, no_opinion: e.target.checked })} />}
                label="نظری ندارم" />
            )}
          </Box>
        ))}
      </Stack>

      {canVote && s.questions.length > 0 && (
        <Box sx={{ mt: 2 }}>
          <Button variant="contained" size="large"
            onClick={() => vote.mutate({ sid: s.id, answers: buildAnswers(), isEdit: hasBallot })}>
            {hasBallot ? 'ذخیرهٔ ویرایش پاسخ' : 'ثبت رأی'}
          </Button>
        </Box>
      )}

      {/* نتیجه */}
      <Typography variant="subtitle1" fontWeight={800} sx={{ mt: 3, mb: 1 }}>نتیجه و گزارش شفاف</Typography>
      {s.results.results_hidden ? (
        <Alert severity="info">{s.results.hidden_note}</Alert>
      ) : (
        <>
          <Stack direction="row" spacing={1.5} sx={{ flexWrap: 'wrap', mb: 1.6 }}>
            <Chip label={`مشارکت: ${s.results.participation_percent ?? '—'}٪`} color="primary" variant="outlined" />
            {s.results.participants !== undefined && <Chip label={`پاسخ‌دهنده: ${s.results.participants.toLocaleString('fa-IR')}`} />}
            {s.results.eligible !== undefined && <Chip label={`واجد شرایط: ${s.results.eligible.toLocaleString('fa-IR')}`} />}
            {s.results.quorum_percent != null && (
              <Chip color={s.results.quorum_reached ? 'success' : 'warning'}
                label={`حد نصاب ${s.results.quorum_percent}٪ — ${s.results.quorum_reached ? 'برآورده' : 'ناقص'}`} />
            )}
            {s.results.units_voted !== undefined && s.results.units_voted !== null && (
              <Chip label={`واحدهای رأی‌داده: ${s.results.units_voted}/${s.results.total_units ?? '—'}`} />
            )}
          </Stack>
          {s.results.small_group_note && <Alert severity="warning" sx={{ mb: 1.6 }}>{s.results.small_group_note}</Alert>}
          <Stack spacing={1.8}>
            {(s.results.questions ?? []).map((q) => (
              <Box key={q.question_id} sx={{ p: 1.4, borderRadius: 2, bgcolor: 'action.hover' }}>
                <Typography variant="body2" fontWeight={700} sx={{ mb: 0.8 }}>{q.prompt}</Typography>
                {q.suppressed && (
                  <Typography variant="caption" color="text.secondary">
                    برای حفاظت از ناشناسی در جامعهٔ کوچک، تفکیک این سؤال منتشر نمی‌شود.
                  </Typography>
                )}
                {!q.suppressed && (q.options ?? []).map((o) => (
                  <Box key={o.key} sx={{ display: 'flex', alignItems: 'center', gap: 1.2, mb: 0.5 }}>
                    <Typography variant="caption" sx={{ flex: 1 }}>{o.label}</Typography>
                    <LinearProgress variant="determinate" value={o.percent} sx={{ width: 150, height: 7, borderRadius: 7 }} />
                    <Typography variant="caption" sx={{ width: 84, textAlign: 'center' }}>
                      {o.percent.toLocaleString('fa-IR')}٪ ({o.count.toLocaleString('fa-IR')})
                    </Typography>
                  </Box>
                ))}
                {!q.suppressed && (q.ranking ?? []).map((r) => (
                  <Typography key={r.key} variant="caption" sx={{ display: 'block' }}>
                    {r.label}: میانگین رتبهٔ {r.avg_rank !== null ? r.avg_rank.toLocaleString('fa-IR') : '—'}
                  </Typography>
                ))}
                {(q.published_texts ?? []).map((t, i) => (
                  <Typography key={i} variant="caption" sx={{ display: 'block', bgcolor: 'background.paper', p: 1, borderRadius: 1.5, mb: 0.5 }}>
                    «{t}»
                  </Typography>
                ))}
                {!q.suppressed && (q.texts_pending_review ?? 0) > 0 && (
                  <Typography variant="caption" color="text.secondary">
                    {q.texts_pending_review!.toLocaleString('fa-IR')} پاسخ متنی در انتظار بررسی انتشار است.
                  </Typography>
                )}
              </Box>
            ))}
          </Stack>
        </>
      )}

      {/* اقدام پس از نظرسنجی — بستن حلقهٔ مشارکت */}
      <Box sx={{ mt: 2.4 }}>
        {detail.followup?.status ? (
          <Card>
            <CardContent>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.8 }}>
                <Chip size="small" color="primary" label={`اقدام پس از نظرسنجی: ${FOLLOWUP_FA[detail.followup.status] ?? detail.followup.status}`} />
              </Stack>
              <Typography variant="body2">{detail.followup.summary}</Typography>
              {detail.followup.limitation_note && (
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                  محدودیت داده: {detail.followup.limitation_note}
                </Typography>
              )}
              {detail.followup.budget_note && (
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                  بودجه: {detail.followup.budget_note}
                </Typography>
              )}
              {detail.followup.timeline_note && (
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                  زمان‌بندی: {detail.followup.timeline_note}
                </Typography>
              )}
              {detail.followup.report && (
                <Typography variant="body2" sx={{ mt: 0.8, bgcolor: 'action.hover', p: 1.2, borderRadius: 1.5 }}>
                  گزارش اجرا: {detail.followup.report}
                </Typography>
              )}
              {/* مسیر زمانی تصمیم — «پیشنهاد تا اقدام» قابل‌پیگیری (v1.15) */}
              {!!detail.followup.history?.length && (
                <Box sx={{ mt: 1.2, pt: 1, borderTop: '1px dashed', borderColor: 'divider' }}>
                  <Typography variant="caption" fontWeight={800} sx={{ display: 'block', mb: 0.6 }}>
                    مسیر تصمیم (پیشنهاد تا اقدام)
                  </Typography>
                  <Stack spacing={0.6}>
                    {[...detail.followup.history].reverse().map((h, i) => (
                      <Stack key={i} direction="row" spacing={1} alignItems="flex-start" useFlexGap>
                        <Chip size="small" variant="outlined" sx={{ height: 20, fontSize: '0.6rem', fontWeight: 800, flexShrink: 0 }}
                          label={FOLLOWUP_FA[h.status] ?? h.status} />
                        <Typography variant="caption" color="text.secondary" sx={{ lineHeight: 1.9 }}>
                          {h.summary} — <FaDate value={h.at} />
                        </Typography>
                      </Stack>
                    ))}
                  </Stack>
                </Box>
              )}
            </CardContent>
          </Card>
        ) : (
          <Alert severity="info">
            {detail.followup?.note ?? 'پس از پایان نظرسنجی، مدیریت موظف است وضعیت اقدام را همین‌جا ثبت کند — مشارکت بدون بازخورد بی‌معنا است.'}
          </Alert>
        )}
      </Box>
      {vote.isPending && <LoadingBox />}
    </>
  )
}
