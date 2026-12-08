/** مرکز رفاه و خرید تجمیعی برج — کمپین‌ها، مشارکت، پرداخت و پنل مسئول خرید */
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
import LinearProgress from '@mui/material/LinearProgress'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { EmptyBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'

const STATUS_FA: Record<string, string> = {
  draft: 'پیش‌نویس', collecting: 'جمع‌آوری تقاضا', evaluating: 'ارزیابی استعلام‌ها',
  approved: 'تأییدشده', ordering: 'ثبت تعهد و پرداخت', fulfilled: 'تحقق‌یافته',
  cancelled: 'لغوشده (بازگشت وجوه)',
}

interface Campaign { id: number; campaign_number: string; title: string; description?: string; model: string; status: string; min_quota: number; quota_progress: number; max_qty?: number; deadline_at?: string; unit_price_rials: number; delivery_fee_rials: number; tower_fee_rials: number; delivery_at?: string; cancel_refund_policy?: string; quality_terms?: string; price_change_policy?: string; shortage_policy?: string; benefit_note?: string; conflict_disclosure?: string; supplier_name?: string; selection_reason?: string; my_commitment?: { qty: number; paid: boolean; refunded?: boolean } | null }

const fa = (n: number) => n.toLocaleString('fa-IR')

export default function WelfarePage() {
  const { activeMarketId, rolesForMarket } = useAuth()
  const mid = activeMarketId
  const qc = useQueryClient()
  const [snack, setSnack] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [openNew, setOpenNew] = useState(false)
  const roles = mid ? rolesForMarket(mid) : []
  const isOfficer = roles.some((r) => ['market_admin', 'welfare_manager'].includes(r))

  const q = useQuery({
    queryKey: ['welfare', mid],
    queryFn: () => api<{ items: Campaign[] }>(`/markets/${mid}/welfare-campaigns`),
    enabled: !!mid,
  })
  const notify = (m: string) => { setSnack(m); setErr(null); qc.invalidateQueries() }
  const fail = (e: unknown) => setErr((e as Error).message)
  const act = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: Record<string, unknown> }) =>
      api(path, { method: 'POST', body: body ?? {} }),
    onSuccess: () => notify('انجام شد'),
    onError: fail,
  })

  return (
    <PageContainer>
      <PageHeader title="مرکز رفاه و خرید تجمیعی برج" />
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        مشارکت غیرالزام‌آور است؛ تا حد نصاب، وجه در حساب کمپین (جدا از درآمد برج) نگه‌داری می‌شود و در صورت نرسیدن به حد نصاب طبق شرایط اعلام‌شده برمی‌گردد. سهم مصوب برج شفاف است.
      </Typography>
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {snack && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSnack(null)}>{snack}</Alert>}
      {isOfficer && (
        <Button variant="contained" sx={{ mb: 2 }} onClick={() => setOpenNew(true)}>
          کمپین جدید (مسئول خرید تجمیعی)
        </Button>
      )}
      {q.isLoading && <LoadingBox />}
      {q.data?.items.length === 0 && <EmptyBox title="هنوز کمپینی تعریف نشده است" />}
      <Stack spacing={2}>
        {q.data?.items.map((c) => {
          const pct = Math.min(100, Math.round((c.quota_progress / Math.max(1, c.min_quota)) * 100))
          return (
            <Card key={c.id}>
              <CardContent>
                <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" sx={{ mb: 1 }}>
                  <Chip size="small" label={c.campaign_number} />
                  <Typography variant="subtitle1" fontWeight={700} sx={{ flex: 1 }}>{c.title}</Typography>
                  <Chip size="small" color={c.status === 'cancelled' ? 'error' : c.status === 'fulfilled' ? 'success' : 'info'}
                    label={STATUS_FA[c.status] ?? c.status} />
                </Stack>
                {c.description && <Typography variant="body2" color="text.secondary">{c.description}</Typography>}
                <Stack direction="row" spacing={2} flexWrap="wrap" sx={{ my: 1 }}>
                  <Chip size="small" label={`قیمت: ${fa(c.unit_price_rials)} ریال`} />
                  {c.delivery_fee_rials > 0 && <Chip size="small" label={`حمل: ${fa(c.delivery_fee_rials)} ریال`} />}
                  <Chip size="small" label={`سهم برج: ${fa(c.tower_fee_rials)} ریال`} />
                  {c.supplier_name && <Chip size="small" label={`تأمین‌کننده: ${c.supplier_name}`} />}
                </Stack>
                <Box sx={{ mb: 1 }}>
                  <LinearProgress variant="determinate" value={pct} sx={{ height: 8, borderRadius: 4 }} />
                  <Typography variant="caption" color="text.secondary">
                    تحقق حد نصاب: {fa(c.quota_progress)} از {fa(c.min_quota)} — بدون نمایش نام مشارکت‌کنندگان
                  </Typography>
                </Box>
                {c.cancel_refund_policy && (
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                    لغو/بازپرداخت: {c.cancel_refund_policy} — کیفیت: {c.quality_terms ?? '—'}
                  </Typography>
                )}
                {c.selection_reason && (
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                    دلیل انتخاب تأمین‌کننده: {c.selection_reason}
                  </Typography>
                )}
                {c.conflict_disclosure && (
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                    افشای منافع: {c.conflict_disclosure}
                  </Typography>
                )}
                <Stack direction="row" spacing={1} sx={{ mt: 1.5 }} flexWrap="wrap">
                  {['collecting', 'ordering'].includes(c.status) && !c.my_commitment && (
                    <CommitButtons cid={c.id} onDone={() => notify('مشارکت ثبت شد')}
                      onError={fail} busy={act.isPending} />
                  )}
                  {c.my_commitment && !c.my_commitment.paid && c.status === 'ordering' && (
                    <Button size="small" variant="contained"
                      onClick={() => act.mutate({ path: `/markets/${mid}/welfare-campaigns/${c.id}/pay` })}>
                      پرداخت مشارکت ({fa(c.my_commitment.qty * (c.unit_price_rials + c.delivery_fee_rials))} ریال)
                    </Button>
                  )}
                  {c.my_commitment?.paid && !c.my_commitment.refunded && (
                    <Chip size="small" color="success" label="پرداخت شما ثبت شد" />
                  )}
                  {c.my_commitment?.refunded && <Chip size="small" label="وجه شما بازگشت داده شد" />}
                  {isOfficer && c.status === 'ordering' && (
                    <Button size="small" variant="outlined"
                      onClick={() => act.mutate({ path: `/markets/${mid}/welfare-campaigns/${c.id}/cancel-unmet` })}>
                      لغو به‌دلیل حد نصاب ناتمام
                    </Button>
                  )}
                  {isOfficer && c.status === 'ordering' && (
                    <GoodsReceipt cid={c.id} onDone={() => notify('دریافت کالا ثبت شد')}
                      onError={fail} busy={act.isPending} />
                  )}
                </Stack>
              </CardContent>
            </Card>
          )
        })}
      </Stack>

      <NewCampaignDialog open={openNew} onClose={() => setOpenNew(false)} busy={act.isPending}
        onSubmit={(b) => act.mutate({ path: `/markets/${mid}/welfare-campaigns`, body: b })} />
    </PageContainer>
  )

  function CommitButtons({ cid, onDone, onError, busy }: { cid: number; onDone: () => void; onError: (e: unknown) => void; busy: boolean }) {
    const [qty, setQty] = useState('1')
    return (
      <Stack direction="row" spacing={1} alignItems="center">
        <TextField size="small" label="تعداد" value={qty} sx={{ width: 90 }}
          onChange={(e) => setQty(e.target.value.replace(/\D/g, ''))} />
        <Button size="small" variant="contained"
          onClick={() => api(`/markets/${mid}/welfare-campaigns/${cid}/commit`,
            { method: 'POST', body: { qty: Number(qty || 0) } }).then(onDone).catch(onError)}>
          مشارکت
        </Button>
      </Stack>
    )
  }

  function GoodsReceipt({ cid, onDone, onError, busy }: { cid: number; onDone: () => void; onError: (e: unknown) => void; busy: boolean }) {
    const [exp, setExp] = useState(''); const [got, setGot] = useState(''); const [batch, setBatch] = useState('')
    return (
      <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
        <TextField size="small" label="مورد انتظار" value={exp} sx={{ width: 110 }}
          onChange={(e) => setExp(e.target.value.replace(/\D/g, ''))} />
        <TextField size="small" label="دریافتی" value={got} sx={{ width: 110 }}
          onChange={(e) => setGot(e.target.value.replace(/\D/g, ''))} />
        <TextField size="small" label="بچ/لات" value={batch} sx={{ width: 120 }}
          onChange={(e) => setBatch(e.target.value)} />
        <Button size="small" variant="outlined"
          onClick={() => api(`/markets/${mid}/welfare-campaigns/${cid}/goods-receipt`, {
            method: 'POST',
            body: { qty_expected: Number(exp || 0), qty_received: Number(got || 0), batch_ref: batch || null },
          }).then(onDone).catch(onError)}>
          ثبت دریافت کالا
        </Button>
      </Stack>
    )
  }
}

function NewCampaignDialog({ open, onClose, onSubmit, busy }: {
  open: boolean; onClose: () => void; onSubmit: (b: Record<string, unknown>) => void; busy: boolean
}) {
  const [f, setF] = useState({
    title: '', model: 'pre_order', min_quota: '2', unit_price_rials: '', tower_fee_rials: '0',
    delivery_fee_rials: '0', deadline_hours: '48', cancel_refund_policy: '', quality_terms: '',
    price_change_policy: 'تغییر قیمت بدون رضایت مشارکت‌کنندگان اجرا نمی‌شود',
    shortage_policy: 'بازپرداخت اقلام کسری', benefit_note: '',
  })
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value })
  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>کمپین خرید تجمیعی جدید</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={1.4} sx={{ mt: 0.5 }}>
          <TextField size="small" label="عنوان" value={f.title} onChange={set('title')} />
          <TextField select size="small" label="مدل" value={f.model} onChange={set('model')}>
            <MenuItem value="pre_order">پیش‌سفارش بدون موجودی</MenuItem>
            <MenuItem value="direct_discount">قرارداد تخفیف مستقیم</MenuItem>
          </TextField>
          <Stack direction="row" spacing={1}>
            <TextField size="small" label="حد نصاب" value={f.min_quota} onChange={set('min_quota')} sx={{ flex: 1 }} />
            <TextField size="small" label="مهلت (ساعت)" value={f.deadline_hours} onChange={set('deadline_hours')} sx={{ flex: 1 }} />
          </Stack>
          <Stack direction="row" spacing={1}>
            <TextField size="small" label="قیمت واحد (ریال)" value={f.unit_price_rials} onChange={set('unit_price_rials')} sx={{ flex: 1 }} />
            <TextField size="small" label="سهم برج (ریال)" value={f.tower_fee_rials} onChange={set('tower_fee_rials')} sx={{ flex: 1 }} />
          </Stack>
          <TextField size="small" label="قواعد لغو و بازپرداخت" value={f.cancel_refund_policy} onChange={set('cancel_refund_policy')} />
          <TextField size="small" label="شرایط کیفیت/مرجوعی" value={f.quality_terms} onChange={set('quality_terms')} />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>انصراف</Button>
        <Button variant="contained"
          disabled={!f.title || !f.unit_price_rials}
          onClick={() => onSubmit({
            title: f.title, model: f.model, min_quota: Number(f.min_quota),
            unit_price_rials: Number(f.unit_price_rials), tower_fee_rials: Number(f.tower_fee_rials),
            delivery_fee_rials: Number(f.delivery_fee_rials), deadline_hours: Number(f.deadline_hours),
            cancel_refund_policy: f.cancel_refund_policy || null, quality_terms: f.quality_terms || null,
            price_change_policy: f.price_change_policy || null, shortage_policy: f.shortage_policy || null,
            benefit_note: f.benefit_note || null,
          })}>ایجاد کمپین</Button>
      </DialogActions>
    </Dialog>
  )
}
