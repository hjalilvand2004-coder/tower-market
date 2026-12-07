/** عضویت در برج‌ها: ثبت درخواست با کد، پیگیری وضعیت، انتخاب برج فعال */
import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { Membership, User } from '../../api/types'
import { FaDate, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { useAuth } from '../../state/auth'

export default function JoinPage() {
  const { user, memberships, selectMarket, activeMarketId, refresh } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [fullName, setFullName] = useState('')
  const [unit, setUnit] = useState('')
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(null)

  const meQuery = useQuery({
    queryKey: ['me'],
    queryFn: () => api<{ user: User }>('/me'),
    enabled: !user,
  })

  const requestMutation = useMutation({
    mutationFn: async () => {
      // عضویت با کد برج
      return api<Membership>(`/me/membership-requests/by-code?code=${encodeURIComponent(code.trim())}`, {
        body: { full_name: fullName.trim(), unit_number: unit.trim() || undefined },
      })
    },
    onSuccess: async () => {
      setError(null)
      await refresh()
    },
    onError: (e) => setError(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const submit = (e: React.FormEvent) => {
    e.preventDefault()
    requestMutation.mutate()
  }

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="عضویت در برج‌ها" subtitle="با کد عضویت برج، درخواست عضویت ثبت کنید؛ تأیید با مدیریت برج است." />

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <form onSubmit={submit}>
            <Stack spacing={2} direction={{ xs: 'column', sm: 'row' }} useFlexGap flexWrap="wrap">
              <TextField label="نام و نام خانوادگی" value={fullName} onChange={(e) => setFullName(e.target.value)}
                required sx={{ flexGrow: 1 }} />
              <TextField label="شماره واحد" value={unit} onChange={(e) => setUnit(e.target.value)} sx={{ width: 160 }} />
              <TextField label="کد برج" value={code} onChange={(e) => setCode(e.target.value)}
                dir="ltr" placeholder="NGIN100" required sx={{ width: 160 }} />
              <Button type="submit" variant="contained" disabled={requestMutation.isPending}>
                ثبت درخواست
              </Button>
            </Stack>
          </form>
          {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}
          {requestMutation.isSuccess && (
            <Alert severity="success" sx={{ mt: 2 }}>درخواست شما ثبت شد؛ پس از تأیید مدیریت برج، فروشگاه فعال می‌شود.</Alert>
          )}
        </CardContent>
      </Card>

      <Typography variant="subtitle1" sx={{ mb: 1 }}>وضعیت عضویت‌های شما</Typography>
      <Stack spacing={2}>
        {memberships.length === 0 && (
          <Typography color="text.secondary" variant="body2">هنوز عضو برجی نیستید.</Typography>
        )}
        {memberships.map((m) => (
          <Card key={m.id}>
            <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
              <Stack sx={{ flexGrow: 1, minWidth: 200 }}>
                <Typography fontWeight={700}>{m.market_name}</Typography>
                <Typography variant="body2" color="text.secondary">
                  واحد {m.unit_number ?? '—'} — {m.market_code}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  درخواست: <FaDate value={m.requested_at} withTime={false} />
                  {m.note ? ` — ${m.note}` : ''}
                </Typography>
              </Stack>
              <StatusChip status={m.status} />
              {m.status === 'active' && (
                <Button
                  variant={activeMarketId === m.market_id ? 'contained' : 'outlined'}
                  onClick={() => { selectMarket(m.market_id); queryClient.invalidateQueries(); navigate('/market') }}
                >
                  {activeMarketId === m.market_id ? 'در این برج هستید' : 'رفتن به این بازار'}
                </Button>
              )}
            </CardContent>
          </Card>
        ))}
      </Stack>
      {meQuery.isLoading && <Typography color="text.secondary">در حال بارگذاری…</Typography>}
    </PageContainer>
  )
}
