/** ابرمدیر: یکپارچه‌سازی با زنجیرهٔ تأمین — هم‌گام‌سازی، رخدادها، مغایرت */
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
import { EmptyBox, FaDate, ErrorBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'
import { statusLabel } from '../../lib/format'

interface EventRow {
  id: number
  provider: string
  direction: string
  type: string
  status: string
  attempts: number
  last_error: string | null
  created_at: string
}

interface Reconciliation {
  provider: string
  mappings_by_entity: Record<string, number>
  events_by_status: Record<string, number>
  dead_events: { id: number; type: string; error: string | null; attempts: number }[]
  supply_chain_products: { product_id: number; title: string; cached_available_qty: number | null }[]
}

export default function SuperIntegrationsPage() {
  const queryClient = useQueryClient()
  const [baseUrl, setBaseUrl] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [webhookSecret, setWebhookSecret] = useState('')
  const [msg, setMsg] = useState<string | null>(null)

  const configsQ = useQuery({
    queryKey: ['integration-configs'],
    queryFn: () => api<{ items: { provider: string; base_url: string | null; api_key_masked: string | null; is_active: boolean }[] }>('/admin/integration/configs'),
  })
  const eventsQ = useQuery({
    queryKey: ['integration-events'],
    queryFn: () => api<{ items: EventRow[]; total: number }>('/admin/integration/events?page=1&page_size=50'),
  })
  const reconQ = useQuery({
    queryKey: ['reconciliation'],
    queryFn: () => api<Reconciliation>('/admin/integration/reconciliation'),
  })

  const saveConfig = useMutation({
    mutationFn: () => api('/admin/integration/configs', {
      method: 'PUT',
      body: { provider: 'http', base_url: baseUrl.trim() || undefined, api_key: apiKey || undefined, webhook_secret: webhookSecret || undefined },
    }),
    onSuccess: () => { setMsg('پیکربندی ذخیره شد ✓'); queryClient.invalidateQueries({ queryKey: ['integration-configs'] }) },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const sync = useMutation({
    mutationFn: () => api('/admin/integration/catalog/sync', { body: {} }),
    onSuccess: (r) => { setMsg(`کاتالوگ هم‌گام شد (${(r as { items: number }).items.toLocaleString('fa-IR')} کالا) ✓`); queryClient.invalidateQueries() },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const runJobs = useMutation({
    mutationFn: () => api('/admin/jobs/run-once', { body: { job: 'all' } }),
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  return (
    <PageContainer maxWidth="lg">
      <PageHeader title="یکپارچه‌سازی با زنجیرهٔ تأمین" subtitle="مرجع اصلی موجودی تأمین‌کننده بیرون از بازار است؛ اینجا فقط قرارداد اتصال مدیریت می‌شود." />
      {msg && <Alert severity={msg.endsWith('✓') ? 'success' : 'error'} sx={{ mb: 2 }}>{msg}</Alert>}

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="subtitle1" sx={{ mb: 1.5 }}>پیکربندی تأمین‌کنندهٔ REST (قرارداد docs/integration-contract.md)</Typography>
          <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
            <TextField label="Base URL" value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} dir="ltr"
              placeholder="https://supply.example.com" sx={{ minWidth: 260 }} />
            <TextField label="API Key" value={apiKey} onChange={(e) => setApiKey(e.target.value)} dir="ltr" type="password" sx={{ width: 200 }} />
            <TextField label="Webhook Secret" value={webhookSecret} onChange={(e) => setWebhookSecret(e.target.value)} dir="ltr" type="password" sx={{ width: 200 }} />
            <Button variant="contained" onClick={() => saveConfig.mutate()} disabled={saveConfig.isPending}>
              ذخیرهٔ پیکربندی
            </Button>
            <Button variant="outlined" onClick={() => sync.mutate()} disabled={sync.isPending}>
              هم‌گام‌سازی کاتالوگ
            </Button>
            <Button variant="outlined" onClick={() => runJobs.mutate()} disabled={runJobs.isPending}>
              اجرای jobها (انقضا/Outbox)
            </Button>
          </Stack>
          {configsQ.data && (
            <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
              تأمین‌کنندهٔ پیش‌فرض حالت توسعه: «mock» (شبیه‌ساز داخلی). کلید فعلی http: {configsQ.data.items.find(c => c.provider === 'http')?.api_key_masked ?? 'ثبت نشده'}
            </Typography>
          )}
        </CardContent>
      </Card>

      {reconQ.data && (
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Typography variant="subtitle1" sx={{ mb: 1 }}>گزارش مغایرت ({reconQ.data.provider})</Typography>
            <Typography variant="body2">
              نگاشت‌ها: {Object.entries(reconQ.data.mappings_by_entity).map(([k, v]) => `${k}: ${v.toLocaleString('fa-IR')}`).join(' — ') || '—'}
            </Typography>
            <Typography variant="body2" sx={{ mt: 0.5 }}>
              رخدادها: {Object.entries(reconQ.data.events_by_status).map(([k, v]) => `${statusLabel(k) ?? k}: ${v.toLocaleString('fa-IR')}`).join(' — ') || '—'}
            </Typography>
            {reconQ.data.dead_events.length > 0 && (
              <Alert severity="error" sx={{ mt: 1.5 }}>
                {reconQ.data.dead_events.length.toLocaleString('fa-IR')} رخداد در DLQ — با رسیدگی دستی یا رفع اتصال، دوباره ارسال شود.
              </Alert>
            )}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent>
          <Typography variant="subtitle1" sx={{ mb: 1 }}>رخدادهای اخیر</Typography>
          {eventsQ.isLoading && <LoadingBox />}
          {(eventsQ.data?.items ?? []).length === 0 && <EmptyBox title="رخدادی ثبت نشده" />}
          <Stack spacing={1}>
            {(eventsQ.data?.items ?? []).map((e) => (
              <Stack key={e.id} direction="row" justifyContent="space-between" flexWrap="wrap" gap={1}
                sx={{ borderBottom: 1, borderColor: 'divider', pb: 0.75 }}>
                <Typography variant="body2" dir="ltr">{e.provider} / {e.type}</Typography>
                <Typography variant="caption" color={e.status === 'dead' ? 'error' : 'text.secondary'}>
                  {statusLabel(e.status) ?? e.status} — تلاش {e.attempts.toLocaleString('fa-IR')} — <FaDate value={e.created_at} />
                </Typography>
              </Stack>
            ))}
          </Stack>
        </CardContent>
      </Card>
    </PageContainer>
  )
}
