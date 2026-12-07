/** صفحهٔ ورود — طراحی دوپانل با گرادیان، کارت شیشه‌ای، جریان دومرحله‌ای (موبایل → کد) */
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import IconButton from '@mui/material/IconButton'
import InputAdornment from '@mui/material/InputAdornment'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import ArrowBackRounded from '@mui/icons-material/ArrowBackRounded'
import LockRounded from '@mui/icons-material/LockRounded'
import PhoneIphoneRounded from '@mui/icons-material/PhoneIphoneRounded'
import SendRounded from '@mui/icons-material/SendRounded'
import VerifiedUserRounded from '@mui/icons-material/VerifiedUserRounded'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import { useAuth } from '../../state/auth'

/** نقاشی برداری برج — خطوط ظریف با پنجره‌های روشن */
function TowerArt() {
  return (
    <svg viewBox="0 0 240 300" width="180" height="230" aria-hidden="true" fill="none">
      <defs>
        <linearGradient id="tw" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#7fe6cf" stopOpacity="0.95" />
          <stop offset="100%" stopColor="#2c9c85" stopOpacity="0.5" />
        </linearGradient>
      </defs>
      <rect x="70" y="40" width="100" height="240" rx="14" stroke="url(#tw)" strokeWidth="2.4" />
      <line x1="70" y1="90" x2="170" y2="90" stroke="#7fe6cf" strokeOpacity="0.35" strokeWidth="1.6" />
      <line x1="70" y1="150" x2="170" y2="150" stroke="#7fe6cf" strokeOpacity="0.35" strokeWidth="1.6" />
      <line x1="70" y1="210" x2="170" y2="210" stroke="#7fe6cf" strokeOpacity="0.35" strokeWidth="1.6" />
      {[64, 96, 128].map((y) =>
        [88, 118, 148].map((x) => (
          <rect key={`${x}-${y}`} x={x} y={y} width="16" height="18" rx="3.5"
            fill={(x + y) % 42 === 0 ? '#9ff0dc' : '#ffffff'}
            fillOpacity={(x + y) % 42 === 0 ? 0.9 : 0.16} />
        )),
      )}
      <rect x="104" y="18" width="32" height="22" rx="6" stroke="url(#tw)" strokeWidth="2.4" />
      <line x1="120" y1="8" x2="120" y2="18" stroke="#7fe6cf" strokeWidth="2.4" strokeDasharray="3 4" />
      <circle cx="120" cy="6" r="3" fill="#ffd8a8" />
      <ellipse cx="120" cy="290" rx="86" ry="6" fill="#7fe6cf" fillOpacity="0.18" />
    </svg>
  )
}

const FEATURES: { title: string; desc: string }[] = [
  { title: 'فروشگاه اختصاصی برج', desc: 'خرید از همسایه‌های تأییدشده، با مجوز صریح مدیریت برج' },
  { title: 'سفارش چندفروشنده‌ای', desc: 'سبد خرید از چند فروشنده، انجام مستقل هر بخش' },
  { title: 'تأمین از زنجیره', desc: 'هم‌زمانی موجودی و سفارش با سامانهٔ زنجیرهٔ تأمین' },
  { title: 'تحویل مطمئن', desc: 'کد تحویل یک‌بارمصرف و اعلان در هر مرحله' },
]

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()

  const [step, setStep] = useState<'phone' | 'code'>('phone')
  const [phone, setPhone] = useState('')
  const [code, setCode] = useState('')
  const [pin, setPin] = useState('')
  const [needsPin, setNeedsPin] = useState(false)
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
      setStep('code')
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'خطای شبکه؛ دوباره تلاش کنید')
    } finally {
      setBusy(false)
    }
  }

  const verify = async () => {
    setError(null)
    setBusy(true)
    try {
      await login(phone.trim(), code.trim(), needsPin && pin ? pin.trim() : undefined)
      navigate('/', { replace: true })
    } catch (e) {
      if (e instanceof ApiError) {
        setError(e.message)
        if (e.code === 'admin_pin_required') setNeedsPin(true)
      } else setError('خطای شبکه؛ دوباره تلاش کنید')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Box sx={{
      minHeight: '100dvh',
      display: 'grid',
      gridTemplateColumns: { xs: '1fr', md: '1.15fr 1fr' },
      background: { xs: 'radial-gradient(1200px 600px at 80% -10%, #0e7c66 0%, #052e26 55%, #031f1a 100%)',
                    md: 'linear-gradient(115deg, #031f1a 0%, #052e26 55%, #0b5e4f 100%)' },
    }}>
      {/* ---------- پانل برند ---------- */}
      <Box sx={{
        position: 'relative', overflow: 'hidden', color: '#fff',
        display: { xs: 'none', md: 'flex' }, flexDirection: 'column',
        justifyContent: 'space-between', p: { md: 5, lg: 7 },
      }}>
        {/* هاله‌های تزئینی */}
        <Box sx={{
          position: 'absolute', width: 420, height: 420, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(127,230,207,0.20) 0%, rgba(127,230,207,0) 70%)',
          top: -140, right: -120,
        }} />
        <Box sx={{
          position: 'absolute', width: 320, height: 320, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(255,216,168,0.16) 0%, rgba(255,216,168,0) 70%)',
          bottom: -100, left: -80,
        }} />
        <Box sx={{
          position: 'absolute', inset: 0, opacity: 0.08,
          backgroundImage: 'radial-gradient(rgba(255,255,255,.8) 1px, transparent 1px)',
          backgroundSize: '26px 26px',
        }} />

        <Stack direction="row" alignItems="center" spacing={1.5} sx={{ position: 'relative' }}>
          <Box sx={{
            width: 44, height: 44, borderRadius: 2.5, display: 'flex', alignItems: 'center', justifyContent: 'center',
            background: 'linear-gradient(135deg, #7fe6cf, #0e7c66)', boxShadow: '0 8px 24px rgba(0,0,0,.35)',
          }}>
            <VerifiedUserRounded sx={{ color: '#04241e', fontSize: 26 }} />
          </Box>
          <Typography variant="h6" fontWeight={700} sx={{ letterSpacing: 0.5 }}>بازار برج</Typography>
        </Stack>

        <Stack spacing={2.5} sx={{ position: 'relative', maxWidth: 520 }}>
          <TowerArt />
          <Typography variant="h3" fontWeight={800} sx={{ lineHeight: 1.35, fontSize: { md: '1.9rem', lg: '2.3rem' } }}>
            بازار خصوصی ساکنان برج،<br />متصل به زنجیرهٔ تأمین
          </Typography>
          <Typography variant="body1" sx={{ color: 'rgba(255,255,255,.72)', lineHeight: 2 }}>
            فقط ساکنان تأییدشده، فقط فروشندگان مجاز؛ خرید و فروش در همان برج — با تأمین هم‌زمان از موجودی همسایه‌ها و زنجیرهٔ تأمین.
          </Typography>
        </Stack>

        <Stack spacing={1.6} sx={{ position: 'relative' }}>
          {FEATURES.map((f) => (
            <Stack key={f.title} direction="row" alignItems="flex-start" spacing={1.5}>
              <Box sx={{ mt: 0.75, width: 8, height: 8, borderRadius: '50%', bgcolor: '#7fe6cf', flexShrink: 0 }} />
              <Box>
                <Typography variant="body1" fontWeight={700}>{f.title}</Typography>
                <Typography variant="body2" sx={{ color: 'rgba(255,255,255,.62)' }}>{f.desc}</Typography>
              </Box>
            </Stack>
          ))}
        </Stack>
      </Box>

      {/* ---------- پانل فرم ---------- */}
      <Box sx={{
        display: 'flex', alignItems: 'center', justifyContent: 'center', p: { xs: 2.5, md: 4 },
        background: { xs: undefined, md: 'linear-gradient(180deg, rgba(3,31,26,0.25), rgba(3,31,26,0.6))' },
      }}>
        <Card sx={{
          width: '100%', maxWidth: 430, borderRadius: 5, overflow: 'visible',
          bgcolor: 'rgba(255,255,255,0.94)', backdropFilter: 'blur(10px)',
          boxShadow: '0 30px 90px rgba(2,24,20,.45)', px: { xs: 3, sm: 4.5 }, py: { xs: 4, sm: 5 },
        }}>
          <Stack alignItems="center" sx={{ mb: 3.5 }}>
            <Box sx={{
              width: 64, height: 64, borderRadius: '22px', mb: 2,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              background: 'linear-gradient(135deg, #0e7c66, #0b5e4f)',
              boxShadow: '0 12px 30px rgba(14,124,102,.35)',
            }}>
              <VerifiedUserRounded sx={{ color: '#eafff8', fontSize: 32 }} />
            </Box>
            <Typography variant="h6" fontWeight={800} color="#052e26">ورود به بازار برج</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              {step === 'phone' ? 'با شمارهٔ موبایل ساکنان وارد شوید' : 'کد ارسال‌شده را وارد کنید'}
            </Typography>
          </Stack>

          {step === 'phone' ? (
            <Stack spacing={2.5} component="form"
              onSubmit={(e) => { e.preventDefault(); void requestOtp() }}>
              <TextField
                label="شماره موبایل"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="09xxxxxxxxx"
                dir="ltr"
                inputMode="numeric"
                disabled={busy}
                autoFocus
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <PhoneIphoneRounded color="primary" />
                    </InputAdornment>
                  ),
                }}
                sx={{ '& .MuiOutlinedInput-root': { borderRadius: 3 } }}
              />
              {error && <Typography variant="body2" color="error" role="alert">{error}</Typography>}
              <Button
                type="submit"
                variant="contained"
                size="large"
                disabled={busy || !phone.trim()}
                sx={{ borderRadius: 3, py: 1.4, fontSize: '1rem' }}
              >
                {busy ? <CircularProgress size={24} color="inherit" /> : 'دریافت رمز یک‌بارمصرف'}
              </Button>
              <Typography variant="caption" color="text.secondary" sx={{ textAlign: 'center' }}>
                عضو نیستید؟ با ورود، درخواست عضویت با کد برج می‌دهید — تأیید نهایی با مدیریت برج است.
              </Typography>
            </Stack>
          ) : (
            <Stack spacing={2.5} component="form"
              onSubmit={(e) => { e.preventDefault(); void verify() }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center">
                <IconButton size="small" aria-label="بازگشت"
                  onClick={() => { setStep('phone'); setError(null); setCode('') }}>
                  <ArrowBackRounded fontSize="small" />
                </IconButton>
                <Typography variant="caption" color="text.secondary">
                  {secondsLeft > 0
                    ? `ارسال مجدد تا ${secondsLeft.toLocaleString('fa-IR')} ثانیه`
                    : 'می‌توانید کد جدید بگیرید'}
                </Typography>
              </Stack>

              <TextField
                label="رمز یک‌بارمصرف"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
                dir="ltr"
                inputMode="numeric"
                disabled={busy}
                autoFocus
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <LockRounded color="primary" />
                    </InputAdornment>
                  ),
                }}
                sx={{ '& .MuiOutlinedInput-root': { borderRadius: 3 } }}
              />
              {needsPin && (
                <TextField
                  label="PIN مدیر"
                  value={pin}
                  onChange={(e) => setPin(e.target.value)}
                  dir="ltr"
                  type="password"
                  disabled={busy}
                  sx={{ '& .MuiOutlinedInput-root': { borderRadius: 3 } }}
                />
              )}
              {devCode && (
                <Chip
                  icon={<SendRounded />}
                  label={`حالت توسعه — کد شما: ${devCode}`}
                  sx={{ alignSelf: 'flex-start', bgcolor: 'rgba(14,124,102,.08)', color: '#0b5e4f', fontWeight: 700 }}
                  onClick={() => setCode(devCode)}
                />
              )}
              {error && <Typography variant="body2" color="error" role="alert">{error}</Typography>}
              <Button
                type="submit"
                variant="contained"
                size="large"
                disabled={busy || !code.trim()}
                sx={{ borderRadius: 3, py: 1.4, fontSize: '1rem' }}
              >
                {busy ? <CircularProgress size={24} color="inherit" /> : 'ورود به حساب'}
              </Button>
              <Button variant="text" size="small" disabled={busy || secondsLeft > 0} onClick={requestOtp}>
                ارسال مجدد کد
              </Button>
            </Stack>
          )}
        </Card>
      </Box>
    </Box>
  )
}
