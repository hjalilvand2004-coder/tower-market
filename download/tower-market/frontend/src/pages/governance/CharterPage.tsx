/** منشور رفتار و مقررات نسخه‌دار — پذیرش پیش از اولین خرید و پیش از فعال شدن فروشندگی */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Chip from '@mui/material/Chip'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { LoadingBox, PageContainer, PageHeader } from '../../components/common'

const SCOPE_FA: Record<string, string> = {
  conduct: 'منشور رفتار بازار', financial: 'مقررات مالی و بازپرداخت',
  cancellation: 'مقررات لغو سفارش', welfare: 'مقررات مرکز رفاه',
}

interface Missing { scope: string; policy_version_id: number; title: string; version_label: string }
interface PolicyItem { id: number; scope: string; title: string; version_label: string; content: string }

export default function CharterPage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [err, setErr] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)

  const statusQ = useQuery({
    queryKey: ['policy-status', mid],
    queryFn: () => api<{ missing: Missing[] }>(`/markets/${mid}/policies/status`),
    enabled: !!mid,
  })
  const policiesQ = useQuery({
    queryKey: ['policies', mid],
    queryFn: () => api<{ items: PolicyItem[] }>(`/markets/${mid}/policies`),
    enabled: !!mid,
  })

  const accept = useMutation({
    mutationFn: (ids: number[]) => api(`/markets/${mid}/policies/accept`, { method: 'POST', body: { version_ids: ids } }),
    onSuccess: () => { setOk('پذیرش ثبت شد — از این پس خرید و فروشندگی برای شما فعال است.'); setErr(null); qc.invalidateQueries({ queryKey: ['policy-status', mid] }) },
    onError: (e) => setErr((e as Error).message),
  })

  if (!mid) return <PageContainer>
      <PageHeader title="منشور بازار" /><LoadingBox /></PageContainer>

  const missing = statusQ.data?.missing ?? []
  const missingIds = missing.map((m) => m.policy_version_id)

  return (
    <PageContainer>
      <PageHeader title="منشور رفتار و مقررات بازار" />
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        عضویت در بازار و خرید از آن کاملاً اختیاری است. پیش از اولین خرید و پیش از فعال شدن فروشندگی،
        نسخهٔ فعال مقررات مرتبط پذیرفته می‌شود؛ تغییر نسخهٔ بعدی به‌طور خودکار بر سفارش‌های قبلی اعمال نمی‌شود.
      </Typography>
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setOk(null)}>{ok}</Alert>}
      {statusQ.isLoading && <LoadingBox />}

      {missing.length > 0 && (
        <Alert severity="warning" sx={{ mb: 2 }}
          action={<Button color="inherit" size="small"
            onClick={() => accept.mutate(missingIds)}>پذیرش همه</Button>}>
          {missing.length} مقررات فعال هنوز پذیرفته نشده است — تا پذیرش، ثبت سفارش جدید ممکن نیست.
        </Alert>
      )}
      {missing.length === 0 && statusQ.data && (
        <Alert severity="success" sx={{ mb: 2 }}>همهٔ مقررات فعال را پذیرفته‌اید ✓</Alert>
      )}

      <Stack spacing={1.6}>
        {policiesQ.data?.items.map((p) => (
          <Card key={p.id}>
            <CardContent>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
                <Chip size="small" label={SCOPE_FA[p.scope] ?? p.scope} color="primary" variant="outlined" />
                <Chip size="small" label={`نسخهٔ ${p.version_label}`} />
                {missingIds.includes(p.id) && <Chip size="small" color="warning" label="پذیرفته نشده" />}
                <Typography variant="subtitle2" sx={{ flex: 1 }}>{p.title}</Typography>
                {!missingIds.includes(p.id) && (
                  <Button size="small" variant="outlined"
                    onClick={() => accept.mutate([p.id])}>
                    ثبت پذیرش نسخهٔ فعلی
                  </Button>
                )}
              </Stack>
              <Box sx={{ bgcolor: 'action.hover', borderRadius: 2, p: 1.6, whiteSpace: 'pre-wrap' }}>
                <Typography variant="body2">{p.content}</Typography>
              </Box>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </PageContainer>
  )
}
