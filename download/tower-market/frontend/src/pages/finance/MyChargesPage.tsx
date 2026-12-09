/** شارژ ماهانهٔ من — قبض‌های واحد، پرداخت از کیف پول/درگاه، بدهی/بستانکاری و روند پرداخت (v1.11) */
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
import Typography from '@mui/material/Typography'
import AccountBalanceWalletRounded from '@mui/icons-material/AccountBalanceWalletRounded'
import PaymentRounded from '@mui/icons-material/PaymentRounded'
import ReceiptLongRounded from '@mui/icons-material/ReceiptLongRounded'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { EmptyBox, LoadingBox, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { TrendLine } from '../../components/charts'
import { useAuth } from '../../state/auth'

interface Assessment {
  id: number; unit_number?: string; period_label: string; amount_rials: number
  paid_rials: number; remaining_rials: number; status: string; due_date: string
  area_m2: number; tariff_title: string | null; void_reason: string | null
}
interface Payment {
  id: number; amount_rials: number; method: string; ref: string | null
  paid_at: string; note: string | null
}
interface MyCharges {
  units: { unit_number: string; area_m2: number; debt_rials: number; credit_rials: number }[]
  total_debt_rials: number; total_credit_rials: number
  assessments: Assessment[]; payments: Payment[]
  trend: { period: string; assessed_rials: number; paid_rials: number }[]
  period_label_fa: string
}
interface WalletBrief { wallet: { balance_rials: number; status: string } }

const METHOD_FA: Record<string, string> = { wallet: 'کیف پول', gateway: 'درگاه پرداخت', cash: 'نقدی (ثبت مدیر)' }

function toman(r: number | null | undefined): string {
  if (r == null) return '—'
  return `${r.toLocaleString('fa-IR')} تومان`
}

export default function MyChargesPage() {
  const { activeMarketId } = useAuth()
  const mid = activeMarketId ?? 0
  const qc = useQueryClient()
  const [payTarget, setPayTarget] = useState<Assessment | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['my-charges', mid],
    queryFn: () => api<MyCharges>(`/markets/${mid}/me/charges`),
    enabled: !!mid,
  })
  const walletQ = useQuery({
    queryKey: ['wallet', mid],
    queryFn: () => api<WalletBrief>(`/markets/${mid}/me/wallet`),
    enabled: !!mid,
  })

  const pay = useMutation({
    mutationFn: (method: string) =>
      api<{ paid_rials: number; assessment_status: string }>(
        `/markets/${mid}/me/charges/${payTarget!.id}/pay`,
        { method: 'POST', body: { method }, idempotencyKey: `charge-${payTarget!.id}-${method}-${Date.now()}` }),
    onSuccess: (res: { paid_rials: number; assessment_status: string }) => {
      setOk(res.assessment_status === 'paid'
        ? `پرداخت شارژ با موفقیت انجام شد (${toman(res.paid_rials)}) — قبض تسویه شد ✓`
        : `پرداخت جزئی ثبت شد (${toman(res.paid_rials)})`)
      setPayTarget(null); setErr(null)
      qc.invalidateQueries({ queryKey: ['my-charges', mid] })
      qc.invalidateQueries({ queryKey: ['wallet', mid] })
    },
    onError: (e) => setErr((e as Error).message),
  })

  if (!mid || q.isLoading) return <PageContainer><PageHeader title="شارژ ماهانهٔ من" /><LoadingBox /></PageContainer>
  const d = q.data
  if (!d) return <PageContainer><PageHeader title="شارژ ماهانهٔ من" /><EmptyBox title="اطلاعاتی یافت نشد" /></PageContainer>

  const walletOk = walletQ.data?.wallet.status === 'active'
  const walletBalance = walletQ.data?.wallet.balance_rials ?? 0

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="شارژ ماهانهٔ من"
        subtitle="قبض شارژ واحد خود را ببینید و از کیف پول یا درگاه پرداخت کنید."
        action={<Chip icon={<ReceiptLongRounded />} label={`دورهٔ جاری: ${d.period_label_fa}`}
          variant="outlined" sx={{ fontWeight: 700 }} />} />
      {err && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErr(null)}>{err}</Alert>}
      {ok && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setOk(null)}>{ok}</Alert>}

      {/* کارت وضعیت — بدهی یا بستانکاری */}
      <Card sx={{
        borderRadius: '24px', color: '#fff', border: 'none', animation: 'fadeUp .4s ease',
        background: d.total_debt_rials > 0
          ? 'linear-gradient(128deg, #7f1d1d 0%, #b91c1c 55%, #db2777 110%)'
          : 'linear-gradient(128deg, #065f46 0%, #059669 55%, #10b981 110%)',
        boxShadow: d.total_debt_rials > 0
          ? '0 18px 50px rgba(185,28,28,0.30)' : '0 18px 50px rgba(5,150,105,0.30)',
      }}>
        <CardContent sx={{ py: 3 }}>
          <Typography variant="body2" sx={{ opacity: 0.85, fontWeight: 600 }}>
            {d.total_debt_rials > 0 ? 'وضعیت بدهی شما' : 'وضعیت بستانکاری شما'}
          </Typography>
          <Typography sx={{ fontSize: { xs: '1.7rem', md: '2.1rem' }, fontWeight: 700, letterSpacing: -0.5, mt: 0.5 }}>
            {toman(d.total_debt_rials > 0 ? d.total_debt_rials : d.total_credit_rials)}
          </Typography>
          <Stack direction="row" spacing={1} sx={{ mt: 1.6, flexWrap: 'wrap', gap: 1 }}>
            {d.units.map((u) => (
              <Chip key={u.unit_number} sx={{ bgcolor: 'rgba(255,255,255,0.16)', color: '#fff' }}
                label={`واحد ${u.unit_number} — ${u.area_m2.toLocaleString('fa-IR')} متر`} />
            ))}
          </Stack>
        </CardContent>
      </Card>

      {/* قبض‌ها */}
      <Typography variant="subtitle1" fontWeight={700} sx={{ mt: 3, mb: 1 }}>قبض‌های شارژ</Typography>
      {d.assessments.length === 0
        ? <EmptyBox title="هنوز قبضی برای واحد شما صادر نشده است"
          hint="پس از تعریف تعرفه و صدور شارژ توسط مدیریت برج، قبض‌ها اینجا ظاهر می‌شوند." />
        : <Stack spacing={1}>
          {d.assessments.map((a) => (
            <Card key={a.id}>
              <CardContent sx={{ py: 1.8, px: 2.2 }}>
                <Stack direction="row" alignItems="center" spacing={1.4} flexWrap="wrap" useFlexGap>
                  <Box sx={{ flex: 1, minWidth: 180 }}>
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Typography variant="body2" fontWeight={700}>شارژ {a.period_label.replace('-', ' ماه ')}</Typography>
                      <StatusChip status={a.status} small />
                      {a.due_date < new Date().toISOString().slice(0, 10) && a.status !== 'paid' && a.status !== 'void'
                        && <Chip size="small" label="گذشته از مهلت" color="error" variant="outlined" />}
                    </Stack>
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.3 }}>
                      واحد {a.unit_number} — {a.area_m2.toLocaleString('fa-IR')} متر • {a.tariff_title}
                    </Typography>
                  </Box>
                  <Box sx={{ textAlign: 'end' }}>
                    <Typography variant="body2" fontWeight={700}>{toman(a.amount_rials)}</Typography>
                    {a.remaining_rials > 0 && a.status !== 'void'
                      ? <Typography variant="caption" color="error.main">باقیمانده: {toman(a.remaining_rials)}</Typography>
                      : <Typography variant="caption" color="text.secondary">پرداخت‌شده: {toman(a.paid_rials)}</Typography>}
                  </Box>
                  {a.status !== 'paid' && a.status !== 'void' && (
                    <Button variant="contained" size="small" startIcon={<PaymentRounded />}
                      onClick={() => setPayTarget(a)}>
                      پرداخت
                    </Button>
                  )}
                </Stack>
              </CardContent>
            </Card>
          ))}
        </Stack>}

      {/* روند پرداخت من */}
      {d.trend.length > 0 && (
        <>
          <Typography variant="subtitle1" fontWeight={700} sx={{ mt: 3, mb: 1 }}>روند پرداخت شارژ من</Typography>
          <Card><CardContent><TrendLine
            points={d.trend.map((t) => ({ label: t.period, a: t.assessed_rials, b: t.paid_rials }))}
            labelA="مبلغ قبض" labelB="پرداخت‌شده" /></CardContent></Card>
        </>
      )}

      {/* تاریخچهٔ پرداخت */}
      <Typography variant="subtitle1" fontWeight={700} sx={{ mt: 3, mb: 1 }}>تاریخچهٔ پرداخت‌ها</Typography>
      {d.payments.length === 0
        ? <EmptyBox title="هنوز پرداختی ثبت نشده است" />
        : <Stack spacing={0.8}>
          {d.payments.map((p) => (
            <Card key={p.id}><CardContent sx={{ py: 1.3, px: 2, display: 'flex', alignItems: 'center', gap: 1.4 }}>
              <AccountBalanceWalletRounded color="primary" sx={{ fontSize: 19 }} />
              <Box sx={{ flex: 1 }}>
                <Typography variant="body2" fontWeight={650}>{toman(p.amount_rials)} — {METHOD_FA[p.method] ?? p.method}</Typography>
                <Typography variant="caption" color="text.secondary">
                  {p.paid_at.slice(0, 16).replace('T', ' ‌ ')}{p.ref ? ` • پیگیری: ${p.ref}` : ''}
                </Typography>
              </Box>
            </CardContent></Card>
          ))}
        </Stack>}

      {/* دیالوگ پرداخت */}
      <Dialog open={!!payTarget} onClose={() => setPayTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>پرداخت شارژ {payTarget?.period_label.replace('-', ' ماه ')}</DialogTitle>
        <DialogContent>
          <Typography variant="body2" sx={{ mb: 1.5 }}>
            مبلغ باقیمانده: <b>{toman(payTarget?.remaining_rials)}</b>
          </Typography>
          <Stack spacing={1}>
            <Button variant="contained" size="large" startIcon={<AccountBalanceWalletRounded />}
              disabled={!walletOk || walletBalance < (payTarget?.remaining_rials ?? 0) || pay.isPending}
              onClick={() => pay.mutate('wallet')}>
              پرداخت از کیف پول — موجودی: {toman(walletBalance)}
            </Button>
            <Button variant="outlined" size="large" startIcon={<PaymentRounded />}
              disabled={pay.isPending} onClick={() => pay.mutate('gateway')}>
              پرداخت با درگاه (آزمایشی)
            </Button>
          </Stack>
          {!walletOk || walletBalance < (payTarget?.remaining_rials ?? 0) ? (
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1.2 }}>
              موجودی کیف پول برای پرداخت کامل کافی نیست — ابتدا از صفحهٔ کیف پول شارژ کنید.
            </Typography>
          ) : null}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPayTarget(null)}>انصراف</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  )
}
