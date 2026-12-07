/** درخواست فروشندگی — تأیید دو سطحی: صلاحیت فروشنده + سبد محصولات */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import { PageContainer, PageHeader, StatusChip } from '../../components/common'
import { useAuth } from '../../state/auth'

interface ProfileInfo {
  id: number
  display_name: string
  description: string | null
  status: string
  note: string | null
  submitted_at: string | null
  proposed_categories: string[] | null
  working_hours: Record<string, string> | null
}

export default function ApplyPage() {
  const { activeMarket } = useAuth()
  const [displayName, setDisplayName] = useState('')
  const [description, setDescription] = useState('')
  const [cats, setCats] = useState('')
  const [hoursStart, setHoursStart] = useState('08:00')
  const [hoursEnd, setHoursEnd] = useState('22:00')
  const [msg, setMsg] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['seller-profile', activeMarket?.market_id],
    queryFn: () => api<{ profile: ProfileInfo | null }>(`/markets/${activeMarket?.market_id}/seller/profile`),
    enabled: !!activeMarket,
  })

  const submit = useMutation({
    mutationFn: () => api(`/markets/${activeMarket?.market_id}/seller-applications`, {
      body: {
        display_name: displayName.trim(),
        description: description.trim() || undefined,
        proposed_categories: cats.split('،').map((c) => c.trim()).filter(Boolean),
        delivery_methods: ['door', 'lobby'],
        working_hours: { start: hoursStart, end: hoursEnd },
        settlement_info: {},
      },
    }),
    onSuccess: async () => {
      setMsg('درخواست شما ثبت شد و در انتظار تأیید مدیریت برج است ✓')
      await q.refetch()
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const profile = q.data?.profile

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="درخواست فروشندگی" subtitle="پس از تأیید صلاحیت، مجوز دسته‌های محصولات شما جداگانه تعیین می‌شود." />

      {profile && (
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap" gap={1}>
              <Typography fontWeight={700}>{profile.display_name}</Typography>
              <StatusChip status={profile.status} />
            </Stack>
            {profile.proposed_categories && (
              <Stack direction="row" spacing={1} sx={{ mt: 1 }}>
                {profile.proposed_categories.map((c) => <Chip key={c} label={c} size="small" variant="outlined" />)}
              </Stack>
            )}
            {profile.note && <Alert severity="info" sx={{ mt: 1.5 }}>توضیح مدیریت: {profile.note}</Alert>}
          </CardContent>
        </Card>
      )}

      {(!profile || profile.status === 'rejected') ? (
        <Card>
          <CardContent>
            <form onSubmit={(e) => { e.preventDefault(); submit.mutate() }}>
              <Stack spacing={2}>
                <TextField label="نام نمایشی فروشگاه" value={displayName} onChange={(e) => setDisplayName(e.target.value)} required
                  placeholder="مثال: فروشگاه واحد ۱۲" />
                <TextField label="توضیح فعالیت" value={description} onChange={(e) => setDescription(e.target.value)} multiline rows={2} />
                <TextField label="دسته‌های پیشنهادی (با «،» جدا کنید)" value={cats} onChange={(e) => setCats(e.target.value)} required
                  placeholder="خواربار، میوه و سبزیجات" />
                <Stack direction="row" spacing={2}>
                  <TextField label="شروع فعالیت" type="time" value={hoursStart} onChange={(e) => setHoursStart(e.target.value)}
                    dir="ltr" sx={{ width: 150 }} />
                  <TextField label="پایان فعالیت" type="time" value={hoursEnd} onChange={(e) => setHoursEnd(e.target.value)}
                    dir="ltr" sx={{ width: 150 }} />
                </Stack>
                <Button type="submit" variant="contained" disabled={submit.isPending}>ارسال برای تأیید</Button>
              </Stack>
            </form>
            {msg && <Alert severity={msg.endsWith('✓') ? 'success' : 'error'} sx={{ mt: 2 }}>{msg}</Alert>}
          </CardContent>
        </Card>
      ) : (
        <Alert severity={profile.status === 'approved' ? 'success' : 'info'}>
          درخواست شما در وضعیت «{profile.status === 'approved' ? 'تأییدشده' : 'در انتظار بررسی'}» است.
          {profile.status === 'approved' && ' حالا می‌توانید از «عرضه‌های من» محصولات را ثبت و برای تأیید ارسال کنید.'}
        </Alert>
      )}
    </PageContainer>
  )
}
