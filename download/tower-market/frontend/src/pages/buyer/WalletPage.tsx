/** کیف پول و اعتبار خرید — کارت رویایی موجودی، شارژ (تبدیل پول به اعتبار)، خرید اعتباری و تراکنش‌ها (v1.10) */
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
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import AccountBalanceWalletRounded from '@mui/icons-material/AccountBalanceWalletRounded'
import ArrowDownwardRounded from '@mui/icons-material/ArrowDownwardRounded'
import ArrowUpwardRounded from '@mui/icons-material/ArrowUpwardRounded'
import CreditScoreRounded from '@mui/icons-material/CreditScoreRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { EmptyBox, LoadingBox, PageContainer, PageHeader } from '../../components/common'
import { BRAND } from '../../theme'

interface WalletInfo {
  id: number; balance_rials: number; credit_limit_rials: number
  credit_used_rials: number; credit_available_rials: number
  status: string; status_note: string | null
}
interface Tx {
  id: number; kind: string; kind_label: string; direction: 'in' | 'out'
  amount_rials: number; balance_after: number; credit_used_after: number
  order_id: number | null; note: string | null; created_at: string
}
interface WalletResponse {
  wallet: WalletInfo; transactions: Tx[]
  limits: { min_topup_rials: number; max_topup_rials: number }
  notes: string[]
}

const PRESETS = [200_000, 500_000, 1_000_000, 2_000_000]

function toman(rials: number | null | undefined): string {
  if (rials == null) return '—'
  return `${rials.toLocaleString('fa-IR')} تومان`
}

/** کارت اصلی رویایی — گرادیان سه‌رنگ شناور با ستاره‌ها */
function DreamyBalanceCard({ w }: { w: WalletInfo }) {
  const frozen = w.status !== 'active'
  return (
    <Card sx={{
      position: 'relative', overflow: 'hidden', borderRadius: '24px',
      background: 'linear-gradient(128deg, #4c1d95 0%, #7c3aed 42%, #db2777 88%)',
      color: '#fff', border: 'none',
      boxShadow: '0 18px 50px rgba(124,58,237,0.35)',
      animation: 'fadeUp .4s ease',
    }}>
      {/* هاله‌های شناور رویایی */}
      <Box sx={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
        <Box sx={{
          position: 'absolute', width: 260, height: 260, borderRadius: '50%',
          top: -90, left: -60, background: 'radial-gradient(circle, rgba(255,255,255,0.16) 0%, transparent 68%)',
          animation: 'auroraDrift 12s ease-in-out infinite',
        }} />
        <Box sx={{
          position: 'absolute', width: 220, height: 220, borderRadius: '50%',
          bottom: -80, right: -40, background: 'radial-gradient(circle, rgba(251,191,36,0.14) 0%, transparent 66%)',
          animation: 'auroraDrift 15s ease-in-out infinite reverse',
        }} />
        {[[22, 18], [70, 34], [44, 62], [86, 78], [12, 82]].map(([x, y], i) => (
          <Box key={i} sx={{
            position: 'absolute', left: `${x}%`, top: `${y}%`, width: 3, height: 3,
            borderRadius: '50%', bgcolor: 'rgba(255,255,255,0.8)',
            animation: `glowPulse ${2.4 + i * 0.7}s ease-in-out infinite`,
          }} />
        ))}
      </Box>
      <CardContent sx={{ position: 'relative', py: 3.2, px: { xs: 2.4, md: 3.6 } }}>
        <Stack direction="row" alignItems="center" spacing={1.2} sx={{ mb: 1.6 }}>
          <AccountBalanceWalletRounded sx={{ fontSize: 22, opacity: 0.9 }} />
          <Typography variant="body2" sx={{ opacity: 0.85, fontWeight: 600 }}>موجودی کیف پول — اعتبار قابل‌خرید شما</Typography>
          {frozen && <Chip size="small" label="موقتاً منجمد" sx={{ bgcolor: 'rgba(255,255,255,0.2)', color: '#fff' }} />}
        </Stack>
        <Typography sx={{
          fontSize: { xs: '1.85rem', md: '2.3rem' }, fontWeight: 700, letterSpacing: -0.5,
          textShadow: '0 2px 18px rgba(0,0,0,0.25)', lineHeight: 1.3,
        }}>
          {toman(w.balance_rials)}
        </Typography>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={{ xs: 1, sm: 3 }} sx={{ mt: 2.6 }}>
          <Box sx={{ flex: 1, p: 1.6, borderRadius: 3, bgcolor: 'rgba(255,255,255,0.12)', backdropFilter: 'blur(8px)' }}>
            <Typography variant="caption" sx={{ opacity: 0.8 }}>سقف خرید اعتباری</Typography>
            <Typography variant="body1" fontWeight={700}>{toman(w.credit_limit_rials)}</Typography>
          </Box>
          <Box sx={{ flex: 1, p: 1.6, borderRadius: 3, bgcolor: 'rgba(255,255,255,0.12)', backdropFilter: 'blur(8px)' }}>
            <Typography variant="caption" sx={{ opacity: 0.8 }}>اعتبار مصرف‌شده</Typography>
            <Typography variant="body1" fontWeight={700}>{toman(w.credit_used_rials)}</Typography>
          </Box>
          <Box sx={{ flex: 1, p: 1.6, borderRadius: 3, bgcolor: 'rgba(255,255,255,0.16)', backdropFilter: 'blur(8px)' }}>
            <Typography variant="caption" sx={{ opacity: 0.8 }}>اعتبار در دسترس</Typography>
            <Typography variant="body1" fontWeight={700} sx={{ color: '#fde68a' }}>{toman(w.credit_available_rials)}</Typography>
          </Box>
        </Stack>
        {frozen && w.status_note && (
          <Typography variant="caption" sx={{ display: 'block', mt: 1.4, opacity: 0.85 }}>
            دلیل انجماد: {w.status_note}
          </Typography>
        )}
      </CardContent>
    </Card>
  )
}

export default function WalletPage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [topupOpen, setTopupOpen] = useState(false)
  const [amount, setAmount] = useState<number>(500_000)
  const [repayOpen, setRepayOpen] = useState(false)
  const [repayAmount, setRepayAmount] = useState<number>(0)
  const [err, setErr] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)

  const wq = useQuery({
    queryKey: ['wallet', mid],
    queryFn: () => api<WalletResponse>(`/markets/${mid}/me/wallet`),
    enabled: !!mid,
  })

  const invalidate = () => qc.invalidateQueries({ queryKey: ['wallet', mid] })

  const topup = useMutation({
    mutationFn: async () => {
      const t = await api<{ id: number }>(`/markets/${mid}/me/wallet/topup`,
        { body: { amount_rials: amount } })
      return api<{ status: string; balance_rials: number }>(
        `/markets/${mid}/me/wallet/topup/${t.id}/verify`,
        { method: 'POST', body: { simulate: 'success' }, idempotencyKey: `topup-${t.id}-${Date.now()}` })
    },
    onSuccess: (res) => {
      setOk(`شارژ با موفقیت انجام شد — موجودی جدید: ${toman(res.balance_rials)}`)
      setTopupOpen(false); setErr(null); invalidate()
    },
    onError: (e) => setErr((e as Error).message),
  })

  const repay = useMutation({
    mutationFn: () => api(`/markets/${mid}/me/wallet/repay`, { body: { amount_rials: repayAmount } }),
    onSuccess: () => {
      setOk('بازپرداخت اعتبار انجام شد ✓'); setRepayOpen(false); setErr(null); invalidate()
    },
    onError: (e) => setErr((e as Error).message),
  })

  if (!mid || wq.isLoading) return <PageContainer><PageHeader title="کیف پول" /><LoadingBox /></PageContainer>
  const w = wq.data?.wallet
  if (!w) return <PageContainer><PageHeader title="کیف پول" /><EmptyBox title="کیف پول یافت نشد" /></PageContainer>

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="کیف پول و اعتبار"
        subtitle="پول خود را به اعتبارِ قابل‌خرید تبدیل کنید؛ خرید نقدی از موجودی و خرید اعتباری تا سقف مصوب مدیریت برج."
        action={
          <Stack direction="row" spacing={1}>
            <Button variant="contained" startIcon={<ArrowUpwardRounded />}
              onClick={() => setTopupOpen(true)} disabled={w.status !== 'active'}>
              شارژ کیف پول
            </Button>
            {w.credit_used_rials > 0 && (
              <Button variant="outlined" startIcon={<CreditScoreRounded />}
                onClick={() => { setRepayAmount(Math.min(w.credit_used_rials, w.balance_rials)); setRepayOpen(true) }}
                disabled={w.status !== 'active'}>
                بازپرداخت اعتبار
              </Button>
            )}
          </Stack>
        } />
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setOk(null)}>{ok}</Alert>}

      <DreamyBalanceCard w={w} />

      <Stack direction="row" spacing={1} sx={{ mt: 2, flexWrap: 'wrap' }}>
        {(wq.data?.notes ?? []).map((n, i) => (
          <Typography key={i} variant="caption" color="text.secondary" sx={{ display: 'block', width: '100%' }}>
            • {n}
          </Typography>
        ))}
      </Stack>

      <Typography variant="subtitle1" fontWeight={700} sx={{ mt: 3, mb: 1 }}>تراکنش‌های اخیر</Typography>
      {(wq.data?.transactions ?? []).length === 0 ? (
        <EmptyBox title="هنوز تراکنشی ثبت نشده است" hint="با شارژ کیف پول شروع کنید." />
      ) : (
        <Stack spacing={1}>
          {(wq.data?.transactions ?? []).map((t) => (
            <Card key={t.id} sx={{ '&:hover': { transform: 'translateY(-1px)' } }}>
              <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 1.6, py: 1.6, px: 2.2 }}>
                <Box sx={{
                  width: 36, height: 36, borderRadius: '12px', display: 'flex', alignItems: 'center',
                  justifyContent: 'center', flexShrink: 0, color: '#fff',
                  background: t.direction === 'in' ? 'linear-gradient(135deg, #34d399 0%, #059669 100%)' : BRAND.gradientPrimary,
                }}>
                  {t.direction === 'in' ? <ArrowDownwardRounded sx={{ fontSize: 18 }} /> : <ArrowUpwardRounded sx={{ fontSize: 18 }} />}
                </Box>
                <Box sx={{ flex: 1, minWidth: 0 }}>
                  <Typography variant="body2" fontWeight={650}>{t.kind_label}</Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                    {t.created_at.slice(0, 16).replace('T', ' ‌ ')}{t.note ? ` — ${t.note}` : ''}
                  </Typography>
                </Box>
                <Box sx={{ textAlign: 'end' }}>
                  <Typography variant="body2" fontWeight={700}
                    sx={{ color: t.direction === 'in' ? 'success.main' : 'text.primary', whiteSpace: 'nowrap' }}>
                    {t.direction === 'in' ? '+' : '−'}{toman(t.amount_rials)}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ whiteSpace: 'nowrap' }}>
                    مانده: {toman(t.balance_after)}
                  </Typography>
                </Box>
              </CardContent>
            </Card>
          ))}
        </Stack>
      )}

      {/* شارژ کیف پول */}
      <Dialog open={topupOpen} onClose={() => setTopupOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>شارژ کیف پول — تبدیل پول به اعتبار</DialogTitle>
        <DialogContent>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.4 }}>
            حداقل {toman(wq.data?.limits.min_topup_rials)} — درگاه آزمایشی (mock)؛ در نسخهٔ تولید به درگاه واقعی متصل می‌شود.
          </Typography>
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', mb: 1.6 }}>
            {PRESETS.map((p) => (
              <Chip key={p} label={toman(p)} onClick={() => setAmount(p)}
                color={amount === p ? 'primary' : 'default'} variant={amount === p ? 'filled' : 'outlined'} />
            ))}
          </Stack>
          <TextField fullWidth type="number" label="مبلغ (ریال)" value={amount}
            onChange={(e) => setAmount(Number(e.target.value) || 0)}
            helperText={`معادل ${toman(amount)}`} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTopupOpen(false)}>انصراف</Button>
          <Button variant="contained" disabled={topup.isPending} onClick={() => topup.mutate()}>
            {topup.isPending ? 'در حال پردازش…' : 'پرداخت و شارژ'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* بازپرداخت اعتبار */}
      <Dialog open={repayOpen} onClose={() => setRepayOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>بازپرداخت اعتبار مصرف‌شده</DialogTitle>
        <DialogContent>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.4 }}>
            اعتبار مصرف‌شده: {toman(w.credit_used_rials)} — موجودی نقدی: {toman(w.balance_rials)}
          </Typography>
          <TextField fullWidth type="number" label="مبلغ بازپرداخت (ریال)" value={repayAmount}
            onChange={(e) => setRepayAmount(Number(e.target.value) || 0)}
            helperText={`معادل ${toman(repayAmount)}`} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRepayOpen(false)}>انصراف</Button>
          <Button variant="contained" disabled={repay.isPending || repayAmount <= 0} onClick={() => repay.mutate()}>
            {repay.isPending ? 'در حال پردازش…' : 'بازپرداخت از موجودی'}
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
