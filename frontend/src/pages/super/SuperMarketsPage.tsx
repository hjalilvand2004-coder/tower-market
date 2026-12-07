/** ابرمدیر: مدیریت بازارها و مدیران برج */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Market } from '../../api/types'
import { ErrorBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'

export default function SuperMarketsPage() {
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [code, setAddress] = useState('')
  const [adminPhone, setAdminPhone] = useState('')
  const [targetMarket, setTargetMarket] = useState('')
  const [msg, setMsg] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['super-markets'],
    queryFn: () => api<{ items: Market[] }>('/admin/markets'),
  })

  const create = useMutation({
    mutationFn: () => api('/admin/markets', { body: { name: name.trim(), code: code.trim() } }),
    onSuccess: () => { setMsg('بازار ساخته شد ✓'); queryClient.invalidateQueries({ queryKey: ['super-markets'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const assignAdmin = useMutation({
    mutationFn: () => api(`/admin/markets/${targetMarket}/admins`, { body: { phone: adminPhone.trim() } }),
    onSuccess: () => { setMsg('مدیر برج منصوب شد ✓') },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="مدیریت سامانه" subtitle="ساخت بازار برج‌ها و انتصاب مدیران" />
      {msg && <Alert severity={msg.endsWith('✓') ? 'success' : 'error'} sx={{ mb: 2 }}>{msg}</Alert>}

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="subtitle1" sx={{ mb: 1.5 }}>بازار جدید</Typography>
          <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
            <TextField label="نام برج/مجتمع" value={name} onChange={(e) => setName(e.target.value)} sx={{ minWidth: 240 }} />
            <TextField label="کد عضویت" value={code} onChange={(e) => setAddress(e.target.value)} dir="ltr"
              placeholder="NGIN100" sx={{ width: 160 }} />
            <Button variant="contained" disabled={!name.trim() || !code.trim() || create.isPending}
              onClick={() => create.mutate()}>
              ساخت بازار
            </Button>
          </Stack>
        </CardContent>
      </Card>

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="subtitle1" sx={{ mb: 1.5 }}>انتصاب مدیر برج</Typography>
          <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
            <TextField select label="بازار" value={targetMarket} onChange={(e) => setTargetMarket(e.target.value)}
              SelectProps={{ native: true }} sx={{ minWidth: 220 }}>
              <option value="">—</option>
              {q.data!.items.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
            </TextField>
            <TextField label="موبایل مدیر" value={adminPhone} onChange={(e) => setAdminPhone(e.target.value)}
              dir="ltr" placeholder="09xxxxxxxxx" sx={{ width: 180 }} />
            <Button variant="contained" disabled={!targetMarket || !adminPhone.trim() || assignAdmin.isPending}
              onClick={() => assignAdmin.mutate()}>
              انتصاب
            </Button>
          </Stack>
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
            اگر کاربر وجود نداشته باشد ساخته می‌شود؛ مدیر با OTP ورود می‌کند و می‌تواند PIN دوم تنظیم کند.
          </Typography>
        </CardContent>
      </Card>

      <Typography variant="subtitle1" sx={{ mb: 1 }}>بازارها</Typography>
      <Stack spacing={1}>
        {q.data!.items.map((m) => (
          <Card key={m.id}>
            <CardContent sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center', py: 1.5 }}>
              <Typography fontWeight={700} sx={{ flexGrow: 1 }}>{m.name}</Typography>
              <Typography variant="body2" dir="ltr">{m.code}</Typography>
              <Typography variant="body2" color="text.secondary">
                {(m.active_members ?? 0).toLocaleString('fa-IR')} عضو فعال
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </PageContainer>
  )
}
