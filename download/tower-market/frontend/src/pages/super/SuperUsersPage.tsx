/** مدیریت کاربران سامانه — ابرمدیر: فهرست، نقش‌ها، برج‌ها، آخرین ورود و تعلیق/فعال‌سازی حساب (v1.12) */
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
import Switch from '@mui/material/Switch'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import ManageAccountsRounded from '@mui/icons-material/ManageAccountsRounded'
import SearchRounded from '@mui/icons-material/SearchRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import { ErrorBox, FaDate, LoadingBox, PageContainer, PageHeader } from '../../components/common'

interface SuperUser {
  id: number; phone: string; full_name: string | null
  is_active: boolean; is_super_admin: boolean
  roles: { market_id: number | null; role: string }[]
  memberships: { market_id: number; market_name: string; status: string; alias: string | null }[]
  last_login: string | null; login_count: number
}

const ROLE_FA: Record<string, string> = {
  market_admin: 'مدیر برج', seller: 'فروشنده', buyer: 'خریدار', delivery_agent: 'نمایندهٔ تحویل',
  finance_officer: 'حسابدار', dispute_resolver: 'رسیدگی‌کنندهٔ اختلاف', auditor: 'ناظر',
  welfare_manager: 'مسئول رفاه',
}

export default function SuperUsersPage() {
  const qc = useQueryClient()
  const [q, setQ] = useState('')
  const [searched, setSearched] = useState('')
  const [msg, setMsg] = useState<string | null>(null)
  const [suspendTarget, setSuspendTarget] = useState<SuperUser | null>(null)
  const [reason, setReason] = useState('')

  const usersQ = useQuery({
    queryKey: ['super-users', searched],
    queryFn: () => api<{ total: number; items: SuperUser[] }>(
      `/admin/users${searched ? `?q=${encodeURIComponent(searched)}` : ''}`),
  })

  const setStatus = useMutation({
    mutationFn: (u: SuperUser) => api(`/admin/users/${u.id}/status`,
      { body: { is_active: !u.is_active, reason: reason || 'اصلاح وضعیت حساب توسط ابرمدیر' } }),
    onSuccess: () => {
      setSuspendTarget(null); setReason(null as unknown as string)
      setMsg('وضعیت حساب به‌روزرسانی شد ✓')
      qc.invalidateQueries({ queryKey: ['super-users'] })
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="مدیریت کاربران سامانه"
        subtitle="همهٔ کاربران، نقش‌ها، برج‌ها و وضعیت حساب — تعلیق حساب با دلیل و ممیزی."
        action={<Chip icon={<ManageAccountsRounded />} label={`${usersQ.data?.total?.toLocaleString('fa-IR') ?? '…'} کاربر`}
          variant="outlined" sx={{ fontWeight: 700 }} />} />
      {msg && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setMsg(null)}>{msg}</Alert>}
      <Stack direction="row" spacing={1.2} sx={{ mb: 2 }}>
        <TextField size="small" fullWidth label="جست‌وجو با شمارهٔ موبایل یا نام" value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') setSearched(q) }}
          InputProps={{ startAdornment: <SearchRounded sx={{ mr: 1, fontSize: 18, opacity: 0.5 }} /> }} />
        <Button variant="contained" onClick={() => setSearched(q)}>جست‌وجو</Button>
        {searched && <Button color="inherit" onClick={() => { setSearched(''); setQ('') }}>پاک‌کردن</Button>}
      </Stack>

      {usersQ.isLoading && <LoadingBox />}
      {usersQ.isError && <ErrorBox message={String(usersQ.error)} />}
      <Stack spacing={1}>
        {(usersQ.data?.items ?? []).map((u) => (
          <Card key={u.id}>
            <CardContent sx={{ py: 1.8, px: 2.2, display: 'flex', gap: 1.6, flexWrap: 'wrap', alignItems: 'center' }}>
              <Box sx={{ flex: 1, minWidth: 220 }}>
                <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                  <Typography fontWeight={800}>{u.full_name ?? '—'}</Typography>
                  {u.is_super_admin && <Chip size="small" color="secondary" label="ابرمدیر سامانه" />}
                  <Chip size="small" color={u.is_active ? 'success' : 'error'} variant="outlined"
                    label={u.is_active ? 'فعال' : 'غیرفعال'} />
                </Stack>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.4 }} dir="ltr">
                  {u.phone}
                </Typography>
                {u.memberships.length > 0 && (
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.3 }}>
                    برج‌ها: {u.memberships.map((m) => `${m.market_name}${m.alias ? ` (${m.alias})` : ''}`).join(' • ')}
                  </Typography>
                )}
                {u.roles.length > 0 && (
                  <Stack direction="row" spacing={0.6} sx={{ mt: 0.8, flexWrap: 'wrap', gap: 0.6 }} useFlexGap>
                    {u.roles.map((r, i) => (
                      <Chip key={i} size="small" label={ROLE_FA[r.role] ?? r.role} variant="outlined" />
                    ))}
                  </Stack>
                )}
              </Box>
              <Box sx={{ textAlign: 'end', minWidth: 150 }}>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                  ورودها: {u.login_count.toLocaleString('fa-IR')}
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                  آخرین ورود: {u.last_login ? <FaDate value={u.last_login} withTime /> : '—'}
                </Typography>
              </Box>
              <Stack direction="row" alignItems="center">
                <Switch checked={u.is_active} disabled={setStatus.isPending}
                  onChange={() => { setSuspendTarget(u); setReason('') }} />
                <Typography variant="caption" color="text.secondary">
                  {u.is_active ? 'فعال' : 'تعلیق'}
                </Typography>
              </Stack>
            </CardContent>
          </Card>
        ))}
        {(usersQ.data?.items ?? []).length === 0 && !usersQ.isLoading
          && <Typography variant="caption" color="text.secondary">کاربری یافت نشد.</Typography>}
      </Stack>

      <Dialog open={!!suspendTarget} onClose={() => setSuspendTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>
          {suspendTarget?.is_active ? 'تعلیق حساب' : 'فعال‌سازی حساب'} — {suspendTarget?.full_name ?? suspendTarget?.phone}
        </DialogTitle>
        <DialogContent>
          <TextField fullWidth multiline rows={2} sx={{ mt: 1 }}
            label="دلیل (الزامی، در لاگ ممیزی ثبت می‌شود)" value={reason}
            onChange={(e) => setReason(e.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSuspendTarget(null)}>انصراف</Button>
          <Button variant="contained" disabled={reason.trim().length < 5 || setStatus.isPending}
            onClick={() => suspendTarget && setStatus.mutate(suspendTarget)}>
            تأیید
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
