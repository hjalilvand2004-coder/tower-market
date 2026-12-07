/** پشتیبانی کنترل‌شدهٔ سفارش — پیام ساختاریافته، بازخورد امن ۵بعدی، گزارش عدم دریافت */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import Divider from '@mui/material/Divider'
import MenuItem from '@mui/material/MenuItem'
import Slider from '@mui/material/Slider'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Order, SellerOrder } from '../../api/types'

const TEMPLATES = [
  { v: 'when_delivery', l: 'سفارش را چه زمانی تحویل می‌دهید؟' },
  { v: 'damaged', l: 'کالا ناقص است.' },
  { v: 'mismatch', l: 'کالا با مشخصات سفارش مطابقت ندارد.' },
  { v: 'change_delivery_time', l: 'درخواست تغییر زمان تحویل دارم.' },
  { v: 'cancel_request', l: 'درخواست لغو دارم.' },
  { v: 'escalate_support', l: 'برای بررسی موضوع، آن را به پشتیبانی ارجاع می‌دهم.' },
]
const DIMENSIONS = [
  { k: 'match', l: 'مطابقت با مشخصات' }, { k: 'packaging', l: 'کیفیت بسته‌بندی' },
  { k: 'timeliness', l: 'رعایت زمان تحویل' }, { k: 'completeness', l: 'کامل بودن سفارش' },
  { k: 'responsiveness', l: 'کیفیت پاسخ‌گویی' },
]

export default function OrderSupportSection({ sub, order }: { sub: SellerOrder; order: Order }) {
  const qc = useQueryClient()
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [template, setTemplate] = useState('when_delivery')
  const [body, setBody] = useState('')
  const [scores, setScores] = useState<Record<string, number>>(
    Object.fromEntries(DIMENSIONS.map((d) => [d.k, 4])))
  const [note, setNote] = useState('')

  const invalidate = () => qc.invalidateQueries({ queryKey: ['order'] })
  const done = (m: string) => { setMsg(m); setErr(null); invalidate() }
  const fail = (e: unknown) => setErr(e instanceof ApiError ? e.message : 'خطای شبکه')

  const sendMsg = useMutation({
    mutationFn: () => api(`/me/seller-orders/${sub.id}/messages`,
      { body: { template, body: body.trim() || null } }),
    onSuccess: () => { done('پیام ساختاریافته ارسال شد'); setBody('') },
    onError: fail,
  })
  const sendFeedback = useMutation({
    mutationFn: () => api(`/me/seller-orders/${sub.id}/feedback`, { body: { ...scores, note: note.trim() || null } }),
    onSuccess: () => done('بازخورد امن ثبت شد — نام شما منتشر نمی‌شود'),
    onError: fail,
  })
  const reportNotReceived = useMutation({
    mutationFn: () => api(`/me/seller-orders/${sub.id}/not-received`, { body: {} }),
    onSuccess: () => done('گزارش ثبت شد و توسط رسیدگی‌کنندهٔ اختلاف بررسی می‌شود'),
    onError: fail,
  })

  const msgsQ = useQuery({
    queryKey: ['structured-messages', sub.id],
    queryFn: () => api<{ items: { id: number; sender_side: string; label: string; body?: string; created_at: string }[] }>(
      `/me/seller-orders/${sub.id}/messages`),
  })

  return (
    <Box sx={{ mt: 2, border: '1px dashed', borderColor: 'divider', borderRadius: 2, p: 1.6 }}>
      <Typography variant="subtitle2" sx={{ mb: 1 }}>ارتباط کنترل‌شده و پشتیبانی سفارش</Typography>
      {err && <Alert severity="error" sx={{ mb: 1.5 }} onClose={() => setErr(null)}>{err}</Alert>}
      {msg && <Alert severity="success" sx={{ mb: 1.5 }} onClose={() => setMsg(null)}>{msg}</Alert>}

      {/* پیام‌های ساختاریافته */}
      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
        به‌جای گفت‌وگوی آزاد، پیام‌های هدفمند ارسال کنید؛ شمارهٔ تماس و واحد شما منتشر نمی‌شود.
      </Typography>
      <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap alignItems="center">
        <TextField size="small" select sx={{ minWidth: 250 }} value={template}
          onChange={(e) => setTemplate(e.target.value)} SelectProps={{ native: true }}>
          {TEMPLATES.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
        </TextField>
        <TextField size="small" sx={{ flex: 1, minWidth: 160 }} placeholder="توضیح کوتاه (اختیاری)"
          value={body} onChange={(e) => setBody(e.target.value)} />
        <Button size="small" variant="outlined"
          onClick={() => sendMsg.mutate()}>ارسال پیام</Button>
      </Stack>
      {msgsQ.data && msgsQ.data.items.length > 0 && (
        <Stack spacing={0.5} sx={{ mt: 1 }}>
          {msgsQ.data.items.map((m) => (
            <Typography key={m.id} variant="caption" color="text.secondary">
              {m.sender_side === 'buyer' ? 'شما' : 'فروشنده'}: {m.label}{m.body ? ` — ${m.body}` : ''}
            </Typography>
          ))}
        </Stack>
      )}

      <Divider sx={{ my: 1.5 }} />

      {/* گزارش عدم دریافت — کد تحویل فقط اثبات یک اقدام است */}
      {sub.status === 'delivered' && (
        <Stack spacing={0.8}>
          <Alert severity="info" variant="outlined">
            ثبت تحویل با کد، حق اعتراض به کسری، عیب یا عدم تطابق را از بین نمی‌برد؛
            اگر کالا را دریافت نکرده‌اید همین‌جا گزارش دهید.
          </Alert>
          <div>
            <Button size="small" variant="outlined" color="warning" onClick={() => reportNotReceived.mutate()}>
              گزارش «تحویل ثبت شده ولی کالا دریافت نشده»
            </Button>
          </div>
        </Stack>
      )}

      {/* بازخورد ساختاریافتهٔ امن */}
      {sub.status === 'delivered' && (
        <Stack spacing={1} sx={{ mt: 1.5 }}>
          <Typography variant="caption" color="text.secondary">
            بازخورد ساختاریافته — بدون انتشار نام، واحد و شمارهٔ تماس شما (نام مستعار عمومی جدا از هویت رسیدگی است؛
            در جامعهٔ کوچک برج ناشناسی کامل تضمین نمی‌شود).
          </Typography>
          {DIMENSIONS.map((d) => (
            <Stack key={d.k} direction="row" alignItems="center" spacing={1.4}>
              <Typography variant="caption" sx={{ width: 150, flexShrink: 0 }}>{d.l}</Typography>
              <Slider size="small" min={1} max={5} step={1} value={scores[d.k]}
                onChange={(_e, v) => setScores({ ...scores, [d.k]: v as number })}
                marks valueLabelDisplay="auto" sx={{ flex: 1 }} />
            </Stack>
          ))}
          <TextField size="small" multiline minRows={2} label="یادداشت کوتاه (اختیاری)"
            value={note} onChange={(e) => setNote(e.target.value)} />
          <div>
            <Button size="small" variant="contained"
              onClick={() => sendFeedback.mutate()}>ثبت بازخورد امن</Button>
            <Button size="small" href="/disputes" sx={{ mx: 1 }}>
              اختلاف جدی‌تر است؟ پرونده در مرکز اختلاف ثبت کنید
            </Button>
          </div>
        </Stack>
      )}
      {sub.status !== 'delivered' && (
        <Button size="small" href="/disputes" sx={{ mt: 0.5 }}>
          ثبت پروندهٔ اختلاف (در تمام مراحل — حتی قبل از تحویل)
        </Button>
      )}
    </Box>
  )
}
