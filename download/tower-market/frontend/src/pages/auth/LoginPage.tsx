/** صفحهٔ ورود — طراحی Aurora Glass: پس‌زمینهٔ متحرک، کارت شیشه‌ای، OTP شش‌خانه‌ای */
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import InputAdornment from '@mui/material/InputAdornment'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import EditRounded from '@mui/icons-material/EditRounded'
import AndroidRounded from '@mui/icons-material/AndroidRounded'
import LockPersonRounded from '@mui/icons-material/LockPersonRounded'
import PhoneIphoneRounded from '@mui/icons-material/PhoneIphoneRounded'
import ShieldRounded from '@mui/icons-material/ShieldRounded'
import StorefrontRounded from '@mui/icons-material/StorefrontRounded'
import VerifiedUserRounded from '@mui/icons-material/VerifiedUserRounded'
import VolunteerActivismRounded from '@mui/icons-material/VolunteerActivismRounded'
import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import { useAuth } from '../../state/auth'

const APP_VERSION = 'v1.14.3'
const MINT = '#c4b5fd'
const CTA_GRADIENT = 'linear-gradient(135deg, #a78bfa 0%, #e879f9 48%, #fb7185 100%)'
const APK_URL = 'https://github.com/hjalilvand2004-coder/tower-market/releases/download/v1.12.0/TowerMarket-Mobile-1.12.0.apk'
const TXT_SUB = 'rgba(244,247,255,0.96)'      // متن فرعی — روشن، زنده و پرکنتراست (v1.14.3)

/* ---------- ورودی کد شش‌خانه‌ای ---------- */
function OtpBoxes({ value, onChange, disabled, autoFocus }: {
  value: string; onChange: (v: string) => void; disabled?: boolean; autoFocus?: boolean
}) {
  const refs = useRef<Array<HTMLInputElement | null>>([])
  const N = 6
  const chars = Array.from({ length: N }, (_, i) => value[i] ?? '')

  const focusAt = (i: number) => refs.current[Math.max(0, Math.min(N - 1, i))]?.focus()

  const setDigit = (i: number, d: string) => {
    const arr = [...chars]
    arr[i] = d
    onChange(arr.join('').slice(0, N))
  }

  return (
    <Box sx={{ display: 'flex', gap: { xs: 1, sm: 1.25 }, justifyContent: 'center', dir: 'ltr' }}>
      {chars.map((c, i) => (
        <Box
          key={i}
          component="input"
          ref={(el: HTMLInputElement | null) => { refs.current[i] = el }}
          value={c}
          disabled={disabled}
          inputMode="numeric"
          autoComplete={i === 0 ? 'one-time-code' : 'off'}
          maxLength={2}
          aria-label={`رقم ${i + 1} کد`}
          autoFocus={autoFocus && i === 0}
          onFocus={(e: React.FocusEvent<HTMLInputElement>) => e.target.select()}
          onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
            const d = e.target.value.replace(/\D/g, '').slice(-1)
            if (d) { setDigit(i, d); if (i < N - 1) focusAt(i + 1) }
          }}
          onKeyDown={(e: React.KeyboardEvent<HTMLInputElement>) => {
            if (e.key === 'Backspace' && !chars[i] && i > 0) {
              setDigit(i - 1, '')
              focusAt(i - 1)
            }
            if (e.key === 'ArrowLeft') focusAt(i - 1)
            if (e.key === 'ArrowRight') focusAt(i + 1)
          }}
          onPaste={(e: React.ClipboardEvent<HTMLInputElement>) => {
            e.preventDefault()
            const pasted = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, N)
            if (pasted) { onChange(pasted); focusAt(pasted.length) }
          }}
          sx={{
            width: { xs: 42, sm: 48 }, height: { xs: 52, sm: 58 }, textAlign: 'center',
            fontSize: { xs: 22, sm: 26 }, fontWeight: 800, fontFamily: 'Vazirmatn, sans-serif',
            color: '#ffffff', borderRadius: '14px', outline: 'none', caretColor: MINT,
            bgcolor: c ? 'rgba(196,181,253,0.26)' : 'rgba(255,255,255,0.09)',
            border: '1.5px solid', borderColor: c ? '#e9d5ff' : 'rgba(255,255,255,0.30)',
            boxShadow: c ? '0 0 14px rgba(196,181,253,0.40)' : 'none',
            transition: 'all .18s ease', '&:focus': {
              borderColor: MINT, bgcolor: 'rgba(196,181,253,0.16)',
              boxShadow: '0 0 0 4px rgba(196,181,253,0.22)',
            },
            '&:disabled': { opacity: 0.45 },
          }}
        />
      ))}
    </Box>
  )
}

/* ---------- حباب‌های aurora پس‌زمینه ---------- */
function Aurora() {
  const blob = (sx: object) => <Box sx={{ position: 'absolute', borderRadius: '50%', filter: 'blur(90px)', ...sx }} />
  return (
    <Box aria-hidden sx={{ position: 'absolute', inset: 0, overflow: 'hidden' }}>
      {blob({
        width: 560, height: 560, top: '-15%', insetInlineStart: '-12%',
        background: 'radial-gradient(circle, rgba(167,139,250,0.55) 0%, rgba(167,139,250,0) 65%)',
        animation: 'drift1 16s ease-in-out infinite alternate',
      })}
      {blob({
        width: 480, height: 480, bottom: '-18%', insetInlineEnd: '-10%',
        background: 'radial-gradient(circle, rgba(244,114,182,0.45) 0%, rgba(244,114,182,0) 65%)',
        animation: 'drift2 20s ease-in-out infinite alternate',
      })}
      {blob({
        width: 420, height: 420, top: '36%', insetInlineEnd: '6%',
        background: 'radial-gradient(circle, rgba(56,189,248,0.28) 0%, rgba(56,189,248,0) 65%)',
        animation: 'drift3 24s ease-in-out infinite alternate',
      })}
      {blob({
        width: 360, height: 360, top: '58%', insetInlineStart: '4%',
        background: 'radial-gradient(circle, rgba(251,191,36,0.20) 0%, rgba(251,191,36,0) 65%)',
        animation: 'drift2 26s ease-in-out infinite alternate-reverse',
      })}
      {/* حلقهٔ مخروطی چرخان — درخشش رویایی پشت کارت */}
      <Box sx={{
        position: 'absolute', width: 560, height: 560, top: '50%', left: '50%',
        transform: 'translate(-50%,-50%)',
        background: 'conic-gradient(from 0deg, rgba(167,139,250,0.16), rgba(244,114,182,0.14), rgba(56,189,248,0.12), rgba(167,139,250,0.16))',
        borderRadius: '50%', filter: 'blur(46px)', opacity: 0.9,
        animation: 'spinSlow 36s linear infinite',
      }} />
      {/* حلقه‌های ظریف پشت کارت */}
      <Box sx={{
        position: 'absolute', width: 520, height: 520, borderRadius: '50%', top: '50%', left: '50%',
        transform: 'translate(-50%,-50%)', border: '1px solid rgba(221,214,254,0.16)',
      }} />
      <Box sx={{
        position: 'absolute', width: 680, height: 680, borderRadius: '50%', top: '50%', left: '50%',
        transform: 'translate(-50%,-50%)', border: '1px dashed rgba(216,180,254,0.14)',
      }} />
      {/* ستاره‌های چشمک‌زن */}
      {[
        { top: '12%', left: '16%', s: 3, d: '0s' }, { top: '22%', left: '82%', s: 4, d: '.7s' },
        { top: '68%', left: '10%', s: 2.5, d: '1.3s' }, { top: '78%', left: '76%', s: 3.5, d: '2s' },
        { top: '38%', left: '90%', s: 2.5, d: '2.6s' }, { top: '6%', left: '55%', s: 3, d: '3.1s' },
        { top: '86%', left: '42%', s: 2.5, d: '1.8s' }, { top: '48%', left: '5%', s: 3.5, d: '3.7s' },
      ].map((st, i) => (
        <Box key={i} sx={{
          position: 'absolute', top: st.top, left: st.left, width: st.s, height: st.s,
          borderRadius: '50%', bgcolor: '#f5f3ff',
          boxShadow: '0 0 8px rgba(233,213,255,0.95), 0 0 16px rgba(196,181,253,0.6)',
          animation: `twinkle 3.2s ease-in-out ${st.d} infinite`,
        }} />
      ))}
      {/* بافت نقطه‌ای محوشده */}
      <Box sx={{
        position: 'absolute', inset: 0, opacity: 0.5,
        backgroundImage: 'radial-gradient(rgba(255,255,255,0.10) 1px, transparent 1.4px)',
        backgroundSize: '28px 28px',
        maskImage: 'radial-gradient(ellipse at center, black 20%, transparent 72%)',
        WebkitMaskImage: 'radial-gradient(ellipse at center, black 20%, transparent 72%)',
      }} />
      <Box sx={{
        position: 'absolute', inset: 0,
        '@keyframes drift1': { from: { transform: 'translate(0,0) scale(1)' }, to: { transform: 'translate(70px,60px) scale(1.15)' } },
        '@keyframes drift2': { from: { transform: 'translate(0,0) scale(1)' }, to: { transform: 'translate(-60px,-50px) scale(1.2)' } },
        '@keyframes drift3': { from: { transform: 'translate(0,0) scale(1)' }, to: { transform: 'translate(-40px,50px) scale(0.9)' } },
        '@keyframes spinSlow': { from: { transform: 'translate(-50%,-50%) rotate(0deg)' }, to: { transform: 'translate(-50%,-50%) rotate(360deg)' } },
        '@keyframes twinkle': { '0%,100%': { opacity: 0.25, transform: 'scale(0.8)' }, '50%': { opacity: 1, transform: 'scale(1.15)' } },
        '@keyframes rise': { from: { opacity: 0, transform: 'translateY(22px)' }, to: { opacity: 1, transform: 'translateY(0)' } },
        '@keyframes pop': { from: { opacity: 0, transform: 'scale(.92)' }, to: { opacity: 1, transform: 'scale(1)' } },
      }} />
    </Box>
  )
}

const TRUST = [
  { icon: <ShieldRounded />, label: 'فقط ساکنان تأییدشده' },
  { icon: <VolunteerActivismRounded />, label: 'خرید مطمئن همسایگی' },
  { icon: <StorefrontRounded />, label: 'تحویل با کد یک‌بارمصرف' },
]

/** حساب‌های نمایشی برای تست سریع همهٔ نقش‌ها (بازسازی‌شده با AUTO_SEED=1) */
const DEMO_ACCOUNTS = [
  { phone: '09120000000', name: 'ابرمدیر سامانه', pin: '123456', tint: 'rgba(167,139,250,0.16)', color: '#a78bfa' },
  { phone: '09120000001', name: 'مدیر برج', pin: '123456', tint: 'rgba(219,39,119,0.14)', color: '#db2777' },
  { phone: '09120000002', name: 'فروشندهٔ خرد', pin: undefined, tint: 'rgba(8,145,178,0.14)', color: '#0891b2' },
  { phone: '09120000003', name: 'ساکن خریدار', pin: undefined, tint: 'rgba(79,70,229,0.14)', color: '#4f46e5' },
  { phone: '09120000005', name: 'نمایندهٔ تحویل', pin: undefined, tint: 'rgba(5,150,105,0.14)', color: '#047857' },
]

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from

  const [step, setStep] = useState<'phone' | 'code'>('phone')
  const [phone, setPhone] = useState('')
  const [code, setCode] = useState('')
  const [needsPin, setNeedsPin] = useState(false)
  const [pin, setPin] = useState('')
  const [devCode, setDevCode] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [secondsLeft, setSecondsLeft] = useState(0)

  useEffect(() => {
    if (secondsLeft <= 0) return
    const t = setInterval(() => setSecondsLeft((s) => Math.max(0, s - 1)), 1000)
    return () => clearInterval(t)
  }, [secondsLeft])

  const requestOtp = async () => {
    setError(null)
    setBusy(true)
    try {
      const r = await api<{ ok: boolean; expires_in: number; dev_code?: string }>('/auth/otp/request',
        { body: { phone: phone.trim(), purpose: 'login' } })
      setDevCode(r.dev_code ?? null)
      setSecondsLeft(r.expires_in ?? 120)
      setCode('')
      setStep('code')
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'خطای شبکه؛ دوباره تلاش کنید')
    } finally {
      setBusy(false)
    }
  }

  const verify = async () => {
    if (busy || code.length < 4) return
    setError(null)
    setBusy(true)
    try {
      await login(phone.trim(), code, needsPin && pin ? pin.trim() : undefined)
      navigate(from ?? '/', { replace: true })
    } catch (e) {
      if (e instanceof ApiError) {
        setError(e.message)
        if (e.code === 'admin_pin_required') setNeedsPin(true)
      } else setError('خطای شبکه؛ دوباره تلاش کنید')
    } finally {
      setBusy(false)
    }
  }

  /** ورود آزمایشی با نقش‌ها: OTP خودکار با dev_code و ورود مستقیم */
  const demoLogin = async (acc: typeof DEMO_ACCOUNTS[number]) => {
    setError(null)
    setBusy(true)
    try {
      const r = await api<{ ok: boolean; dev_code?: string }>('/auth/otp/request',
        { body: { phone: acc.phone, purpose: 'login' } })
      if (!r.dev_code) {
        setError('ورود آزمایشی فقط در حالت توسعه (کد دمو) کار می‌کند؛ به‌جای آن با شماره و کد پیامک‌شده وارد شوید.')
        return
      }
      await login(acc.phone, r.dev_code, acc.pin)
      navigate('/', { replace: true })
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'ورود آزمایشی ناموفق بود؛ شاید حساب دمو وجود ندارد (AUTO_SEED=1 لازم است).')
    } finally {
      setBusy(false)
    }
  }

  // ورود خودکار وقتی هر ۶ رقم کامل شد
  useEffect(() => {
    if (step === 'code' && code.length === 6 && !needsPin) void verify()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code, step])

  const fieldSx = {
    '& .MuiOutlinedInput-root': {
      borderRadius: '16px', bgcolor: 'rgba(255,255,255,0.13)',
      '&:hover': { bgcolor: 'rgba(255,255,255,0.17)' },
      '&.Mui-focused': { bgcolor: 'rgba(255,255,255,0.17)', boxShadow: 'none' },
      '& fieldset': { borderColor: 'rgba(255,255,255,0.40)' },
      '&:hover fieldset': { borderColor: 'rgba(196,181,253,0.7)' },
      '&.Mui-focused fieldset': { borderColor: MINT, borderWidth: '1.5px' },
    },
    '& .MuiInputBase-input': { color: '#ffffff', fontSize: '1.05rem', fontWeight: 700 },
    '& .MuiInputLabel-root': { color: 'rgba(255,255,255,0.95)', fontWeight: 700 },
    '& .MuiInputLabel-root.Mui-focused': { color: MINT },
  } as const

  return (
    <Box sx={{
      minHeight: '100dvh', position: 'relative', overflow: 'hidden',
      display: 'flex', alignItems: 'center', justifyContent: 'center', p: { xs: 2, sm: 3 },
      background: [
        // آرورای لایه‌لایهٔ پررنگ — بنفش، سرخابی، نیلی و آبی فیروزه‌ای روی زمینهٔ عمیق
        'radial-gradient(1250px 800px at 82% -14%, rgba(139,92,246,0.60) 0%, transparent 62%)',
        'radial-gradient(950px 640px at -10% 24%, rgba(217,70,239,0.38) 0%, transparent 58%)',
        'radial-gradient(820px 580px at 56% 114%, rgba(79,70,229,0.42) 0%, transparent 60%)',
        'radial-gradient(640px 440px at 10% 90%, rgba(14,165,233,0.26) 0%, transparent 62%)',
        'linear-gradient(160deg, #1a1140 0%, #100b2d 50%, #070518 100%)',
      ].join(', '),
    }}>
      <Aurora />

      <Box sx={{
        position: 'relative', width: '100%', maxWidth: 430, borderRadius: '30px',
        p: { xs: 3.2, sm: 4.5 }, color: '#ffffff',
        bgcolor: 'rgba(255,255,255,0.13)', backdropFilter: 'blur(32px) saturate(1.9)',
        WebkitBackdropFilter: 'blur(32px) saturate(1.9)',
        border: '1px solid rgba(233,213,255,0.38)',
        boxShadow: '0 34px 100px rgba(3,6,30,0.62), 0 0 70px rgba(168,85,247,0.28), inset 0 1px 0 rgba(255,255,255,0.32)',
        animation: 'rise .5s ease both',
        // خط هیکل بالای کارت — درخشش سرخابی/بنفش زنده
        '&::before': {
          content: '""', position: 'absolute', top: 0, left: 24, right: 24, height: 1.5,
          background: 'linear-gradient(90deg, transparent, rgba(232,121,249,0.9), rgba(196,181,253,0.9), transparent)',
        },
      }}>
        {/* برند */}
        <Stack alignItems="center" sx={{ mb: 3.2 }}>
          <Box sx={{
            width: 62, height: 62, borderRadius: '20px', mb: 2, display: 'flex',
            alignItems: 'center', justifyContent: 'center', position: 'relative',
            background: CTA_GRADIENT,
            boxShadow: '0 10px 34px rgba(124,58,237,0.45), inset 0 1px 0 rgba(255,255,255,0.25)',
            animation: 'pop .45s ease both',
          }}>
            <VerifiedUserRounded sx={{ color: '#ffffff', fontSize: 30 }} />
            <Box sx={{
              position: 'absolute', inset: -7, borderRadius: '26px',
              border: '1px solid rgba(167,139,250,0.25)',
            }} />
          </Box>
          <Stack direction="row" alignItems="center" spacing={1.2}>
            <Typography variant="h5" fontWeight={800} sx={{ letterSpacing: 0.3 }}>بازار برج</Typography>
            <Box sx={{
            px: 1.1, py: 0.3, borderRadius: 10, fontSize: '0.68rem', fontWeight: 800,
            color: '#ffffff', bgcolor: 'rgba(232,121,249,0.34)', border: '1px solid rgba(240,171,252,0.95)',
          }}>{APP_VERSION}</Box>
          </Stack>
        </Stack>

        {step === 'phone' ? (
          <Stack spacing={2.6} component="form"
            onSubmit={(e) => { e.preventDefault(); void requestOtp() }}
            sx={{ animation: 'rise .4s ease both' }}>
            <Box sx={{ textAlign: 'center' }}>
              <Typography variant="h6" fontWeight={900} sx={{ color: '#ffffff', textShadow: '0 2px 18px rgba(167,139,250,0.45)' }}>
                سلام همسایه! 👋</Typography>
              <Typography variant="body2" sx={{ color: TXT_SUB, mt: 0.8, lineHeight: 1.9, fontWeight: 500 }}>
                شمارهٔ موبایلت را بزن؛ رمز ورود یک‌بارمصرف برایت می‌فرستیم.
              </Typography>
            </Box>

            <TextField
              label="شماره موبایل"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="09xxxxxxxxx"
              dir="ltr"
              inputMode="numeric"
              disabled={busy}
              autoFocus
              fullWidth
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <PhoneIphoneRounded sx={{ color: MINT, fontSize: 22 }} />
                  </InputAdornment>
                ),
              }}
              sx={fieldSx}
            />

            {error && (
              <Typography variant="body2" color="#fca5a5" role="alert" sx={{ textAlign: 'center' }}>{error}</Typography>
            )}

            <Button
              type="submit"
              variant="contained"
              size="large"
              disabled={busy || !phone.trim()}
              disableElevation
              sx={{
                borderRadius: '16px', py: 1.5, fontSize: '1.02rem', fontWeight: 800,
                background: CTA_GRADIENT, color: '#ffffff',
                boxShadow: '0 12px 30px rgba(124,58,237,0.35)',
                '&:hover': { background: CTA_GRADIENT, transform: 'translateY(-1px)', boxShadow: '0 16px 40px rgba(124,58,237,0.45)' },
                '&.Mui-disabled': { background: 'linear-gradient(135deg, rgba(167,139,250,0.45) 0%, rgba(232,121,249,0.35) 100%)', color: 'rgba(255,255,255,0.92)', boxShadow: 'none' },
                transition: 'all .2s ease',
              }}
            >
              {busy ? <CircularProgress size={24} sx={{ color: '#ffffff' }} /> : 'ادامه'}
            </Button>

            {/* نشان‌های اعتماد */}
            <Stack direction="row" justifyContent="space-between" sx={{ pt: 1.4, px: 0.5 }}>
              {TRUST.map((t) => (
                <Stack key={t.label} alignItems="center" spacing={0.6} sx={{ flex: 1 }}>
                  <Box sx={{
                    width: 34, height: 34, borderRadius: '12px', display: 'flex',
                    alignItems: 'center', justifyContent: 'center',
                    bgcolor: 'rgba(167,139,250,0.32)', border: '1px solid rgba(221,214,254,0.9)',
                    boxShadow: '0 4px 14px rgba(139,92,246,0.30)',
                    '& svg': { fontSize: 17, color: '#f5f3ff' },
                  }}>{t.icon}</Box>
                  <Typography variant="caption" sx={{ color: '#ffffff', fontSize: '0.68rem', fontWeight: 700, textAlign: 'center' }}>
                    {t.label}
                  </Typography>
                </Stack>
              ))}
            </Stack>

            {/* نصب نسخهٔ اندروید */}
            <Button
              variant="outlined" size="large" href={APK_URL} target="_blank" rel="noopener"
              startIcon={<AndroidRounded />}
              sx={{
                borderRadius: '16px', py: 1.35, fontWeight: 800, fontSize: '0.95rem',
                color: '#ffffff', borderColor: 'rgba(233,213,255,0.95)', borderWidth: '1.5px',
                bgcolor: 'rgba(167,139,250,0.28)',
                '&:hover': { borderColor: '#f5f3ff', bgcolor: 'rgba(167,139,250,0.36)', transform: 'translateY(-1px)', boxShadow: '0 10px 26px rgba(167,139,250,0.38)' },
                transition: 'all .2s ease',
              }}>
              نصب نسخهٔ اندروید (APK v1.12.0)
            </Button>

            {/* ورود آزمایشی با نقش‌ها */}
            <Box sx={{
              pt: 2.2, mt: 0.6, borderTop: '1px dashed rgba(255,255,255,0.12)',
            }}>
              <Typography variant="caption" sx={{ color: TXT_SUB, display: 'block', mb: 1.3, textAlign: 'center', fontWeight: 600 }}>
                ورود آزمایشی برای تست سامانه — با هر نقش
              </Typography>
              <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1, justifyContent: 'center' }}>
                {DEMO_ACCOUNTS.map((acc) => (
                  <Box
                    key={acc.phone}
                    component="button"
                    type="button"
                    disabled={busy}
                    onClick={() => { void demoLogin(acc) }}
                    sx={{
                      display: 'inline-flex', alignItems: 'center', gap: 0.9, cursor: busy ? 'wait' : 'pointer',
                      border: `1px solid ${acc.color}99`, bgcolor: acc.tint,
                      borderRadius: '13px', px: 1.5, py: 0.85, transition: 'all .18s ease', p: 0,
                      '&:hover:not(:disabled)': {
                        bgcolor: `${acc.color}30`, borderColor: acc.color,
                        transform: 'translateY(-1px)', boxShadow: `0 6px 18px ${acc.color}55`,
                      },
                      '&:disabled': { opacity: 0.45 },
                    }}
                  >
                    <Box sx={{
                      width: 9, height: 9, borderRadius: '50%', flexShrink: 0, bgcolor: acc.color,
                      boxShadow: `0 0 8px ${acc.color}`,
                    }} />
                    <Typography component="span" variant="caption" sx={{ color: '#ffffff', fontWeight: 800, fontSize: '0.73rem' }}>
                      {acc.name}
                    </Typography>
                  </Box>
                ))}
              </Stack>
            </Box>
          </Stack>
        ) : (
          <Stack spacing={2.6} component="form"
            onSubmit={(e) => { e.preventDefault(); void verify() }}
            sx={{ animation: 'rise .4s ease both' }}>
            <Box sx={{ textAlign: 'center' }}>
              <Typography variant="h6" fontWeight={800}>کد ۶ رقمی را وارد کن</Typography>
              <Stack direction="row" alignItems="center" justifyContent="center" spacing={1} sx={{ mt: 0.8 }}>
                <Typography variant="body2" sx={{ color: TXT_SUB, fontWeight: 600 }} dir="ltr">
                  {phone}
                </Typography>
                <Box
                  component="button"
                  type="button"
                  onClick={() => { setStep('phone'); setError(null); setCode('') }}
                  sx={{
                    display: 'inline-flex', alignItems: 'center', gap: 0.4, border: 'none', cursor: 'pointer',
                    bgcolor: 'transparent', color: MINT, fontSize: '0.75rem', fontWeight: 700,
                    '& svg': { fontSize: 14 }, '&:hover': { opacity: 0.85 }, p: 0,
                  }}
                >
                  <EditRounded /> ویرایش
                </Box>
              </Stack>
            </Box>

            <OtpBoxes value={code} onChange={setCode} disabled={busy} autoFocus />

            {needsPin && (
              <TextField
                label="PIN مدیر"
                value={pin}
                onChange={(e) => setPin(e.target.value)}
                dir="ltr"
                type="password"
                disabled={busy}
                fullWidth
                autoFocus
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <LockPersonRounded sx={{ color: MINT, fontSize: 22 }} />
                    </InputAdornment>
                  ),
                }}
                sx={fieldSx}
              />
            )}

            {/* نوار زمان و ارسال مجدد */}
            <Stack alignItems="center" spacing={1.2}>
              <Box sx={{
                width: '100%', height: 3, borderRadius: 2, overflow: 'hidden',
                bgcolor: 'rgba(255,255,255,0.08)',
              }}>
                <Box sx={{
                  height: '100%', bgcolor: 'rgba(167,139,250,0.7)', borderRadius: 2,
                  width: secondsLeft > 0 ? `${(secondsLeft / 180) * 100}%` : '0%',
                  transition: 'width 1s linear',
                }} />
              </Box>
              <Button
                variant="text"
                size="small"
                disabled={busy || secondsLeft > 0}
                onClick={requestOtp}
                sx={{ color: secondsLeft > 0 ? 'rgba(248,250,252,0.4)' : MINT, fontWeight: 700, fontSize: '0.8rem' }}
              >
                {secondsLeft > 0 ? `ارسال مجدد تا ${secondsLeft.toLocaleString('fa-IR')} ثانیه` : 'ارسال مجدد کد'}
              </Button>
            </Stack>

            {devCode && (
              <Box
                onClick={() => setCode(devCode)}
                sx={{
                  alignSelf: 'center', px: 1.8, py: 0.8, borderRadius: '12px', cursor: 'pointer',
                  bgcolor: 'rgba(94,234,212,0.14)', border: '1px dashed rgba(167,139,250,0.65)',
                  color: '#d8fbf4', fontSize: '0.78rem', fontWeight: 800,
                  '&:hover': { bgcolor: 'rgba(167,139,250,0.14)' }, transition: 'all .15s ease',
                }}
              >
                حالت توسعه — کد شما: <Box component="span" dir="ltr" sx={{ fontWeight: 800 }}>{devCode}</Box> (کلیک کنید)
              </Box>
            )}

            {error && (
              <Typography variant="body2" color="#fca5a5" role="alert" sx={{ textAlign: 'center' }}>{error}</Typography>
            )}

            <Button
              type="submit"
              variant="contained"
              size="large"
              disabled={busy || code.length < 4}
              disableElevation
              sx={{
                borderRadius: '16px', py: 1.5, fontSize: '1.02rem', fontWeight: 800,
                background: CTA_GRADIENT, color: '#ffffff',
                boxShadow: '0 12px 30px rgba(124,58,237,0.35)',
                '&:hover': { background: CTA_GRADIENT, transform: 'translateY(-1px)', boxShadow: '0 16px 40px rgba(124,58,237,0.45)' },
                '&.Mui-disabled': { background: 'linear-gradient(135deg, rgba(167,139,250,0.45) 0%, rgba(232,121,249,0.35) 100%)', color: 'rgba(255,255,255,0.92)', boxShadow: 'none' },
                transition: 'all .2s ease',
              }}
            >
              {busy ? <CircularProgress size={24} sx={{ color: '#ffffff' }} /> : 'ورود به حساب'}
            </Button>
          </Stack>
        )}

        <Typography variant="caption" sx={{
          display: 'block', textAlign: 'center', mt: 3, color: 'rgba(255,255,255,0.95)', fontWeight: 700,
        }}>
          با ورود، شرایط عضویت و قوانین بازار برج را می‌پذیرید.
        </Typography>
        <Typography variant="caption" component="a" href="/intro"
          sx={{ display: 'block', textAlign: 'center', mt: 1.2, color: '#f0abfc', textDecoration: 'none',
                fontWeight: 800, cursor: 'pointer', '&:hover': { opacity: 0.85, textUnderlineOffset: 4 } }}>
          آشنایی با بازار برج، حکمرانی و مرکز رفاه ←
        </Typography>
      </Box>
    </Box>
  )
}
