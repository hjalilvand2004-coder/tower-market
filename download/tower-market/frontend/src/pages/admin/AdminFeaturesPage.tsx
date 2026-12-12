/** مرکز کنترل قابلیت‌های برج — وضعیت مؤثر، سیاست نسخه‌دار با پیش‌نمایش، الگوها و
 *  محدودیت سراسری ابرمدیر (v1.16). پنهان‌کردن کارت کافی نیست؛ بک‌اند همان سیاست را اعمال می‌کند. */
import { useCallback, useEffect, useState } from 'react'
import {
  Alert, Box, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem,
  Paper, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Tooltip,
  Typography,
} from '@mui/material'
import { useAuth } from '../../state/auth'
import { api } from '../../api/client'
import { fetchCapabilities, fetchSuperFeatures } from '../../api/capabilities'
import { EmptyBox, ErrorBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'

interface Capabilities {
  role: string
  features: { key: string; title: string; description: string; ops: { key: string; title: string; status: string; status_fa: string; allowed: boolean; reason: string | null }[] }[]
  templates: { key: string; title: string }[]
}

interface PolicyItem {
  id: number
  version_no: number
  status: string
  note: string | null
  published_at: string | null
  rules: { id: number; feature_key: string; op_key: string; scope: string; role: string | null; category_id: number | null; status: string; note: string | null }[]
}

interface Preview {
  version: number
  changes: { op_key: string; op_title: string; before_fa: string; after_fa: string; note: string | null }[]
  conflicts: { op_key: string; message: string }[]
  affected: Record<string, number>
}

const STATUS_FA: Record<string, string> = {
  active: 'فعال', pilot_only: 'فقط پایلوت', new_ops_paused: 'توقف عملیات جدید', disabled: 'غیرفعال',
}
const SCOPE_FA: Record<string, string> = {
  market_default: 'پیش‌فرض برج', role: 'نقش', category: 'دستهٔ کالا', role_category: 'نقش‌و‌دسته',
}
const STATUS_COLOR: Record<string, 'success' | 'warning' | 'info' | 'default'> = {
  active: 'success', pilot_only: 'info', new_ops_paused: 'warning', disabled: 'default',
}

export default function AdminFeaturesPage() {
  const { activeMarketId, user } = useAuth()
  const marketId = activeMarketId ?? 0
  const [caps, setCaps] = useState<Capabilities | null>(null)
  const [policies, setPolicies] = useState<PolicyItem[] | null>(null)
  const [categories, setCategories] = useState<{ id: number; name: string }[]>([])
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [preview, setPreview] = useState<Preview | null>(null)
  // پیش‌نویس قاعدهٔ جدید
  const [feature, setFeature] = useState('retail')
  const [opKey, setOpKey] = useState('')
  const [scope, setScope] = useState('market_default')
  const [role, setRole] = useState('seller')
  const [categoryId, setCategoryId] = useState('')
  const [status, setStatus] = useState('new_ops_paused')
  const [note, setNote] = useState('')
  // محدودیت سراسری (ابرمدیر)
  const [superData, setSuperData] = useState<Awaited<ReturnType<typeof fetchSuperFeatures>>>(null)
  const [constraintFeature, setConstraintFeature] = useState('')
  const [constraintStatus, setConstraintStatus] = useState('new_ops_paused')
  const [constraintReason, setConstraintReason] = useState('')

  const reload = useCallback(async () => {
    if (!marketId) return
    try {
      setCaps(await fetchCapabilities(marketId))
      const p = await api<{ items: PolicyItem[] }>(
        `/markets/${marketId}/admin/feature-policies`)
      setPolicies(p.items)
      const c = await api<{ items: { id: number; name: string }[] }>(
        `/markets/${marketId}/admin/categories`)
      setCategories(c.items)
    } catch (e) {
      setErr((e as Error).message)
    }
  }, [marketId])

  useEffect(() => { void reload() }, [reload])
  useEffect(() => {
    if (user?.is_super_admin) void fetchSuperFeatures().then(setSuperData)
  }, [user])

  const opsOf = (fkey: string) => caps?.features.find((f) => f.key === fkey)?.ops ?? []

  const addRule = async () => {
    setErr(null); setMsg(null)
    try {
      const body: Record<string, unknown> = {
        note: `پیش‌نویس از پنل — ${new Date().toLocaleDateString('fa-IR')}`, rules: [],
      }
      const r = await api<{ id: number }>(`/markets/${marketId}/admin/feature-policies`, {
        method: 'POST', body,
      })
      await api(`/markets/${marketId}/admin/feature-policies/${r.id}/rules`, {
        method: 'POST',
        body: {
          feature_key: feature, op_key: opKey, scope,
          role: (scope === 'role' || scope === 'role_category') ? role : null,
          category_id: (scope === 'category' || scope === 'role_category') ? Number(categoryId) : null,
          status, note: note || null,
        },
      })
      setMsg(`قاعده به نسخهٔ پیش‌نویس ${r.id} اضافه شد؛ پیش از انتشار، پیش‌نمایش را ببینید.`)
      await reload()
    } catch (e) {
      setErr((e as Error).message)
    }
  }

  const doPreview = async (id: number) => {
    try {
      setPreview(await api<Preview>(`/markets/${marketId}/admin/feature-policies/${id}/preview`,
        { method: 'POST' }))
    } catch (e) {
      setErr((e as Error).message)
    }
  }

  const doPublish = async (id: number) => {
    setErr(null); setMsg(null)
    try {
      await api(`/markets/${marketId}/admin/feature-policies/${id}/publish`, { method: 'POST' })
      setMsg('نسخهٔ سیاست منتشر شد؛ عملیات جدید از همین لحظه مطابق سیاست است و تعهدات جاری مسیر مستقل دارند.')
      setPreview(null)
      await reload()
    } catch (e) {
      setErr((e as Error).message)
    }
  }

  const applyTemplate = async (key: string) => {
    setErr(null); setMsg(null)
    try {
      const r = await api<{ message: string }>(
        `/markets/${marketId}/admin/feature-templates/${key}/apply`, { method: 'POST' })
      setMsg(r.message)
      await reload()
    } catch (e) {
      setErr((e as Error).message)
    }
  }

  const setConstraint = async () => {
    setErr(null); setMsg(null)
    try {
      await api(`/superadmin/features/${constraintFeature}/constraint`, {
        method: 'PUT',
        body: { status: constraintStatus, reason: constraintReason || 'محدودیت سراسری' },
      })
      setMsg('محدودیت سراسری ثبت شد — بر تنظیم همهٔ برج‌ها مقدم است.')
      setSuperData(await fetchSuperFeatures())
    } catch (e) {
      setErr((e as Error).message)
    }
  }

  const releaseConstraint = async (fkey: string) => {
    try {
      await api(`/superadmin/features/${fkey}/constraint`, {
        method: 'PUT', body: { status: null, release_note: 'رفع محدودیت' },
      })
      setSuperData(await fetchSuperFeatures())
    } catch (e) {
      setErr((e as Error).message)
    }
  }

  if (!caps || !policies) return <ErrorBox message={err ?? ''} />
  const activeConstraints = superData?.constraints ?? []

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="کنترل قابلیت‌های برج"
        subtitle="سیاست نسخه‌دار عملیات‌محور — توقف عملیات جدید بدون آسیب به تعهدات جاری" />
      <Stack spacing={2}>
        {err && <Alert severity="error" onClose={() => setErr(null)}>{err}</Alert>}
        {msg && <Alert severity="success" onClose={() => setMsg(null)}>{msg}</Alert>}

        {/* وضعیت مؤثر فعلی */}
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 700 }}>
            وضعیت مؤثر فعلی (از دید نقش شما: {caps.role === 'market_admin' ? 'مدیر برج' : caps.role})
          </Typography>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>قابلیت</TableCell><TableCell>عملیات</TableCell>
                <TableCell>وضعیت</TableCell><TableCell>دلیل/محدودیت</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {caps.features.map((f) => f.ops.map((op, i) => (
                <TableRow key={`${f.key}.${op.key}`}>
                  <TableCell>{i === 0 ? f.title : ''}</TableCell>
                  <TableCell>{op.title}</TableCell>
                  <TableCell>
                    <Chip size="small" color={STATUS_COLOR[op.status] ?? 'default'}
                      label={op.status_fa} />
                  </TableCell>
                  <TableCell>
                    <Tooltip title={op.reason ?? ''}>
                      <Typography variant="caption" sx={{
                        maxWidth: 320, overflow: 'hidden', textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap', display: 'inline-block',
                      }}>
                        {op.reason ?? '—'}
                      </Typography>
                    </Tooltip>
                  </TableCell>
                </TableRow>
              )))}
            </TableBody>
          </Table>
        </Paper>

        {/* افزودن قاعده به پیش‌نویس */}
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 700 }}>
            قاعدهٔ جدید (عملیات‌محور — نه کلید کلی صفحه)
          </Typography>
          <Box sx={{ display: 'grid', gap: 1, gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' } }}>
            <TextField select size="small" label="قابلیت" value={feature}
              onChange={(e) => { setFeature(e.target.value); setOpKey('') }}>
              {caps.features.map((f) => <MenuItem key={f.key} value={f.key}>{f.title}</MenuItem>)}
            </TextField>
            <TextField select size="small" label="عملیات" value={opKey}
              onChange={(e) => setOpKey(e.target.value)}>
              {opsOf(feature).map((o) => <MenuItem key={o.key} value={o.key}>{o.title}</MenuItem>)}
            </TextField>
            <TextField select size="small" label="دامنه" value={scope}
              onChange={(e) => setScope(e.target.value)}>
              {Object.entries(SCOPE_FA).map(([k, v]) => <MenuItem key={k} value={k}>{v}</MenuItem>)}
            </TextField>
            {(scope === 'role' || scope === 'role_category') && (
              <TextField select size="small" label="نقش" value={role}
                onChange={(e) => setRole(e.target.value)}>
                {['buyer', 'seller', 'market_admin', 'delivery_agent', 'finance_officer',
                  'welfare_manager'].map((r) => <MenuItem key={r} value={r}>{r}</MenuItem>)}
              </TextField>
            )}
            {(scope === 'category' || scope === 'role_category') && (
              <TextField select size="small" label="دستهٔ کالا" value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}>
                {categories.map((c) => <MenuItem key={c.id} value={String(c.id)}>{c.name}</MenuItem>)}
              </TextField>
            )}
            <TextField select size="small" label="وضعیت" value={status}
              onChange={(e) => setStatus(e.target.value)}>
              {Object.entries(STATUS_FA).map(([k, v]) => <MenuItem key={k} value={k}>{v}</MenuItem>)}
            </TextField>
            <TextField size="small" label="دلیل (نمایش به کاربر)" value={note}
              onChange={(e) => setNote(e.target.value)} />
          </Box>
          <Button variant="contained" sx={{ mt: 1.5 }} disabled={!opKey || (scope !== 'market_default' && scope !== 'role' && !categoryId)}
            onClick={addRule}>
            افزودن به پیش‌نویس و انتشار پس از پیش‌نمایش
          </Button>
        </Paper>

        {/* نسخه‌های سیاست */}
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 700 }}>نسخه‌های سیاست</Typography>
          {policies.length === 0 && <EmptyBox title="هنوز نسخه‌ای ثبت نشده است" />}
          <Stack spacing={1}>
            {policies.map((p) => (
              <Box key={p.id} sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                <Chip size="small" label={`نسخهٔ ${p.version_no}`}
                  color={p.status === 'published' ? 'success' : p.status === 'draft' ? 'warning' : 'default'} />
                <Typography variant="body2">
                  {p.note} — {p.rules.length} قاعده
                  {p.published_at ? ` · منتشر ${p.published_at}` : ''}
                </Typography>
                <Box sx={{ flex: 1 }} />
                <Button size="small" onClick={() => void doPreview(p.id)}>پیش‌نمایش</Button>
                {p.status === 'draft' && (
                  <Button size="small" variant="contained" onClick={() => void doPublish(p.id)}>
                    انتشار
                  </Button>
                )}
              </Box>
            ))}
          </Stack>
        </Paper>

        {/* الگوهای راه‌اندازی */}
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 700 }}>
            الگوهای راه‌اندازی (نقطهٔ شروع — نه رتبه‌بندی)
          </Typography>
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
            {caps.templates.map((t) => (
              <Button key={t.key} variant="outlined" onClick={() => void applyTemplate(t.key)}>
                {t.title}
              </Button>
            ))}
          </Box>
        </Paper>

        {/* محدودیت سراسری — فقط ابرمدیر */}
        {superData && (
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 700 }}>
              محدودیت سراسری (ابرمدیر) — بر تنظیم همهٔ برج‌ها مقدم است
            </Typography>
            {activeConstraints.length > 0 && (
              <Stack spacing={0.5} sx={{ mb: 1.5 }}>
                {activeConstraints.map((c) => (
                  <Box key={c.id} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Chip size="small" color="error" label={c.feature_key} />
                    <Typography variant="caption">{c.reason}</Typography>
                    <Box sx={{ flex: 1 }} />
                    <Button size="small" onClick={() => void releaseConstraint(c.feature_key)}>
                      رفع
                    </Button>
                  </Box>
                ))}
              </Stack>
            )}
            <Box sx={{ display: 'grid', gap: 1, gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' } }}>
              <TextField select size="small" label="قابلیت" value={constraintFeature}
                onChange={(e) => setConstraintFeature(e.target.value)}>
                {superData.features.map((f) => <MenuItem key={f.key} value={f.key}>{f.title}</MenuItem>)}
              </TextField>
              <TextField select size="small" label="وضعیت" value={constraintStatus}
                onChange={(e) => setConstraintStatus(e.target.value)}>
                <MenuItem value="new_ops_paused">توقف عملیات جدید</MenuItem>
                <MenuItem value="disabled">غیرفعال</MenuItem>
              </TextField>
              <TextField size="small" label="دلیل (الزامی)" value={constraintReason}
                onChange={(e) => setConstraintReason(e.target.value)} />
            </Box>
            <Button variant="contained" color="error" sx={{ mt: 1.5 }}
              disabled={!constraintFeature || constraintReason.trim().length < 3}
              onClick={setConstraint}>
              ثبت محدودیت سراسری
            </Button>
          </Paper>
        )}
      </Stack>

      {/* پیش‌نمایش قبل از انتشار */}
      <Dialog open={preview !== null} onClose={() => setPreview(null)} maxWidth="md" fullWidth>
        <DialogTitle>پیش‌نمایش نسخهٔ {preview?.version} — قبل از انتشار</DialogTitle>
        <DialogContent>
          {preview?.conflicts.length ? (
            <Alert severity="error" sx={{ mb: 2 }}>
              تداخل مبهم قواعد — انتشار رد می‌شود: {preview.conflicts.map((c) => c.message).join(' | ')}
            </Alert>
          ) : (
            <Alert severity="info" sx={{ mb: 2 }}>
              اثر بر عملیات جاری: {preview?.affected.active_offers ?? 0} عرضهٔ فعال ·
              {' '}{preview?.affected.ready_store_packages ?? 0} بستهٔ آمادهٔ تحویل ·
              {' '}{preview?.affected.open_campaigns ?? 0} کارزار باز
            </Alert>
          )}
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>عملیات</TableCell><TableCell>قبل</TableCell><TableCell>بعد</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {preview?.changes.map((c) => (
                <TableRow key={c.op_key}>
                  <TableCell>{c.op_title}{c.note ? ` — ${c.note}` : ''}</TableCell>
                  <TableCell><Chip size="small" label={c.before_fa} /></TableCell>
                  <TableCell><Chip size="small" label={c.after_fa} color={STATUS_COLOR[c.after_fa] ?? 'default'} /></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPreview(null)}>بستن</Button>
          {preview && preview.conflicts.length === 0 && (
            <Button variant="contained" onClick={() => void doPublish(
              policies.find((p) => p.version_no === preview.version)?.id ?? 0)}>
              انتشار نسخه
            </Button>
          )}
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
