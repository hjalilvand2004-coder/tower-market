/** صفحهٔ ورود — مدل و تم مرجع «برنامه‌یار ۳۶۰»: پس‌زمینهٔ سرمه‌ای با پرتوهای قطری،
 *  دو کارت شیشه‌ای (فرم ورود + کارت معرفی برند)، دکمهٔ گرادیانی بنفش و چیپ نقش‌ها (v1.16.1) */
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import InputAdornment from '@mui/material/InputAdornment'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import EditRounded from '@mui/icons-material/EditRounded'
import AndroidRounded from '@mui/icons-material/AndroidRounded'
import BoltRounded from '@mui/icons-material/BoltRounded'
import HomeWorkRounded from '@mui/icons-material/HomeWorkRounded'
import LockPersonRounded from '@mui/icons-material/LockPersonRounded'
import PhoneIphoneRounded from '@mui/icons-material/PhoneIphoneRounded'
import StorefrontRounded from '@mui/icons-material/StorefrontRounded'
import BalanceRounded from '@mui/icons-material/BalanceRounded'
import VolunteerActivismRounded from '@mui/icons-material/VolunteerActivismRounded'
import LocalShippingRounded from '@mui/icons-material/LocalShippingRounded'
import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import { useAuth } from '../../state/auth'

const APP_VERSION = 'v1.16.1'
const MINT = '#a5b4fc'
const CTA_GRADIENT = 'linear-gradient(120deg, #7c3aed 0%, #8b5cf6 55%, #a78bfa 100%)'
const BRAND_GRADIENT = 'linear-gradient(120deg, #2dd4bf 0%, #60a5fa 45%, #a78bfa 100%)'
const APK_URL = 'https://github.com/hjalilvand2004-coder/tower-market/releases/download/v1.12.0/TowerMarket-Mobile-1.12.0.apk'
const TXT_SUB = 'rgba(203,213,255,0.82)'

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
            width: { xs: 40, sm: 46 }, height: { xs: 50, sm: 56 }, textAlign: 'center',
            fontSize: { xs: 21, sm: 25 }, fontWeight: 800, fontFamily: 'Vazirmatn, sans-serif',
            color: '#f8fafc', borderRadius: '12px', outline: 'none', caretColor: MINT,
            bgcolor: c ? 'rgba(165,180,252,0.22)' : 'rgba(148,163,255,0.10)',
            border: '1.5px solid', borderColor: c ? '#a5b4fc' : 'rgba(148,163,255,0.35)',
            boxShadow: c ? '0 0 14px rgba(165,180,252,0.35)' : 'none',
            transition: 'all .18s ease', '&:focus': {
              borderColor: MINT, bgcolor: 'rgba(165,180,252,0.15)',
              boxShadow: '0 0 0 4px rgba(165,180,252,0.18)',
            },
            '&:disabled': { opacity: 0.45 },
          }}
        />
      ))}
    </Box>
  )
}

/* ---------- پس‌زمینهٔ کیهانی با پرتوهای قطری (مدل مرجع) ---------- */
function Beams() {
  return (
    <Box aria-hidden sx={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
      {/* پرتوهای قطری از بالا-چپ */}
      {[
        { w: 220, x: '6%', o: 0.10, d: '0s' },
        { w: 130, x: '22%', o: 0.08, d: '0s' },
        { w: 320, x: '-4%', o: 0.06, d: '0s' },
        { w: 90, x: '33%', o: 0.07, d: '0s' },
      ].map((b, i) => (
        <Box key={i} sx={{
          position: 'absolute', top: '-30%', height: '190%', width: b.w,
          insetInlineStart: b.x, transform: 'rotate(24deg)',
          background: `linear-gradient(180deg, transparent, rgba(148,163,255,${b.o}) 45%, rgba(199,210,254,${b.o * 0.7}) 55%, transparent)`,
          filter: 'blur(2px)',
        }} />
      ))}
      {/* هاله‌های رنگی آرام */}
      <Box sx={{
        position: 'absolute', width: 560, height: 560, top: '-16%', insetInlineEnd: '-10%', borderRadius: '50%',
        background: 'radial-gradient(circle, rgba(124,58,237,0.20) 0%, transparent 65%)', filter: 'blur(70px)',
      }} />
      <Box sx={{
        position: 'absolute', width: 520, height: 520, bottom: '-20%', insetInlineStart: '-8%', borderRadius: '50%',
        background: 'radial-gradient(circle, rgba(45,212,191,0.14) 0%, transparent 65%)', filter: 'blur(70px)',
      }} />
      {/* ستاره‌های چشمک‌زن */}
      {[
        { top: '10%', left: '14%', s: 3, d: '0s' }, { top: '24%', left: '84%', s: 4, d: '.7s' },
        { top: '66%', left: '8%', s: 2.5, d: '1.3s' }, { top: '80%', left: '78%', s: 3.5, d: '2s' },
        { top: '40%', left: '92%', s: 2.5, d: '2.6s' }, { top: '6%', left: '52%', s: 3, d: '3.1s' },
        { top: '88%', left: '44%', s: 2.5, d: '1.8s' }, { top: '50%', left: '4%', s: 3, d: '3.7s' },
      ].map((st, i) => (
        <Box key={i} sx={{
          position: 'absolute', top: st.top, left: st.left, width: st.s, height: st.s,
          borderRadius: '50%', bgcolor: '#e2e8ff',
          boxShadow: '0 0 8px rgba(199,210,254,0.9), 0 0 16px rgba(165,180,252,0.5)',
          animation: `twinkle 3.4s ease-in-out ${st.d} infinite`,
        }} />
      ))}
      <Box sx={{
        '@keyframes twinkle': { '0%,100%': { opacity: 0.25, transform: 'scale(0.8)' }, '50%': { opacity: 1, transform: 'scale(1.15)' } },
        '@keyframes rise': { from: { opacity: 0, transform: 'translateY(22px)' }, to: { opacity: 1, transform: 'translateY(0)' } },
        '@keyframes pop': { from: { opacity: 0, transform: 'scale(.92)' }, to: { opacity: 1, transform: 'scale(1)' } },
      }} />
    </Box>
  )
}

/** حساب‌های نمایشی برای تست سریع همهٔ نقش‌ها (بازسازی‌شده با AUTO_SEED=1) */
const DEMO_ACCOUNTS = [
  { phone: '09120000000', name: 'ابرمدیر سامانه', pin: '123456', tint: 'rgba(167,139,250,0.14)', color: '#a78bfa' },
  { phone: '09120000001', name: 'مدیر برج', pin: '123456', tint: 'rgba(244,114,182,0.14)', color: '#f472b6' },
  { phone: '09120000002', name: 'فروشندهٔ خرد', pin: undefined, tint: 'rgba(96,165,250,0.14)', color: '#60a5fa' },
  { phone: '09120000003', name: 'ساکن خریدار', pin: undefined, tint: 'rgba(45,212,191,0.14)', color: '#2dd4bf' },
  { phone: '09120000005', name: 'نمایندهٔ تحویل', pin: undefined, tint: 'rgba(52,211,153,0.14)', color: '#34d399' },
]

/** کارت معرفی برند — ستان راستِ مدل مرجع */
function BrandCard() {
  const features = [
    { icon: <StorefrontRounded />, g: 'linear-gradient(135deg,#ec4899,#a855f7)', t: 'فروشگاه همسایگی', d: 'خرید و فروش امن با ساکنان تأییدشده' },
    { icon: <BalanceRounded />, g: 'linear-gradient(135deg,#6366f1,#8b5cf6)', t: 'حکمرانی مستقل', d: 'داوری بدون تعارض منافع و ممیزی کامل' },
    { icon: <VolunteerActivismRounded />, g: 'linear-gradient(135deg,#14b8a6,#2dd4bf)', t: 'خرید تجمیعی', d: 'استعلام رقابتی و تخصیص عادلانه' },
    { icon: <LocalShippingRounded />, g: 'linear-gradient(135deg,#f59e0b,#fbbf24)', t: 'گره انجام سفارش', d: 'فروشگاه برج و بازهٔ دریافت واقعی' },
  ]
  const stats = [
    { v: '۱٫۱۶٫۱', l: 'نسخهٔ فعلی سامانه' },
    { v: '۲۳', l: 'ماژول API' },
    { v: '۱۲۸', l: 'آزمون سبز' },
  ]
  return (
    <Box sx={{
      flex: '1 1 46%', borderRadius: '20px', p: { xs: 2.6, sm: 3.2 }, color: '#f8fafc',
      bgcolor: 'rgba(15,22,52,0.72)', border: '1px solid rgba(148,163,255,0.18)',
      backdropFilter: 'blur(26px) saturate(1.6)', WebkitBackdropFilter: 'blur(26px) saturate(1.6)',
      boxShadow: '0 30px 80px rgba(3,6,30,0.55), inset 0 1px 0 rgba(255,255,255,0.06)',
      display: 'flex', flexDirection: 'column', alignItems: 'center',
      animation: 'rise .5s ease both', position: 'relative',
    }}>
      {/* بَج نشان فعالیت */}
      <Stack direction="row" alignItems="center" spacing={1} sx={{
        alignSelf: 'center', px: 1.6, py: 0.55, borderRadius: 999,
        bgcolor: 'rgba(16,185,129,0.10)', border: '1px solid rgba(94,234,212,0.35)',
      }}>
        <Box sx={{ width: 7, height: 7, borderRadius: '50%', bgcolor: '#34d399', boxShadow: '0 0 8px #34d399' }} />
        <Typography sx={{ fontSize: '0.70rem', fontWeight: 700, color: '#d1fae5' }}>
          سامانهٔ رفاهی و بازار خصوصی ساکنان برج
        </Typography>
      </Stack>

      {/* آیکون هاله‌دار مرکزی */}
      <Box sx={{ position: 'relative', mt: 3, mb: 1.6 }}>
        <Box sx={{
          width: 96, height: 96, borderRadius: '50%',
          border: '1.5px dashed rgba(148,163,255,0.45)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', position: 'relative',
          boxShadow: '0 0 40px rgba(124,58,237,0.35)',
        }}>
          <Box sx={{
            width: 58, height: 58, borderRadius: '18px', display: 'flex', alignItems: 'center', justifyContent: 'center',
            background: 'linear-gradient(135deg,#6366f1 0%,#8b5cf6 100%)',
            boxShadow: '0 10px 28px rgba(99,102,241,0.5), inset 0 1px 0 rgba(255,255,255,0.3)',
            '& svg': { color: '#fff', fontSize: 30 },
          }}>
            <HomeWorkRounded />
          </Box>
          <Box sx={{ position: 'absolute', top: 6, insetInlineEnd: 4, width: 9, height: 9, borderRadius: '50%', bgcolor: '#2dd4bf', boxShadow: '0 0 10px #2dd4bf' }} />
        </Box>
      </Box>

      <Typography sx={{
        fontSize: { xs: '1.7rem', sm: '2rem' }, fontWeight: 900, letterSpacing: 0.5,
        background: BRAND_GRADIENT, WebkitBackgroundClip: 'text', backgroundClip: 'text',
        WebkitTextFillColor: 'transparent',
      }}>
        بازار برج
      </Typography>
      <Typography variant="body2" sx={{
        color: TXT_SUB, textAlign: 'center', mt: 1.2, lineHeight: 2,
        fontSize: '0.78rem', maxWidth: 330,
      }}>
        بازار خصوصی خرید و فروش امن بین ساکنان یک برج؛ از عرضه و پرداخت تا تحویل با کد یک‌بارمصرف،
        حکمرانی مستقل و مرکز رفاه — همه در یک سامانهٔ شفاف.
      </Typography>

      {/* شبکهٔ ۲×۲ ویژگی‌ها */}
      <Box sx={{
        display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1.2, width: '100%', mt: 2.6,
      }}>
        {features.map((f) => (
          <Box key={f.t} sx={{
            borderRadius: '14px', p: 1.3, bgcolor: 'rgba(148,163,255,0.07)',
            border: '1px solid rgba(148,163,255,0.16)',
            transition: 'all .2s ease', '&:hover': { bgcolor: 'rgba(148,163,255,0.12)', transform: 'translateY(-2px)' },
          }}>
            <Stack direction="row" alignItems="center" spacing={1}>
              <Box sx={{
                width: 28, height: 28, borderRadius: '9px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: f.g, flexShrink: 0, '& svg': { color: '#fff', fontSize: 15 },
              }}>{f.icon}</Box>
              <Typography sx={{ fontSize: '0.74rem', fontWeight: 800 }}>{f.t}</Typography>
            </Stack>
            <Typography variant="caption" sx={{ color: 'rgba(203,213,255,0.62)', display: 'block', mt: 0.7, lineHeight: 1.7, fontSize: '0.62rem' }}>
              {f.d}
            </Typography>
          </Box>
        ))}
      </Box>

      {/* نوار آمار با جداکنندهٔ نقطه‌چین */}
      <Stack direction="row" alignItems="center" justifyContent="center" sx={{ width: '100%', mt: 'auto', pt: 2.6 }}>
        {stats.map((st, i) => (
          <Stack key={st.l} alignItems="center" spacing={0.4} sx={{
            flex: 1,
            borderInlineStart: i > 0 ? '1px dotted rgba(148,163,255,0.35)' : 'none',
          }}>
            <Typography sx={{ fontSize: '1.05rem', fontWeight: 900, color: '#f8fafc' }}>{st.v}</Typography>
            <Typography variant="caption" sx={{ color: 'rgba(203,213,255,0.60)', fontSize: '0.60rem', fontWeight: 600 }}>
              {st.l}
            </Typography>
          </Stack>
        ))}
      </Stack>
    </Box>
  )
}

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
      borderRadius: '13px', bgcolor: 'rgba(148,163,255,0.09)',
      '&:hover': { bgcolor: 'rgba(148,163,255,0.14)' },
      '&.Mui-focused': { bgcolor: 'rgba(148,163,255,0.13)', boxShadow: 'none' },
      '& fieldset': { borderColor: 'rgba(148,163,255,0.35)' },
      '&:hover fieldset': { borderColor: 'rgba(165,180,252,0.7)' },
      '&.Mui-focused fieldset': { borderColor: MINT, borderWidth: '1.5px' },
    },
    '& .MuiInputBase-input': { color: '#f8fafc', fontSize: '0.95rem', fontWeight: 700 },
    '& .MuiInputLabel-root': { color: 'rgba(203,213,255,0.9)', fontWeight: 700 },
    '& .MuiInputLabel-root.Mui-focused': { color: MINT },
  } as const

  const ctaSx = {
    borderRadius: '13px', py: 1.45, fontSize: '0.95rem', fontWeight: 800,
    background: CTA_GRADIENT, color: '#ffffff',
    boxShadow: '0 10px 28px rgba(124,58,237,0.40)',
    '&:hover': { background: CTA_GRADIENT, transform: 'translateY(-1px)', boxShadow: '0 14px 36px rgba(124,58,237,0.5)' },
    '&.Mui-disabled': { background: 'linear-gradient(135deg, rgba(124,58,237,0.40) 0%, rgba(139,92,246,0.30) 100%)', color: 'rgba(255,255,255,0.9)', boxShadow: 'none' },
    transition: 'all .2s ease',
  } as const

  const cardSx = {
    borderRadius: '20px', color: '#f8fafc',
    bgcolor: 'rgba(15,22,52,0.72)', border: '1px solid rgba(148,163,255,0.18)',
    backdropFilter: 'blur(26px) saturate(1.6)', WebkitBackdropFilter: 'blur(26px) saturate(1.6)',
    boxShadow: '0 30px 80px rgba(3,6,30,0.55), inset 0 1px 0 rgba(255,255,255,0.06)',
    animation: 'rise .5s ease both', position: 'relative',
  } as const

  return (
    <Box sx={{
      minHeight: '100dvh', position: 'relative', overflow: 'hidden',
      display: 'flex', alignItems: 'center', justifyContent: 'center', p: { xs: 2, sm: 3 },
      background: [
        'radial-gradient(1000px 560px at 88% -12%, rgba(124,58,237,0.22) 0%, transparent 62%)',
        'radial-gradient(760px 480px at -8% 84%, rgba(45,212,191,0.10) 0%, transparent 60%)',
        'linear-gradient(155deg, #0c1130 0%, #0a0e27 48%, #070a1d 100%)',
      ].join(', '),
    }}>
      <Beams />

      {/* دو کارت مدل مرجع: معرفی (راست) + فرم ورود (چپ) — در موبایل فرم بالا */}
      <Stack direction={{ xs: 'column-reverse', md: 'row' }} spacing={{ xs: 2.2, md: 3.4 }}
        sx={{ position: 'relative', width: '100%', maxWidth: 950, alignItems: 'stretch', justifyContent: 'center' }}>

        <BrandCard />

        {/* کارت فرم ورود */}
        <Box sx={{
          ...cardSx, flex: '1 1 54%', maxWidth: 430, width: '100%', mx: 'auto',
          p: { xs: 2.8, sm: 3.4 }, display: 'flex', flexDirection: 'column',
        }}>
          <Stack alignItems="center" sx={{ mb: 2.4 }}>
            <Box sx={{
              width: 54, height: 54, borderRadius: '15px', mb: 1.6, display: 'flex',
              alignItems: 'center', justifyContent: 'center',
              background: 'linear-gradient(135deg,#6366f1 0%,#8b5cf6 100%)',
              boxShadow: '0 10px 26px rgba(99,102,241,0.45), inset 0 1px 0 rgba(255,255,255,0.25)',
              animation: 'pop .45s ease both', '& svg': { color: '#fff', fontSize: 27 },
            }}>
              <HomeWorkRounded />
            </Box>
            <Typography sx={{ fontSize: '1.02rem', fontWeight: 800, letterSpacing: 0.2 }}>ورود به بازار برج</Typography>
            <Typography variant="caption" sx={{ color: TXT_SUB, mt: 0.5, fontSize: '0.70rem' }}>
              برای ادامه، حساب کاربری خود را وارد کنید
            </Typography>
          </Stack>

          {step === 'phone' ? (
            <Stack spacing={2.2} component="form"
              onSubmit={(e) => { e.preventDefault(); void requestOtp() }}
              sx={{ animation: 'rise .4s ease both' }}>
              <TextField
                label="شمارهٔ موبایل"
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
                      <PhoneIphoneRounded sx={{ color: MINT, fontSize: 20 }} />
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
                sx={ctaSx}
              >
                {busy ? <CircularProgress size={22} sx={{ color: '#ffffff' }} /> : 'دریافت کد ورود'}
              </Button>
            </Stack>
          ) : (
            <Stack spacing={2.2} component="form"
              onSubmit={(e) => { e.preventDefault(); void verify() }}
              sx={{ animation: 'rise .4s ease both' }}>
              <Box sx={{ textAlign: 'center' }}>
                <Typography sx={{ fontSize: '0.92rem', fontWeight: 800 }}>کد ۶ رقمی پیامک‌شده را وارد کنید</Typography>
                <Stack direction="row" alignItems="center" justifyContent="center" spacing={1} sx={{ mt: 0.6 }}>
                  <Typography variant="body2" sx={{ color: TXT_SUB, fontWeight: 600 }} dir="ltr">
                    {phone}
                  </Typography>
                  <Box
                    component="button"
                    type="button"
                    onClick={() => { setStep('phone'); setError(null); setCode('') }}
                    sx={{
                      display: 'inline-flex', alignItems: 'center', gap: 0.4, border: 'none', cursor: 'pointer',
                      bgcolor: 'transparent', color: MINT, fontSize: '0.72rem', fontWeight: 700,
                      '& svg': { fontSize: 13 }, '&:hover': { opacity: 0.85 }, p: 0,
                    }}
                  >
                    <EditRounded /> ویرایش
                  </Box>
                </Stack>
              </Box>

              <OtpBoxes value={code} onChange={setCode} disabled={busy} autoFocus />

              {needsPin && (
                <TextField
                  label="PIN ابرمدیر"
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
                        <LockPersonRounded sx={{ color: MINT, fontSize: 20 }} />
                      </InputAdornment>
                    ),
                  }}
                  sx={fieldSx}
                />
              )}

              {/* نوار زمان و ارسال مجدد */}
              <Stack alignItems="center" spacing={1}>
                <Box sx={{
                  width: '100%', height: 3, borderRadius: 2, overflow: 'hidden',
                  bgcolor: 'rgba(148,163,255,0.10)',
                }}>
                  <Box sx={{
                    height: '100%', bgcolor: 'rgba(139,92,246,0.75)', borderRadius: 2,
                    width: secondsLeft > 0 ? `${(secondsLeft / 180) * 100}%` : '0%',
                    transition: 'width 1s linear',
                  }} />
                </Box>
                <Button
                  variant="text"
                  size="small"
                  disabled={busy || secondsLeft > 0}
                  onClick={requestOtp}
                  sx={{ color: secondsLeft > 0 ? 'rgba(226,232,255,0.4)' : MINT, fontWeight: 700, fontSize: '0.76rem' }}
                >
                  {secondsLeft > 0 ? `ارسال مجدد تا ${secondsLeft.toLocaleString('fa-IR')} ثانیه` : 'ارسال مجدد کد'}
                </Button>
              </Stack>

              {devCode && (
                <Box
                  onClick={() => setCode(devCode)}
                  sx={{
                    alignSelf: 'center', px: 1.7, py: 0.75, borderRadius: '11px', cursor: 'pointer',
                    bgcolor: 'rgba(45,212,191,0.12)', border: '1px dashed rgba(94,234,212,0.55)',
                    color: '#ccfbf1', fontSize: '0.74rem', fontWeight: 800,
                    '&:hover': { bgcolor: 'rgba(45,212,191,0.16)' }, transition: 'all .15s ease',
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
                sx={ctaSx}
              >
                {busy ? <CircularProgress size={22} sx={{ color: '#ffffff' }} /> : 'ورود به سامانه'}
              </Button>
            </Stack>
          )}

          {/* جداکنندهٔ ↓ — مطابق مدل مرجع */}
          <Stack alignItems="center" sx={{ my: 1.8 }}>
            <Typography sx={{ color: 'rgba(203,213,255,0.55)', fontSize: '0.85rem', lineHeight: 1 }}>⌄</Typography>
          </Stack>

          {/* ورود آزمایشی تک‌کلیکی */}
          <Box
            component="button"
            type="button"
            disabled={busy}
            onClick={() => { void demoLogin(DEMO_ACCOUNTS[3]) }}
            sx={{
              display: 'flex', alignItems: 'center', gap: 1.2, width: '100%', textAlign: 'start',
              cursor: busy ? 'wait' : 'pointer', p: 0, border: '1px solid rgba(148,163,255,0.35)',
              bgcolor: 'rgba(148,163,255,0.07)', borderRadius: '13px', px: 1.6, py: 1.1,
              transition: 'all .2s ease',
              '&:hover:not(:disabled)': { bgcolor: 'rgba(148,163,255,0.12)', transform: 'translateY(-1px)', borderColor: 'rgba(165,180,252,0.6)' },
              '&:disabled': { opacity: 0.5 },
            }}
          >
            <Box sx={{
              width: 34, height: 34, borderRadius: '10px', display: 'flex', alignItems: 'center', justifyContent: 'center',
              bgcolor: 'rgba(139,92,246,0.18)', border: '1px solid rgba(167,139,250,0.5)', flexShrink: 0,
              '& svg': { color: '#c4b5fd', fontSize: 18 },
            }}>
              <BoltRounded />
            </Box>
            <Box sx={{ flex: 1 }}>
              <Typography sx={{ fontSize: '0.80rem', fontWeight: 800, color: '#f8fafc' }}>
                ورود آزمایشی تک‌کلیکی سامانه
              </Typography>
              <Typography variant="caption" sx={{ color: 'rgba(203,213,255,0.60)', fontSize: '0.62rem', display: 'block', mt: 0.2 }}>
                به‌عنوان ساکن خریدار — بدون نیاز به کد (حالت توسعه)
              </Typography>
            </Box>
          </Box>

          {/* چیپ نقش‌ها */}
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 0.8, justifyContent: 'center', mt: 1.4 }}>
            {DEMO_ACCOUNTS.map((acc) => (
              <Box
                key={acc.phone}
                component="button"
                type="button"
                disabled={busy}
                onClick={() => { void demoLogin(acc) }}
                sx={{
                  display: 'inline-flex', alignItems: 'center', gap: 0.8, cursor: busy ? 'wait' : 'pointer',
                  border: `1px solid ${acc.color}77`, bgcolor: acc.tint,
                  borderRadius: '999px', px: 1.3, py: 0.55, transition: 'all .18s ease', p: 0,
                  '&:hover:not(:disabled)': {
                    bgcolor: `${acc.color}2e`, borderColor: acc.color,
                    transform: 'translateY(-1px)', boxShadow: `0 5px 16px ${acc.color}44`,
                  },
                  '&:disabled': { opacity: 0.45 },
                }}
              >
                <Box sx={{ width: 7, height: 7, borderRadius: '50%', flexShrink: 0, bgcolor: acc.color, boxShadow: `0 0 7px ${acc.color}` }} />
                <Typography component="span" sx={{ color: '#e2e8ff', fontWeight: 800, fontSize: '0.68rem' }}>
                  {acc.name}
                </Typography>
              </Box>
            ))}
          </Stack>

          {/* داشبورد موبایل / APK — دکمهٔ خط‌چین فیروزه‌ای مدل مرجع */}
          <Button
            variant="outlined" size="large" href={APK_URL} target="_blank" rel="noopener"
            startIcon={<AndroidRounded />}
            sx={{
              mt: 1.6, borderRadius: '13px', py: 1.15, fontWeight: 800, fontSize: '0.82rem',
              color: '#5eead4', borderColor: 'rgba(45,212,191,0.55)', borderWidth: '1.5px',
              borderStyle: 'dashed', bgcolor: 'rgba(45,212,191,0.06)',
              '&:hover': { borderColor: '#2dd4bf', bgcolor: 'rgba(45,212,191,0.12)', transform: 'translateY(-1px)', boxShadow: '0 8px 22px rgba(45,212,191,0.25)' },
              transition: 'all .2s ease',
            }}>
            داشبورد نسخهٔ موبایل (اندروید)
          </Button>

          <Typography variant="caption" component="a" href="/join"
            sx={{ display: 'block', textAlign: 'center', mt: 1.8, color: MINT, textDecoration: 'none',
                  fontWeight: 800, cursor: 'pointer', fontSize: '0.76rem', '&:hover': { opacity: 0.85 } }}>
            می‌خواهید ثبت‌نام شوید؟
          </Typography>

          <Typography variant="caption" sx={{
            display: 'block', textAlign: 'center', mt: 1.6, color: 'rgba(203,213,255,0.55)', fontWeight: 600, fontSize: '0.64rem',
          }}>
            نسخهٔ {APP_VERSION.replace('v', '')} — همهٔ نشست‌ها با کد یک‌بارمصرف محافظت می‌شوند
          </Typography>
        </Box>
      </Stack>
    </Box>
  )
}
