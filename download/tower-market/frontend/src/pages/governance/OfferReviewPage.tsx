/** مرکز داوری عرضه — صف پرونده‌ها، تخصیص، رأی، جمع‌بندی، تأیید مدیر و اعتراض (v1.16) */
import { useCallback, useEffect, useState } from 'react'
import {
  Alert, Box, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem,
  Paper, Stack, TextField, Typography,
} from '@mui/material'
import { useAuth } from '../../state/auth'
import { api } from '../../api/client'
import { EmptyBox, ErrorBox, FaDate, LoadingBox, PageContainer, PageHeader } from '../../components/common'

interface CaseRow {
  id: number
  offer_id: number
  status: string
  path: string
  panel_title: string | null
  decision_mode: string | null
  quorum_min_votes: number | null
  valid_votes: number
  assignments: number
  deadline: string | null
  summary: Record<string, unknown> | null
  manager_approval: string | null
}

interface CaseDetail {
  id: number
  offer_id: number
  path: string
  status: string
  panel: { title: string; decision_mode: string; quorum_min_votes: number } | null
  rubric: { version_no: number; criteria: { key: string; title: string; kind: string; question: string }[] } | null
  deadline: string | null
  summary: Record<string, unknown> | null
  decision_note: string | null
  manager_approval: string | null
  manager_note: string | null
  assignments: { id: number; user_id: number; member_role: string; status: string; conflict_declared: boolean }[]
  votes: { vote: string; criteria_results: Record<string, string>; comment: string | null }[]
  decisions: { outcome: string; quorum_valid: number; quorum_required: number; rationale: string | null; is_overridden: boolean }[]
  appeals: { id: number; status: string; reason: string; resolution: string | null; overturned: boolean }[]
}

const STATUS_FA: Record<string, string> = {
  submitted: 'ثبت‌شده', assigned: 'تخصیص‌یافته', voting: 'دریافت رأی', decided: 'تصمیم‌گرفته',
  awaiting_manager: 'در انتظار تأیید مدیر', returned: 'برگشتی برای اصلاح', appealed: 'اعتراض‌شده',
  finalized: 'نهایی', halted: 'متوقف', cancelled: 'لغوشده',
}
const PATH_FA: Record<string, string> = {
  simple: 'بررسی ساده', specialist: 'داوری تخصصی', economic: 'داوری اقتصادی', halt: 'توقف',
}
const OUTCOME_FA: Record<string, string> = {
  accepted: 'پذیرش', conditional: 'پذیرش مشروط', revise: 'درخواست اصلاح', rejected: 'عدم پذیرش',
  halted: 'توقف/ارجاع',
}

export default function OfferReviewPage() {
  const { activeMarketId } = useAuth()
  const marketId = activeMarketId ?? 0
  const [items, setItems] = useState<CaseRow[] | null>(null)
  const [detail, setDetail] = useState<CaseDetail | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [msg, setMsg] = useState<string | null>(null)
  const [assignee, setAssignee] = useState('')
  const [assignRole, setAssignRole] = useState('specialist')
  const [rationale, setRationale] = useState('')
  const [managerNote, setManagerNote] = useState('')
  const [appealResolution, setAppealResolution] = useState('')

  const reload = useCallback(async () => {
    try {
      const r = await api<{ items: CaseRow[] }>(
        `/markets/${marketId}/admin/offer-review-cases`)
      setItems(r.items)
    } catch (e) {
      setErr((e as Error).message)
    }
  }, [marketId])

  useEffect(() => { void reload() }, [reload])

  const openCase = async (id: number) => {
    try {
      setDetail(await api<CaseDetail>(`/governance/offer-review-cases/${id}`))
    } catch (e) {
      setErr((e as Error).message)
    }
  }

  const act = async (fn: () => Promise<unknown>, ok: string) => {
    setErr(null); setMsg(null)
    try {
      await fn()
      setMsg(ok)
      await reload()
      if (detail) await openCase(detail.id)
    } catch (e) {
      setErr((e as Error).message)
    }
  }

  if (items === null) return err ? <ErrorBox message={err} /> : <LoadingBox />

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="داوری و پذیرش عرضه"
        subtitle="مسیر بررسی متناسب با ریسک — نصاب، تعارض منافع و الزام ایمنی سمت سرور کنترل می‌شود" />
      <Stack spacing={2}>
        {err && <Alert severity="error" onClose={() => setErr(null)}>{err}</Alert>}
        {msg && <Alert severity="success" onClose={() => setMsg(null)}>{msg}</Alert>}
        {items.length === 0 && (
          <EmptyBox title="پرونده‌ای باز نیست"
            hint="فروشنده با «ارسال برای بررسی» وارد مسیر داوری می‌شود؛ بررسی سادهٔ فعلی همچنان کار می‌کند." />
        )}
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Stack spacing={1}>
            {items.map((c) => (
              <Box key={c.id} sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                <Chip size="small" label={`#${c.id}`} />
                <Chip size="small" color={c.status === 'finalized' ? 'success' : c.status === 'halted' ? 'error' : 'warning'}
                  label={STATUS_FA[c.status] ?? c.status} />
                <Typography variant="body2">{PATH_FA[c.path] ?? c.path} · عرضهٔ {c.offer_id}</Typography>
                <Typography variant="caption" color="text.secondary">
                  {c.panel_title} · رأی معتبر {c.valid_votes}/{c.quorum_min_votes ?? '—'}
                  {c.deadline ? ` · مهلت ${FaDate({ value: c.deadline })}` : ''}
                </Typography>
                <Box sx={{ flex: 1 }} />
                <Button size="small" onClick={() => void openCase(c.id)}>جزئیات و اقدام</Button>
              </Box>
            ))}
          </Stack>
        </Paper>
      </Stack>

      <Dialog open={detail !== null} onClose={() => setDetail(null)} maxWidth="md" fullWidth>
        <DialogTitle>پروندهٔ #{detail?.id} — {detail ? STATUS_FA[detail.status] ?? detail.status : ''}</DialogTitle>
        <DialogContent>
          {detail && (
            <Stack spacing={1.5} sx={{ mt: 1 }}>
              {detail.rubric && (
                <Box>
                  <Typography variant="subtitle2">معیارهای فرم (نسخهٔ {detail.rubric.version_no})</Typography>
                  {detail.rubric.criteria.map((c) => (
                    <Typography key={c.key} variant="caption" display="block" color={c.kind === 'blocking' ? 'error' : 'text.secondary'}>
                      • {c.title} {c.kind === 'blocking' ? '(الزامی — با قیمت خوب جبران نمی‌شود)' : ''}: {c.question}
                    </Typography>
                  ))}
                </Box>
              )}
              <Typography variant="body2">
                تخصیص‌ها: {detail.assignments.map((a) => `#${a.user_id} (${a.member_role}${a.conflict_declared ? ' · تعارض' : ''})`).join('، ') || '—'}
              </Typography>
              <Typography variant="body2">
                رأی‌ها: {detail.votes.length > 0
                  ? detail.votes.map((v) => OUTCOME_FA[v.vote] ?? v.vote).join('، ') : '—'}
              </Typography>
              {detail.decisions.map((d, i) => (
                <Typography key={i} variant="body2">
                  تصمیم: {OUTCOME_FA[d.outcome] ?? d.outcome} ({d.quorum_valid}/{d.quorum_required})
                  {d.rationale ? ` — ${d.rationale}` : ''}{d.is_overridden ? ' (بازبینی مستقل رد کرد)' : ''}
                </Typography>
              ))}
              {detail.manager_note && (
                <Typography variant="body2">تأیید مدیر: {detail.manager_note}</Typography>
              )}
              {detail.appeals.map((a) => (
                <Typography key={a.id} variant="body2" color="warning.main">
                  اعتراض: {a.reason} — {a.status === 'resolved' ? (a.overturned ? 'رد تصمیم قبلی' : 'تأیید تصمیم قبلی') : 'در انتظار بازبینی مستقل'}
                </Typography>
              ))}

              <Box sx={{ display: 'grid', gap: 1, gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' } }}>
                <TextField size="small" label="شناسهٔ کاربر داور" value={assignee}
                  onChange={(e) => setAssignee(e.target.value)} />
                <TextField select size="small" label="نقش تخصیص" value={assignRole}
                  onChange={(e) => setAssignRole(e.target.value)}>
                  {['coordinator', 'specialist', 'economic', 'executor', 'independent_reviewer']
                    .map((r) => <MenuItem key={r} value={r}>{r}</MenuItem>)}
                </TextField>
              </Box>
              <Button variant="outlined" disabled={!assignee}
                onClick={() => void act(async () => {
                  await api(`/markets/${marketId}/admin/offer-review-cases/${detail.id}/assignments`, {
                    method: 'POST', body: { user_id: Number(assignee), member_role: assignRole },
                  })
                }, 'داور تخصیص یافت')}>
                تخصیص داور
              </Button>

              <TextField size="small" label="دلیل جمع‌بندی" value={rationale}
                onChange={(e) => setRationale(e.target.value)} />
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                {['accepted', 'conditional', 'revise', 'rejected', 'halted'].map((o) => (
                  <Button key={o} size="small" variant="outlined"
                    onClick={() => void act(async () => {
                      await api(`/governance/offer-review-cases/${detail.id}/decision`, {
                        method: 'POST', body: { outcome: o, rationale: rationale || null },
                      })
                    }, 'تصمیم ثبت شد')}>
                    {OUTCOME_FA[o]}
                  </Button>
                ))}
              </Box>

              {detail.manager_approval === 'pending' && (
                <Box>
                  <TextField size="small" fullWidth label="یادداشت تأیید نهایی مدیر" value={managerNote}
                    onChange={(e) => setManagerNote(e.target.value)} />
                  <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
                    <Button variant="contained"
                      onClick={() => void act(async () => {
                        await api(`/markets/${marketId}/admin/offer-review-cases/${detail.id}/manager-approval`, {
                          method: 'POST', body: { approve: true, note: managerNote || null },
                        })
                      }, 'تأیید نهایی ثبت شد')}>
                      تأیید نهایی
                    </Button>
                    <Button color="warning"
                      onClick={() => void act(async () => {
                        await api(`/markets/${marketId}/admin/offer-review-cases/${detail.id}/manager-approval`, {
                          method: 'POST', body: { approve: false, note: managerNote || null },
                        })
                      }, 'پرونده برای اصلاح برگشت')}>
                      برگشت برای اصلاح
                    </Button>
                  </Box>
                </Box>
              )}

              {detail.appeals.some((a) => a.status === 'open') && (
                <Box>
                  <TextField size="small" fullWidth label="نتیجهٔ بازبینی مستقل" value={appealResolution}
                    onChange={(e) => setAppealResolution(e.target.value)} />
                  <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
                    <Button variant="contained" disabled={!appealResolution}
                      onClick={() => void act(async () => {
                        await api(`/markets/${marketId}/admin/offer-review-appeals/${detail.appeals.find((a) => a.status === 'open')?.id}/resolve`, {
                          method: 'POST', body: { resolution: appealResolution, overturn: false },
                        })
                      }, 'بازبینی ثبت شد — تصمیم قبلی تأیید شد')}>
                      تأیید تصمیم قبلی
                    </Button>
                    <Button color="warning" disabled={!appealResolution}
                      onClick={() => void act(async () => {
                        await api(`/markets/${marketId}/admin/offer-review-appeals/${detail.appeals.find((a) => a.status === 'open')?.id}/resolve`, {
                          method: 'POST', body: { resolution: appealResolution, overturn: true },
                        })
                      }, 'بازبینی ثبت شد — پرونده برای رسیدگی مجدد باز شد')}>
                      رد تصمیم قبلی
                    </Button>
                  </Box>
                </Box>
              )}
            </Stack>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDetail(null)}>بستن</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
