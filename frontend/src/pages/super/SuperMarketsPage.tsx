/** ابرمدیر: مدیریت سامانه — ساخت برج، انتصاب مدیر برج، آمار کلی */
import Alert from '@mui/material/Alert'
import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import AddBusinessRounded from '@mui/icons-material/AddBusinessRounded'
import PersonAddAltRounded from '@mui/icons-material/PersonAddAltRounded'
import AdminPanelSettingsRounded from '@mui/icons-material/AdminPanelSettingsRounded'
import ApartmentRounded from '@mui/icons-material/ApartmentRounded'
import GroupsRounded from '@mui/icons-material/GroupsRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Market } from '../../api/types'
import { ErrorBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'
import { BRAND } from '../../theme'

interface MarketWithAdmins extends Market {
  active_members: number
  admins: { id: number; phone: string; full_name: string | null }[]
}

interface Message {
  kind: 'success' | 'error'
  text: string
}

const msg = (kind: Message['kind'], text: string): Message => ({ kind, text })

function StatCard({ icon, label, value }: { icon: React.ReactNode; label: string; value: number }) {
  return (
    <Card sx={{ flex: 1, minWidth: 170 }}>
      <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 1.8, py: 2.2 }}>
        <Box sx={{
          width: 46, height: 46, borderRadius: '14px', display: 'flex', alignItems: 'center',
          justifyContent: 'center', bgcolor: 'rgba(15,118,110,0.09)', color: BRAND.tealDark,
        }}>{icon}</Box>
        <Box>
          <Typography variant="h5" fontWeight={800}>{value.toLocaleString('fa-IR')}</Typography>
          <Typography variant="caption" color="text.secondary">{label}</Typography>
        </Box>
      </CardContent>
    </Card>
  )
}

export default function SuperMarketsPage() {
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [address, setAddress] = useState('')
  const [adminPhone, setAdminPhone] = useState('')
  const [targetMarket, setTargetMarket] = useState<number | ''>('')
  const [message, setMessage] = useState<Message | null>(null)

  const q = useQuery({
    queryKey: ['super-markets'],
    queryFn: () => api<{ items: MarketWithAdmins[] }>('/admin/markets'),
  })

  const create = useMutation({
    mutationFn: () => api('/admin/markets', {
      body: { name: name.trim(), code: code.trim(), address: address.trim() || undefined },
    }),
    onSuccess: () => {
      setMessage(msg('success', 'برج جدید ساخته شد ✓ اکنون می‌توانید مدیر آن را منصوب کنید.'))
      setName(''); setCode(''); setAddress('')
      queryClient.invalidateQueries({ queryKey: ['super-markets'] })
    },
    onError: (e) => setMessage(msg('error', e instanceof ApiError ? e.message : 'خطای شبکه')),
  })

  const assignAdmin = useMutation({
    mutationFn: () => api(`/admin/markets/${targetMarket}/admins`, { body: { phone: adminPhone.trim() } }),
    onSuccess: () => {
      setMessage(msg('success', 'مدیر برج منصوب شد ✓ اکنون با شمارهٔ موبایل خود و کد PIN می‌تواند وارد پنل مدیریت برج شود.'))
      setAdminPhone('')
      queryClient.invalidateQueries({ queryKey: ['super-markets'] })
    },
    onError: (e) => setMessage(msg('error', e instanceof ApiError ? e.message : 'خطای شبکه')),
  })

  if (q.isLoading) return <LoadingBox />
  if (q.isError) return <PageContainer><ErrorBox message={String(q.error)} /></PageContainer>

  const markets = q.data!.items
  const totalMembers = markets.reduce((s, m) => s + (m.active_members ?? 0), 0)
  const totalAdmins = markets.reduce((s, m) => s + (m.admins?.length ?? 0), 0)

  return (
    <PageContainer maxWidth="lg">
      <PageHeader
        title="مدیریت سامانه"
        subtitle="ساخت برج‌ها، انتصاب مدیر برج و پایش کل سامانه — فقط برای ابرمدیر"
      />

      {message && <Alert severity={message.kind} sx={{ mb: 2.5 }} onClose={() => setMessage(null)}>{message.text}</Alert>}

      {/* آمار کلی */}
      <Stack direction="row" spacing={2} sx={{ mb: 3, flexWrap: 'wrap', gap: 1.5 }}>
        <StatCard icon={<ApartmentRounded />} label="برج فعال در سامانه" value={markets.length} />
        <StatCard icon={<GroupsRounded />} label="اعضای فعال" value={totalMembers} />
        <StatCard icon={<AdminPanelSettingsRounded />} label="مدیران برج" value={totalAdmins} />
      </Stack>

      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2.2} sx={{ mb: 3.5, alignItems: 'stretch' }}>
        {/* ساخت برج */}
        <Card sx={{ flex: 1.15 }}>
          <CardContent sx={{ p: 3 }}>
            <Stack direction="row" alignItems="center" spacing={1.3} sx={{ mb: 2 }}>
              <Box sx={{
                width: 40, height: 40, borderRadius: '12px', display: 'flex', alignItems: 'center',
                justifyContent: 'center', bgcolor: 'rgba(15,118,110,0.09)', color: BRAND.tealDark,
              }}>
                <AddBusinessRounded />
              </Box>
              <Box>
                <Typography variant="subtitle1">برج جدید</Typography>
                <Typography variant="caption" color="text.secondary">کد عضویت، ورود ساکنان به برج شماست</Typography>
              </Box>
            </Stack>
            <Stack spacing={1.6}>
              <TextField label="نام برج / مجتمع" value={name} onChange={(e) => setName(e.target.value)}
                placeholder="برج نگین" size="small" />
              <Stack direction="row" spacing={1.6}>
                <TextField label="کد عضویت" value={code} onChange={(e) => setCode(e.target.value)}
                  dir="ltr" placeholder="NGIN100" size="small" sx={{ width: 180 }} />
                <TextField label="آدرس (اختیاری)" value={address} onChange={(e) => setAddress(e.target.value)}
                  placeholder="خیابان …" size="small" sx={{ flexGrow: 1 }} />
              </Stack>
              <Button variant="contained" disabled={!name.trim() || !code.trim() || create.isPending}
                onClick={() => create.mutate()} sx={{ alignSelf: 'flex-start', mt: 0.5 }}>
                ساخت برج
              </Button>
            </Stack>
          </CardContent>
        </Card>

        {/* انتصاب مدیر */}
        <Card sx={{ flex: 1 }}>
          <CardContent sx={{ p: 3 }}>
            <Stack direction="row" alignItems="center" spacing={1.3} sx={{ mb: 2 }}>
              <Box sx={{
                width: 40, height: 40, borderRadius: '12px', display: 'flex', alignItems: 'center',
                justifyContent: 'center', bgcolor: 'rgba(217,119,6,0.10)', color: '#92400e',
              }}>
                <PersonAddAltRounded />
              </Box>
              <Box>
                <Typography variant="subtitle1">انتصاب مدیر برج</Typography>
                <Typography variant="caption" color="text.secondary">مدیر با OTP ورود می‌کند و PIN دوم تنظیم می‌کند</Typography>
              </Box>
            </Stack>
            <Stack spacing={1.6}>
              <TextField
                select size="small" label="برج هدف" value={targetMarket}
                onChange={(e) => setTargetMarket(e.target.value === '' ? '' : Number(e.target.value))}
                SelectProps={{ native: true }} sx={{ bgcolor: 'rgba(15,118,110,0.03)', borderRadius: '12px' }}>
                <option value="">— انتخاب کنید —</option>
                {markets.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
              </TextField>
              <TextField label="موبایل مدیر" value={adminPhone} onChange={(e) => setAdminPhone(e.target.value)}
                dir="ltr" placeholder="09xxxxxxxxx" size="small" />
              <Button variant="contained" disabled={!targetMarket || !adminPhone.trim() || assignAdmin.isPending}
                onClick={() => assignAdmin.mutate()} sx={{ alignSelf: 'flex-start', mt: 0.5 }}>
                انتصاب مدیر
              </Button>
              <Typography variant="caption" color="text.secondary" sx={{ lineHeight: 1.8 }}>
                اگر کاربر با این شماره وجود نداشته باشد، به‌طور خودکار ساخته می‌شود؛ سپس مدیر با کد یک‌بارمصرف وارد پنل «مدیریت برج» می‌شود.
              </Typography>
            </Stack>
          </CardContent>
        </Card>
      </Stack>

      {/* فهرست برج‌ها */}
      <Typography variant="subtitle1" sx={{ mb: 1.5 }}>برج‌های سامانه</Typography>
      <Stack spacing={1.8}>
        {markets.length === 0 && (
          <Card><CardContent sx={{ py: 5, textAlign: 'center', color: 'text.secondary' }}>
            هنوز برجی ساخته نشده — با فرم بالا نخستین برج را بسازید.
          </CardContent></Card>
        )}
        {markets.map((m) => (
          <Card key={m.id} sx={{ transition: 'transform .18s ease', '&:hover': { transform: 'translateY(-2px)' } }}>
            <CardContent sx={{ display: 'flex', gap: 2.2, flexWrap: 'wrap', alignItems: 'center', py: 2.2 }}>
              <Avatar variant="rounded" sx={{
                width: 48, height: 48, borderRadius: '14px', fontWeight: 800,
                background: BRAND.gradientSoft, color: BRAND.tealDark, border: '1px solid rgba(15,118,110,0.18)',
              }}>
                {m.name.slice(0, 2)}
              </Avatar>
              <Box sx={{ flexGrow: 1, minWidth: 180 }}>
                <Stack direction="row" alignItems="center" spacing={1.2} flexWrap="wrap" useFlexGap>
                  <Typography fontWeight={800}>{m.name}</Typography>
                  <Chip size="small" dir="ltr" label={m.code} sx={{
                    bgcolor: 'rgba(15,118,110,0.08)', color: BRAND.tealDark, fontFamily: 'monospace', fontWeight: 800,
                  }} />
                </Stack>
                {m.address && <Typography variant="caption" color="text.secondary">{m.address}</Typography>}
              </Box>
              <Box sx={{ textAlign: 'center', minWidth: 80 }}>
                <Typography variant="subtitle1" fontWeight={800}>{(m.active_members ?? 0).toLocaleString('fa-IR')}</Typography>
                <Typography variant="caption" color="text.secondary">عضو فعال</Typography>
              </Box>
              <Box sx={{ minWidth: 210 }}>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.6 }}>
                  مدیران برج:
                </Typography>
                {(m.admins?.length ?? 0) === 0 ? (
                  <Typography variant="caption" color="warning.main" sx={{ fontWeight: 700 }}>
                    بدون مدیر — انتصاب دهید
                  </Typography>
                ) : (
                  <Stack direction="row" spacing={0.8} flexWrap="wrap" useFlexGap>
                    {m.admins.map((a) => (
                      <Chip key={a.id} size="small" sx={{ bgcolor: 'rgba(217,119,6,0.09)', color: '#92400e' }}
                        label={`${a.full_name ?? a.phone} — ${a.phone}`} dir="ltr" />
                    ))}
                  </Stack>
                )}
              </Box>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </PageContainer>
  )
}
