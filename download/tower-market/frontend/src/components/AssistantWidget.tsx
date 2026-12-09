/** ویجت دستیار هوشمند بازار برج — پایین‌چپ، در همهٔ صفحه‌ها
 *  چت + پایگاه دانش سامانه + اجرای اقدامات: ناوبری، تغییر تم، وضعیت سفارش، سبد، اعلان‌ها */
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import IconButton from '@mui/material/IconButton'
import InputBase from '@mui/material/InputBase'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import AutoAwesomeRounded from '@mui/icons-material/AutoAwesomeRounded'
import CloseRounded from '@mui/icons-material/CloseRounded'
import SendRounded from '@mui/icons-material/SendRounded'
import { useEffect, useRef, useState } from 'react'
import { api, ApiError, getTokens } from '../api/client'
import { router } from '../App'
import { useAuth } from '../state/auth'
import { useThemeMode } from '../state/themeMode'

interface Msg { role: 'user' | 'agent'; text: string }

const QUICK_LOGGED = ['وضعیت سفارش‌های من', 'سبد خرید من', 'اعلان‌های من', 'فروشندهٔ خرد شویم؟', 'کد تحویل چیست؟']
const QUICK_GUEST = ['سامانه چیست و چگونه کار می‌کند؟', 'چطور عضو برج شوم؟', 'چطور فروشندهٔ خرد شوم؟', 'پرداخت و تحویل چگونه است؟', 'امنیت سامانه چقدر است؟']

const STATUS_FA: Record<string, string> = {
  pending_payment: 'در انتظار پرداخت', paid: 'پرداخت‌شده', processing: 'در حال آماده‌سازی',
  ready: 'آمادهٔ تحویل', delivered: 'تحویل‌شده', cancelled: 'لغوشده', closed: 'بسته‌شده',
}

/** پاسخ‌های دانشی — کلیدواژه‌ها → پاسخ */
const KNOWLEDGE: Array<{ keys: string[]; reply: string }> = [
  { keys: ['سامانه چیست', 'چیست', 'چیه', 'معرفی', 'بازار برج چطور', 'این سامانه'], reply: '«بازار برج» سامانهٔ رفاهی و خرید خصوصی ساکنان یک برج است؛ ساکنان به‌عنوان فروشندهٔ خرد کالا و خدمات عرضه می‌کنند و بقیه ساکنان همان برج خرید، پرداخت آنلاین، تحویل با کد و نظردهی را در همین سامانه انجام می‌دهند.\n\nبرای آشنایی کامل، صفحهٔ «آشنایی با سامانه» (/intro) را ببینید — می‌توانید بنویسید: «صفحهٔ معرفی را باز کن».' },
  { keys: ['عضو', 'عضویت', 'کد برج', 'join'], reply: 'برای عضویت:\n۱) با شمارهٔ موبایل و کد پیامکی وارد شوید\n۲) از منوی «عضویت در برج‌ها» کد برج را ثبت کنید (برج نمونهٔ دمو: NGIN100)\n۳) مدیر برج تأیید می‌کند و فروشگاه برج برایتان باز می‌شود.\n\nاگر وارد شده‌اید، می‌توانم صفحهٔ عضویت را باز کنم — بنویسید: «عضویت».' },
  { keys: ['فروشنده', 'فروشندگی', 'عرضه', 'بفروشم', 'کالا ثبت'], reply: 'فروشندهٔ خرد شدن در ۳ قدم:\n۱) بعد از عضویت، از بخش «فروشندهٔ خرد شوید» درخواست بدهید\n۲) مدیر برج تأیید می‌کند\n۳) در پنل فروشنده، کالا را با عنوان، دسته، تصویر (تا ۴ عکس)، قیمت و موجودی ثبت کنید؛ بعد از تأیید مدیر عرضه فعال می‌شود.\n\nگزارش فروش و تسویه هم در پنل فروشنده است.' },
  { keys: ['پرداخت', 'درگاه', 'پول', 'تسویه', 'واریز'], reply: 'پرداخت از درگاه آنلاین داخل خود سامانه انجام می‌شود و برای هر فروشنده رسید مجزا صادر می‌شود. پس از پرداخت، فروشنده سفارش را می‌پذیرد و آماده می‌کند. تسویهٔ فروشندگان هم به‌صورت دوره‌ای توسط مدیر برج در بخش «گزارش فروش و تسویه» انجام می‌شود.' },
  { keys: ['تحویل', 'کد تحویل', 'پیک', 'دریافت سفارش', 'لابی'], reply: 'چرخهٔ تحویل:\n۱) فروشنده سفارش را می‌پذیرد و آماده می‌کند\n۲) وقتی وضعیت «آمادهٔ تحویل» شد، کد یک‌بارمصرف در جزئیات سفارش شما ظاهر می‌شود\n۳) در لابی یا پارکینگ برج، کد را به فروشنده/نمایندهٔ تحویل می‌دهید تا تحویل ثبت شود.\n\nروش دیگر: خودتان با کد، تحویل را تأیید کنید.' },
  { keys: ['نظر', 'امتیاز', 'ستاره', 'review'], reply: 'پس از تحویل سفارش، در جزئیات همان زیرسفارش دکمهٔ «ثبت نظر و امتیاز» فعال می‌شود: امتیاز ۴ ستاره (ضعیف، متوسط، خوب، عالی) + متن دلخواه. نظر شما با نام نمایشی‌تان در صفحهٔ همان کالا نمایش داده می‌شود و امتیاز تجمیعی فروشنده را می‌سازد.' },
  { keys: ['امنیت', 'امن', 'حریم', 'اطلاعات'], reply: 'امنیت: ورود فقط با OTP موبایل؛ دسترسی‌ها بر اساس نقش (ساکن، فروشنده، پیک، مدیر، ابرمدیر) کنترل می‌شود؛ شمارهٔ تماس خریدار فقط بعد از پرداخت برای تحویل نمایان می‌شود؛ کد تحویل فقط خود خریدار می‌بیند و همهٔ اقدامات حساس در لاگ ممیزی ثبت می‌شود.' },
  { keys: ['دسته', 'قوانین', 'ممنوع', 'چه چیزی بفروشم'], reply: 'مدیر برج دسته‌های مجاز بازار را تعیین می‌کند (بخش «قوانین بازار»): حداقل/حداکثر قیمت، دسته‌های ممنوعه، فعال‌بودن نظردهی و مهلت پرداخت. عرضه‌های جدید هم قبل از فعال‌شدن توسط مدیر تأیید می‌شوند.' },
  { keys: ['تم شب', 'تم روز', 'ظاهر', 'شکل', 'پوسته'], reply: 'می‌توانم تم را همین‌جا عوض کنم! بنویسید «تم شب» یا «تم روز» — یا از آیکون ماه/خورشید در هدر استفاده کنید. انتخاب در مرورگرتان ذخیره می‌شود.' },
  { keys: ['مقایسه', 'قیمت', 'ارزان'], reply: 'در صفحهٔ هر کالا بخش «مقایسهٔ قیمت در دستهٔ مشابه» هست: قیمت کالای حاضر با ارزان‌ترین، میانگین و گران‌ترین کالاهای همان دسته مقایسه می‌شود و کارت کالاهای مشابه هم زیرش آمده است. بنویسید «فروشگاه» تا برچسب‌ها را ببینید.' },
  { keys: ['تصویر', 'عکس', 'گالری'], reply: 'فروشنده‌ها در فرم ثبت عرضه تا ۴ تصویر از کالا الصاق می‌کنند (JPG/PNG/WebP تا ۲ مگابایت). تصاویر در گالری لندینگ کالا، کارت محصول و کالاهای مشابه نمایش داده می‌شوند.' },
]

const NAV_ITEMS: Array<{ keys: string[]; path: string; label: string }> = [
  { keys: ['فروشگاه', 'برچسب', 'کالاها', 'محصولات', 'صفحهٔ اصلی'], path: '/market', label: 'فروشگاه برج' },
  { keys: ['سبد'], path: '/cart', label: 'سبد خرید' },
  { keys: ['سفارش', 'خریدهای', 'خرید من'], path: '/orders', label: 'سفارش‌های من' },
  { keys: ['پروفایل', 'حساب'], path: '/profile', label: 'پروفایل' },
  { keys: ['اعلان', 'پیام'], path: '/notifications', label: 'اعلان‌ها' },
  { keys: ['عضویت در برج', 'برج‌ها'], path: '/join', label: 'عضویت در برج‌ها' },
  { keys: ['پنل فروشنده'], path: '/seller', label: 'پنل فروشنده' },
  { keys: ['عرضه‌های من'], path: '/seller-offers', label: 'عرضه‌های من' },
  { keys: ['سفارش‌های دریافتی'], path: '/seller-orders', label: 'سفارش‌های دریافتی' },
  { keys: ['تسویه', 'گزارش فروش'], path: '/seller-settlements', label: 'گزارش فروش و تسویه' },
  { keys: ['مدیریت', 'داشبورد مدیر'], path: '/admin', label: 'داشبورد مدیریت' },
  { keys: ['صفحهٔ معرفی', 'معرفی', 'اینتروداکشن', '/intro', 'آشنایی'], path: '/intro', label: 'صفحهٔ معرفی سامانه' },
]

export default function AssistantWidget() {
  const { brand, mode, toggle } = useThemeMode()
  const { user, activeMarket } = useAuth()
  const [open, setOpen] = useState(false)
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [unread, setUnread] = useState(0)
  const msgsRef = useRef<HTMLDivElement>(null)

  // پیام خوش‌آمد متناسب با وضعیت ورود
  useEffect(() => {
    setMsgs([{
      role: 'agent',
      text: user
        ? `سلام ${user.full_name ?? ''}! 👋 دستیار هوشمند «بازار برج» هستم؛ دربارهٔ سفارش‌ها، سبد خرید، فروشندگی و هر بخش سامانه می‌پرسید و اگر بخواهید، خودم همین‌جا اقدام می‌کنم — مثلاً تم را عوض می‌کنم یا صفحهٔ سفارش‌ها را باز می‌کنم.`
        : 'سلام! 👋 دستیار هوشمند «بازار برج» هستم؛ دربارهٔ سامانهٔ رفاهی برج — عضویت، خرید، فروشندگی، پرداخت و تحویل — می‌پرسید و راهنمایی می‌کنم. برای دیدن معرفی کامل، بنویسید: «صفحهٔ معرفی را باز کن».',
    }])
  }, [user?.id])

  useEffect(() => {
    if (msgsRef.current) msgsRef.current.scrollTop = msgsRef.current.scrollHeight
  }, [msgs, busy, open])

  const push = (m: Msg) => {
    setMsgs((prev) => [...prev, m])
    if (m.role === 'agent' && !open) setUnread((u) => u + 1)
  }

  /** هستهٔ عامل: تشخیص قصد → اقدام یا پاسخ دانشی */
  const think = async (text: string): Promise<string> => {
    const t = text.replace(/ی?می?خو?ا?م|لطفا|منو|باز کن|بازکن|برو|نمایش بده|چطور|چگونه| چیست|چیه|؟|\?/g, ' ').trim()

    // ۱) اقدام: تغییر تم
    if (/(تم شب|حالت شب|شب کن|تیره)/.test(text)) {
      if (mode !== 'night') toggle()
      return 'تم شب فعال شد 🌙 — پس‌زمینهٔ بنفش عمیق با سطوح شیشه‌ای. اگر دوست داشتید بنویسید «تم روز».'
    }
    if (/(تم روز|حالت روز|روز کن|روشن|شاد)/.test(text)) {
      if (mode !== 'day') toggle()
      return 'تم روز فعال شد ☀️ — روشن و خوانا با لهجهٔ بنفش. بنویسید «تم شب» برای حالت شب.'
    }
    if (/(تغییر تم|عوض کن تم|پوسته)/.test(text)) {
      toggle()
      return `تم به ${mode === 'day' ? 'شب 🌙' : 'روز ☀️'} تغییر کرد.`
    }

    // ۲) اقدام: وضعیت سفارش‌ها (نیاز به ورود)
    if (/(وضعیت|آخرین|سفارش)/.test(t) && /(سفارش|خرید)/.test(t)) {
      if (!getTokens()) return 'برای دیدن وضعیت سفارش‌ها ابتدا وارد شوید؛ بعد از ورود بنویسید «وضعیت سفارش‌های من». حالا می‌توانم صفحهٔ ورود را باز کنم — بنویسید «ورود».'
      try {
        const r = await api<{ items: Array<{ id: number; order_number: string; status: string; total_rials: number; created_at: string }> }>(
          `/me/orders?page=1&page_size=1&market_id=${activeMarket?.market_id ?? ''}`)
        const o = r.items?.[0]
        if (!o) return 'هنوز سفارشی ثبت نکرده‌اید. بنویسید «فروشگاه» تا برچسب‌های برج را ببینید!'
        return `آخرین سفارش شما:\n• شماره: ${o.order_number}\n• مبلغ: ${(o.total_rials / 10).toLocaleString('fa-IR')} تومان\n• وضعیت: ${STATUS_FA[o.status] ?? o.status}\n\nبرای جزئیات و کد تحویل بنویسید «سفارش‌های من» تا صفحه را باز کنم.`
      } catch (e: unknown) {
        return e instanceof ApiError ? `خطا در خواندن سفارش‌ها: ${e.message}` : 'خطای شبکه در خواندن سفارش‌ها.'
      }
    }

    // ۳) اقدام: خلاصهٔ سبد خرید
    if (/سبد/.test(t) && /(چی|خلاصه|چقدر|وضعیت|چه|مبلغ)/.test(t)) {
      if (!getTokens()) return 'برای دیدن سبد خرید ابتدا وارد شوید.'
      try {
        const r = await api<{ sellers: Array<{ items: Array<{ qty: number }>; total_rials: number }> }>(
          `/markets/${activeMarket?.market_id ?? 1}/cart`)
        const count = r.sellers.reduce((a: number, s: { items: unknown[] }) => a + s.items.length, 0)
        const total = r.sellers.reduce((a: number, s: { total_rials: number }) => a + s.total_rials, 0)
        return count === 0
          ? 'سبد خریدتان خالی است. بنویسید «فروشگاه» تا برچسب‌های برج را ببینید!'
          : `سبد شما ${count.toLocaleString('fa-IR')} قلم کالا به مبلغ ${(total / 10).toLocaleString('fa-IR')} تومان دارد. بنویسید «سبد خرید» تا صفحهٔ پرداخت را باز کنم.`
      } catch {
        return 'سبد خرید قابل خواندن نبود (شاید بازار فعالی ندارید). صفحهٔ سبد را می‌توانم باز کنم — بنویسید «سبد خرید».'
      }
    }

    // ۴) اقدام: اعلان‌های خوانده‌نشده
    if (/اعلان/.test(t) && /(چند|خوانده|وضعیت|خلاصه)/.test(t)) {
      if (!getTokens()) return 'برای دیدن اعلان‌ها ابتدا وارد شوید.'
      try {
        const r = await api<{ unread: number }>('/me/notifications?page=1&page_size=1')
        return r.unread > 0
          ? `${r.unread.toLocaleString('fa-IR')} اعلان خوانده‌نشده دارید. بنویسید «اعلان‌ها» تا صفحه را باز کنم.`
          : 'همهٔ اعلان‌ها را خوانده‌اید ✓'
      } catch { return 'خواندن اعلان‌ها ناموفق بود.' }
    }

    // ۵) اقدام: ورود
    if (/(ورود|لاگین|login)/.test(t)) {
      router.navigate('/login')
      return 'صفحهٔ ورود باز شد؛ شمارهٔ موبایل را بزنید و کد پیامکی را وارد کنید.'
    }

    // ۶) ناوبری: اولین تطبیق قصد
    for (const item of NAV_ITEMS) {
      if (item.keys.some((k) => text.includes(k))) {
        if (!getTokens() && !['/intro', '/login'].includes(item.path)) {
          return `برای ${item.label} ابتدا باید وارد شوید. بنویسید «ورود» تا صفحهٔ ورود باز شود.`
        }
        router.navigate(item.path)
        return `صفحهٔ «${item.label}» باز شد ✅`
      }
    }

    // ۷) دانش پایه
    for (const k of KNOWLEDGE) {
      if (k.keys.some((key) => text.includes(key))) return k.reply
    }

    // ۸) fallback راهنما
    return 'دستتان در همهٔ بخش‌ها باز است! 🙋 می‌توانید:\n• بپرسید: «چطور فروشندهٔ خرد شوم؟»، «کد تحویل چیست؟»، «امنیت چقدر است؟»\n• اقدام بخواهید: «وضعیت سفارش‌های من»، «سبد خرید من»، «تم شب»، «اعلان‌های من»\n• صفحهٔ معرفی: «صفحهٔ معرفی را باز کن»'
  }

  const send = async (text?: string) => {
    const t = (text ?? input).trim()
    if (!t || busy) return
    setInput('')
    push({ role: 'user', text: t })
    setBusy(true)
    try {
      const reply = await think(t)
      push({ role: 'agent', text: reply })
    } finally {
      setBusy(false)
    }
  }

  const quick = user ? QUICK_LOGGED : QUICK_GUEST

  return (
    <>
      {/* پنل چت */}
      <Box sx={{
        position: 'fixed', bottom: 92, insetInlineEnd: 20, zIndex: 2147483000,
        width: { xs: 'calc(100vw - 24px)', sm: 370 }, height: { xs: 'min(520px, 68vh)', sm: 560 },
        display: open ? 'flex' : 'none', flexDirection: 'column',
        borderRadius: '18px', overflow: 'hidden',
        bgcolor: mode === 'day' ? '#ffffff' : brand.paper,
        border: `1px solid ${brand.border}`,
        boxShadow: '0 24px 64px rgba(10,8,30,0.35)',
        animation: open ? 'popIn .18s ease-out' : undefined,
      }} role="dialog" aria-label="دستیار هوشمند بازار برج">
        {/* سرپنل */}
        <Box sx={{
          background: brand.gradientPrimary, color: '#fff', px: 1.6, py: 1.2,
          display: 'flex', gap: 1.2, alignItems: 'center', flexShrink: 0,
        }}>
          <Box sx={{
            width: 36, height: 36, borderRadius: '11px', bgcolor: 'rgba(255,255,255,0.18)',
            display: 'grid', placeItems: 'center',
          }}><AutoAwesomeRounded sx={{ fontSize: 20 }} /></Box>
          <Box sx={{ minWidth: 0 }}>
            <Typography sx={{ fontWeight: 800, fontSize: '0.88rem' }}>دستیار هوشمند بازار برج</Typography>
            <Typography sx={{ opacity: 0.85, fontSize: '0.66rem' }}>راهنمای همهٔ بخش‌ها + اجرای اقدامات شما</Typography>
          </Box>
          <IconButton onClick={() => setOpen(false)} size="small"
            sx={{ marginInlineStart: 'auto', color: '#fff', bgcolor: 'rgba(255,255,255,0.16)', '&:hover': { bgcolor: 'rgba(255,255,255,0.3)' } }}>
            <CloseRounded sx={{ fontSize: 16 }} />
          </IconButton>
        </Box>

        {/* پیام‌ها */}
        <Box ref={msgsRef} sx={{
          flexGrow: 1, overflowY: 'auto', p: 1.4, display: 'flex', flexDirection: 'column', gap: 1.1,
          bgcolor: mode === 'day' ? 'linear-gradient(180deg,#f8fafc,#ffffff)' : `linear-gradient(180deg, ${brand.paper}, ${brand.bg})`,
        }}>
          {msgs.map((m, i) => (
            <Stack key={i} direction={m.role === 'user' ? 'row-reverse' : 'row'} spacing={0.8} alignItems="flex-end">
              <Box sx={{
                width: 27, height: 27, borderRadius: '50%', flexShrink: 0, display: 'grid', placeItems: 'center', fontSize: 13,
                background: m.role === 'user' ? 'rgba(124,58,237,0.15)' : brand.gradientPrimary,
                color: m.role === 'user' ? brand.selectedInk : '#fff',
              }}>{m.role === 'user' ? '🙋' : '✨'}</Box>
              <Typography sx={{
                bgcolor: m.role === 'user' ? brand.selectedBg : mode === 'day' ? '#ffffff' : 'rgba(255,255,255,0.07)',
                border: `1px solid ${brand.divider}`,
                color: brand.ink,
                borderRadius: m.role === 'user' ? '13px 13px 4px 13px' : '13px 13px 13px 4px',
                px: 1.3, py: 0.9, maxWidth: '78%', fontSize: '0.78rem', lineHeight: 1.85, whiteSpace: 'pre-wrap',
              }}>{m.text}</Typography>
            </Stack>
          ))}
          {busy && (
            <Typography sx={{ fontSize: '0.72rem', color: brand.inkSecondary, px: 4.5 }}>
              در حال بررسی…
            </Typography>
          )}
        </Box>

        {/* پیشنهادهای سریع */}
        <Stack direction="row" flexWrap="wrap" useFlexGap gap={0.7} sx={{ px: 1.2, pt: 1, pb: 0.6 }}>
          {quick.slice(0, 4).map((q) => (
            <Chip key={q} size="small" clickable onClick={() => { void send(q) }}
              sx={{ fontSize: '0.66rem', bgcolor: brand.selectedBg, color: brand.selectedInk, border: `1px solid ${brand.border}` }} label={q} />
          ))}
        </Stack>

        {/* ارسال */}
        <Stack direction="row" spacing={0.8} sx={{ p: 1.2, borderTop: `1px solid ${brand.divider}`, flexShrink: 0 }}>
          <InputBase
            fullWidth value={input} placeholder="سؤال یا درخواست خود را بنویسید…"
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter') void send() }}
            sx={{
              bgcolor: brand.softSurface, borderRadius: '12px', px: 1.4, py: 0.7,
              fontSize: '0.8rem', border: `1px solid ${brand.divider}`, color: brand.ink,
            }}
          />
          <Button variant="contained" disabled={busy} onClick={() => { void send() }}
            sx={{ px: 1.6, minWidth: 0, borderRadius: '12px' }} aria-label="ارسال">
            <SendRounded sx={{ fontSize: 18 }} />
          </Button>
        </Stack>
      </Box>

      {/* دکمهٔ شناور — گوشهٔ پایین-چپ فیزیکی (insetInlineEnd در RTL = چپ) */}
      <Button
        onClick={() => { setOpen(!open); if (!open) setUnread(0) }}
        aria-label="دستیار هوشمند بازار برج"
        sx={{
          position: 'fixed', bottom: 20, insetInlineEnd: 20, zIndex: 2147483000,
          width: 58, height: 58, borderRadius: '50%', minWidth: 0, p: 0,
          background: brand.gradientPrimary, color: '#fff',
          boxShadow: '0 10px 30px rgba(124,58,237,0.45)',
          transition: 'transform .18s ease, box-shadow .18s ease',
          '&:hover': { transform: 'scale(1.07)', background: brand.gradientPrimary, boxShadow: '0 14px 40px rgba(124,58,237,0.6)' },
        }}>
        <AutoAwesomeRounded sx={{ fontSize: 26 }} />
        {unread > 0 && (
          <Box sx={{
            position: 'absolute', top: -2, left: -2, minWidth: 20, height: 20, borderRadius: 999,
            bgcolor: '#dc2626', color: '#fff', fontSize: 11, fontWeight: 800,
            display: 'grid', placeItems: 'center', px: 0.5,
          }}>{unread > 9 ? '۹+' : unread.toLocaleString('fa-IR')}</Box>
        )}
      </Button>
    </>
  )
}
