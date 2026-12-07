/** پروفایل: مشخصات خودم + نقش‌ها + تنظیم PIN مدیر + دعوت به فروشندگی */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { RoleInfo, User } from '../../api/types'
import { PageContainer, PageHeader, StatusChip } from '../../components/common'
import { statusLabel } from '../../lib/format'
import { useAuth } from '../../state/auth'

export default function ProfilePage() {
  const { user, memberships, activeMarket, rolesForMarket } = useAuth()
  const [pin, setPin] = useState('')
  const [msg, setMsg] = useState<string | null>(null)

  const meQuery = useQuery({
    queryKey: ['me-profile'],
    queryFn: () => api<{ user: User; roles: RoleInfo[] }>('/me'),
    enabled: !!user,
  })

  const setPinMutation = useMutation({
    mutationFn: () => api('/me/admin-pin', { body: { pin } }),
    onSuccess: () => { setMsg('PIN مدیر تنظیم شد ✓'); setPin('') },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const roles = activeMarket ? rolesForMarket(activeMarket.market_id) : []

  return (
    <PageContainer maxWidth="sm">
      <PageHeader title="پروفایل" />
      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography fontWeight={700}>{user?.full_name ?? '—'}</Typography>
          <Typography variant="body2" color="text.secondary" dir="ltr">{user?.phone}</Typography>
          <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 1.5 }}>
            {roles.map((r) => <StatusChip key={r} status={r} small />)}
            {user?.is_super_admin && <StatusChip status="market_admin" small />}
          </Stack>
        </CardContent>
      </Card>

      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography variant="subtitle1" sx={{ mb: 1 }}>عضویت‌ها</Typography>
          {memberships.map((m) => (
            <Stack key={m.id} direction="row" justifyContent="space-between" alignItems="center" sx={{ py: 0.75 }}>
              <Typography variant="body2">{m.market_name}</Typography>
              <StatusChip status={m.status} small />
            </Stack>
          ))}
          {memberships.length === 0 && (
            <Typography variant="body2" color="text.secondary">عضویتی ندارید.</Typography>
          )}
        </CardContent>
      </Card>

      {roles.includes('market_admin') && (
        <Card>
          <CardContent>
            <Typography variant="subtitle1" sx={{ mb: 1 }}>PIN مدیر (ورود قوی‌تر)</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              ورود مدیران نیازمند PIN دوم است؛ ۴ تا ۸ رقم انتخاب کنید.
            </Typography>
            <Stack direction="row" spacing={1}>
              <TextField size="small" label="PIN جدید" dir="ltr" type="password"
                value={pin} onChange={(e) => setPin(e.target.value)} />
              <Button variant="contained" disabled={!pin.trim() || setPinMutation.isPending}
                onClick={() => setPinMutation.mutate()}>
                ذخیره
              </Button>
            </Stack>
            {msg && <Alert severity={msg.endsWith('✓') ? 'success' : 'error'} sx={{ mt: 2 }}>{msg}</Alert>}
          </CardContent>
        </Card>
      )}

      {/* دعوت به فروشندگی خرد — فقط برای اعضای فعال بدون نقش فروشنده */}
      {activeMarket && !roles.includes('seller') && (
        <Card sx={{
          mt: 2, background: 'linear-gradient(135deg, rgba(20,184,166,0.10) 0%, rgba(217,119,6,0.07) 100%)',
          border: '1px solid rgba(15,118,110,0.18)',
        }}>
          <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
            <Box sx={{ flexGrow: 1, minWidth: 200 }}>
              <Typography variant="subtitle1" fontWeight={800}>فروشندهٔ خرد شوید</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.4, lineHeight: 1.85 }}>
                محصول یا خدمت خود را در فروشگاه برج عرضه کنید؛ درخواست شما پس از تأیید مدیریت برج فعال می‌شود.
              </Typography>
            </Box>
            <Button variant="contained" href="/apply">ثبت درخواست فروشندگی</Button>
          </CardContent>
        </Card>
      )}
      {meQuery.data && null}
    </PageContainer>
  )
}
