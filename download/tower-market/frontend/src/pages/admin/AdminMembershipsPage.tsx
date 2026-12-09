/** بررسی عضویت‌ها: تأیید/رد/تعلیق/خاتمه */
import Alert from '@mui/material/Alert'
import Chip from '@mui/material/Chip'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import MenuItem from '@mui/material/MenuItem'
import TextField from '@mui/material/TextField'
import BadgeRounded from '@mui/icons-material/BadgeRounded'
import AccountBalanceWalletRounded from '@mui/icons-material/AccountBalanceWalletRounded'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Membership, Paged } from '../../api/types'
import { EmptyBox, FaDate, ErrorBox, LoadingBox, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { statusLabel } from '../../lib/format'
import { useAuth } from '../../state/auth'

const TAB_STATUS = ['pending', 'active', 'suspended', 'rejected', 'terminated']

export default function AdminMembershipsPage() {
  const { activeMarket, rolesForMarket } = useAuth()
  const queryClient = useQueryClient()
  const [tab, setTab] = useState(0)
  const [msg, setMsg] = useState<string | null>(null)
  const status = TAB_STATUS[tab]
  const [aliasTarget, setAliasTarget] = useState<Membership | null>(null)
  const [aliasValue, setAliasValue] = useState('')
  const [roleTarget, setRoleTarget] = useState<Membership | null>(null)
  const [roleReason, setRoleReason] = useState('')
  const isAdmin = activeMarket ? rolesForMarket(activeMarket.market_id).includes('market_admin') : false

  const q = useQuery({
    queryKey: ['admin-memberships', status],
    queryFn: () => api<Paged<Membership>>(
      `/markets/${activeMarket?.market_id}/admin/membership-requests?page=1&page_size=100&status=${status}`),
    enabled: !!activeMarket,
  })

  const act = useMutation({
    mutationFn: ({ id, action }: { id: number; action: string }) =>
      api(`/markets/${activeMarket?.market_id}/admin/memberships/${id}/${action}`, { body: {} }),
    onSuccess: () => { setMsg(null); queryClient.invalidateQueries({ queryKey: ['admin-memberships'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const setAlias = useMutation({
    mutationFn: () => api(`/markets/${activeMarket?.market_id}/admin/memberships/${aliasTarget!.id}/alias`,
      { body: { alias: aliasValue } }),
    onSuccess: () => {
      setAliasTarget(null); setAliasValue(''); setMsg('اسم مستعار ثبت شد ✓')
      queryClient.invalidateQueries({ queryKey: ['admin-memberships'] })
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const setFinanceRole = useMutation({
    mutationFn: ({ m, grant }: { m: Membership; grant: boolean }) =>
      api(`/markets/${activeMarket?.market_id}/admin/memberships/${m.id}/finance-role`,
        { body: { grant, reason: roleReason || 'تخصیص/سلب نقش حسابدار از فرم عضویت‌ها' } }),
    onSuccess: () => {
      setRoleTarget(null); setRoleReason(''); setMsg('وضعیت نقش حسابدار به‌روزرسانی شد ✓')
      queryClient.invalidateQueries({ queryKey: ['admin-memberships'] })
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="بررسی عضویت‌ها" subtitle="تأیید سکونت، تعلیق یا خاتمهٔ عضویت؛ سوابق سفارش‌ها حفظ می‌شود." />
      {msg && <Alert severity="error" sx={{ mb: 2 }}>{msg}</Alert>}
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }} variant="scrollable" scrollButtons="auto">
        {TAB_STATUS.map((s) => <Tab key={s} label={<span>{statusLabel(s)}{s === TAB_STATUS[tab] ? '' : ''}</span>} />)}
      </Tabs>
      {q.data!.items.length === 0 && <EmptyBox title="موردی در این وضعیت نیست" />}
      <Stack spacing={2}>
        {q.data!.items.map((m) => (
          <Card key={m.id}>
            <CardContent sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
              <Stack sx={{ flexGrow: 1, minWidth: 220 }}>
                <Typography fontWeight={700}>{m.full_name}</Typography>
                <Typography variant="body2" color="text.secondary">
                  واحد {m.unit_number ?? '—'} — درخواست: <FaDate value={m.requested_at} withTime={false} />
                </Typography>
              </Stack>
              {m.status === 'active' && m.alias && (
                <Chip size="small" icon={<BadgeRounded />} color="primary" variant="outlined"
                  label={`مستعار: ${m.alias}`} />
              )}
              {m.status === 'active' && isAdmin && (
                <Stack direction="row" spacing={1}>
                  <Button size="small" variant="outlined" startIcon={<BadgeRounded />}
                    onClick={() => { setAliasTarget(m); setAliasValue(m.alias ?? '') }}>
                    اسم مستعار
                  </Button>
                  <Button size="small" variant="outlined" startIcon={<AccountBalanceWalletRounded />}
                    onClick={() => setRoleTarget(m)}>
                    حسابدار
                  </Button>
                </Stack>
              )}
              <StatusChip status={m.status} />
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                {m.status === 'pending' && (
                  <>
                    <Button size="small" variant="contained" color="success"
                      onClick={() => act.mutate({ id: m.id, action: 'approve' })}>تأیید</Button>
                    <Button size="small" variant="outlined" color="error"
                      onClick={() => act.mutate({ id: m.id, action: 'reject' })}>رد</Button>
                  </>
                )}
                {m.status === 'active' && (
                  <>
                    <Button size="small" variant="outlined" color="warning"
                      onClick={() => act.mutate({ id: m.id, action: 'suspend' })}>تعلیق</Button>
                    <Button size="small" variant="outlined" color="error"
                      onClick={() => act.mutate({ id: m.id, action: 'terminate' })}>خاتمه</Button>
                  </>
                )}
                {['suspended', 'terminated'].includes(m.status) && (
                  <Button size="small" variant="outlined"
                    onClick={() => act.mutate({ id: m.id, action: 'suspend' })}>فعال‌سازی مجدد</Button>
                )}
              </Stack>
            </CardContent>
          </Card>
        ))}
      </Stack>

      {/* دیالوگ اسم مستعار */}
      <Dialog open={!!aliasTarget} onClose={() => setAliasTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>اسم مستعار عضو</DialogTitle>
        <DialogContent>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.4 }}>
            {aliasTarget?.full_name} — در سفارش‌ها و نظرات با این نام دیده می‌شود.
          </Typography>
          <TextField fullWidth size="small" value={aliasValue} label="اسم مستعار"
            onChange={(e) => setAliasValue(e.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAliasTarget(null)}>انصراف</Button>
          <Button variant="contained" disabled={aliasValue.trim().length < 2 || setAlias.isPending}
            onClick={() => setAlias.mutate()}>ثبت</Button>
        </DialogActions>
      </Dialog>

      {/* دیالوگ نقش حسابدار */}
      <Dialog open={!!roleTarget} onClose={() => setRoleTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>نقش حسابدار برج</DialogTitle>
        <DialogContent>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.4 }}>
            {roleTarget?.full_name} — حسابدار به «مالی برج» و «شارژ ماهانهٔ برج» دسترسی کامل دارد.
          </Typography>
          <TextField select fullWidth size="small" label="عملیات" value="grant"
            onChange={() => undefined}>
            <MenuItem value="grant">تخصیص نقش حسابدار</MenuItem>
            <MenuItem value="revoke">سلب نقش حسابدار</MenuItem>
          </TextField>
          <TextField fullWidth multiline rows={2} sx={{ mt: 1.6 }} label="دلیل (در ممیزی ثبت می‌شود)"
            value={roleReason} onChange={(e) => setRoleReason(e.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRoleTarget(null)}>انصراف</Button>
          <Button variant="contained" color="success" disabled={setFinanceRole.isPending}
            onClick={() => roleTarget && setFinanceRole.mutate({ m: roleTarget, grant: true })}>
            تخصیص
          </Button>
          <Button variant="contained" color="error" disabled={setFinanceRole.isPending}
            onClick={() => roleTarget && setFinanceRole.mutate({ m: roleTarget, grant: false })}>
            سلب
          </Button>
        </DialogActions>
      </Dialog>
      {msg && <Alert severity="success" sx={{ mt: 2 }} onClose={() => setMsg(null)}>{msg}</Alert>}
    </PageContainer>
  )
}
