/** صفحهٔ معرفی جامع سامانهٔ رفاهی برج — الگو: darsyar360.ir (هیرو، آمار زنده، ویژگی‌ها، حکمرانی v1.7، رفاه، نقش‌ها، مراحل، دانلود اپ، FAQ) */
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Container from '@mui/material/Container'
import Divider from '@mui/material/Divider'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import Accordion from '@mui/material/Accordion'
import AccordionDetails from '@mui/material/AccordionDetails'
import AccordionSummary from '@mui/material/AccordionSummary'
import Chip from '@mui/material/Chip'
import Tooltip from '@mui/material/Tooltip'
import ExpandMoreRounded from '@mui/icons-material/ExpandMoreRounded'
import DarkModeRounded from '@mui/icons-material/DarkModeRounded'
import LightModeRounded from '@mui/icons-material/LightModeRounded'
import StorefrontRounded from '@mui/icons-material/StorefrontRounded'
import ShoppingBagRounded from '@mui/icons-material/ShoppingBagRounded'
import DeliveryDiningRounded from '@mui/icons-material/DeliveryDiningRounded'
import AdminPanelSettingsRounded from '@mui/icons-material/AdminPanelSettingsRounded'
import KeyRounded from '@mui/icons-material/KeyRounded'
import SmartphoneRounded from '@mui/icons-material/SmartphoneRounded'
import AndroidRounded from '@mui/icons-material/AndroidRounded'
import DownloadRounded from '@mui/icons-material/DownloadRounded'
import PaymentRounded from '@mui/icons-material/PaymentRounded'
import RateReviewRounded from '@mui/icons-material/RateReviewRounded'
import VerifiedUserRounded from '@mui/icons-material/VerifiedUserRounded'
import WorkspacePremiumRounded from '@mui/icons-material/WorkspacePremiumRounded'
import BalanceRounded from '@mui/icons-material/BalanceRounded'
import GavelRounded from '@mui/icons-material/GavelRounded'
import PolicyRounded from '@mui/icons-material/PolicyRounded'
import FactCheckRounded from '@mui/icons-material/FactCheckRounded'
import VolunteerActivismRounded from '@mui/icons-material/VolunteerActivismRounded'
import GroupsRounded from '@mui/icons-material/GroupsRounded'
import AccountBalanceRounded from '@mui/icons-material/AccountBalanceRounded'
import SpeedRounded from '@mui/icons-material/SpeedRounded'
import PhotoCameraRounded from '@mui/icons-material/PhotoCameraRounded'
import CompareArrowsRounded from '@mui/icons-material/CompareArrowsRounded'
import AutoAwesomeRounded from '@mui/icons-material/AutoAwesomeRounded'
import LockPersonRounded from '@mui/icons-material/LockPersonRounded'
import SupportAgentRounded from '@mui/icons-material/SupportAgentRounded'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { useThemeMode } from '../../state/themeMode'

interface PublicStats {
  markets: number; active_members: number; active_offers: number
  approved_sellers: number; users: number
}

const APK_URL = 'https://github.com/hjalilvand2004-coder/tower-market/releases/download/v1.8.0/TowerMarket-Mobile-1.8.0.apk'
const APP_VERSION = 'v1.14.3'

const FEATURES = [
  { icon: <VerifiedUserRounded />, tint: '#8b5cf6', title: 'فقط ساکنان تأییدشده', text: 'عضویت با کد اختصاصی برج و تأیید مدیر ساختمان؛ هیچ غریبه‌ای راه ندارد. خرید و فروش در جمع امن همسایه‌ها انجام می‌شود.' },
  { icon: <PaymentRounded />, tint: '#0ea5e9', title: 'پرداخت آنلاین امن', text: 'سبد خرید، پرداخت درگاه و رسید خودکار برای هر زیرسفارش فروشنده؛ ثبت دوطرفه در دفتر مالی جدا از درآمد برج. ردیابی لحظه‌ای وضعیت از پرداخت تا تحویل.' },
  { icon: <KeyRounded />, tint: '#f59e0b', title: 'تحویل با کد یک‌بارمصرف', text: 'پس از آماده‌شدن سفارش، کد تحویل اختصاصی صادر می‌شود؛ تحویل فقط با همین کد معتبر است و حق اعتراض به کسری و عیب همچنان محفوظ می‌ماند.' },
  { icon: <PhotoCameraRounded />, tint: '#ec4899', title: 'فروش با تصویر کالا', text: 'فروشندهٔ خرد در فرم ثبت عرضه تا ۴ تصویر از کالا الصاق می‌کند؛ همان تصاویر در گالری و کارت‌ها دیده می‌شود.' },
  { icon: <CompareArrowsRounded />, tint: '#14b8a6', title: 'مقایسهٔ قیمت هوشمند', text: 'در صفحهٔ هر کالا، قیمت با مشابه‌های همان دسته مقایسه می‌شود تا با اطمینان خرید کنید.' },
  { icon: <RateReviewRounded />, tint: '#6366f1', title: 'بازخورد امن ساختاریافته', text: 'پنج بُعد امتیازدهی (مطابقت، بسته‌بندی، زمان تحویل، کامل بودن، پاسخ‌گویی) فقط با نام مستعار — بدون نام، واحد و شمارهٔ تماس خریدار.' },
]

const GOVERNANCE = [
  { icon: <PolicyRounded />, tint: '#8b5cf6', title: 'منشور رفتار نسخه‌دار', text: 'پیش از اولین خرید و فعال‌شدن فروشندگی، مقررات را می‌پذیرید؛ ممنوعیت توهین، فشار برای اعلام کد، افشای اطلاعات و تبلیغ مزاحم. تغییر نسخهٔ بعدی به سفارش‌های قبلی تسری نمی‌کند.' },
  { icon: <GavelRounded />, tint: '#0ea5e9', title: 'مرکز اختلاف مستقل', text: 'پرونده در تمام مراحل — حتی پیش از تحویل — با هفت دسته ثبت می‌شود؛ رسیدگی‌کنندهٔ فاقد تعارض منافع، تصمیم مستند با بازپرداخت، و مسیر اعتراض تا بررسی ناظر مستقل.' },
  { icon: <FactCheckRounded />, tint: '#f59e0b', title: 'تعارض منافع و نظارت', text: 'مدیر نمی‌تواند دربارهٔ فروش خودش داوری کند؛ اظهار تعارض الزامی است و مشاهدهٔ اطلاعات حساس، با ثبت دلیل در لاگ ممیزی می‌ماند. ناظر مستقل، اعتراض‌ها را بررسی می‌کند.' },
  { icon: <LockPersonRounded />, tint: '#ec4899', title: 'حفاظت از آرامش همسایگی', text: 'پیام‌های ساختاریافته به‌جای گفت‌وگوی آزاد، محدودیت تعامل محرمانهٔ دوطرفه، تحویل کم‌تنش در لابی و اقدامات انضباطی متناسب — اختلاف تجاری به درگیری محل زندگی تبدیل نمی‌شود.' },
]

const WELFLOW_STEPS = [
  { n: '۱', t: 'پیشنهاد نیاز و جمع‌آوری تقاضا', d: 'مشارکت غیرالزام‌آور؛ تا حد نصاب هیچ تعهدی نیست.' },
  { n: '۲', t: 'استعلام رقابتی مستند', d: 'چند پیشنهاد با قیمت پلکانی؛ ثبت دلیل انتخاب و افشای منافع.' },
  { n: '۳', t: 'تعهد و پرداخت با حد نصاب', d: 'وجه در حساب کمپین — جدا از درآمد برج — نگه‌داری می‌شود.' },
  { n: '۴', t: 'دریافت، تخصیص و تسویه', d: 'با بچ/لات و کنترل کیفیت؛ اگر حد نصاب حاصل نشود، وجوه کامل برمی‌گردد.' },
]

const ROLES = [
  { icon: <ShoppingBagRounded />, title: 'ساکن خریدار', text: 'عضو برج می‌شوید، از فروشگاه و کمپین‌های رفاهی خرید می‌کنید و با کد تحویل، سفارش را در لابی می‌گیرید؛ بازخورد امن هم ثبت می‌کنید.' },
  { icon: <StorefrontRounded />, title: 'فروشندهٔ خرد', text: 'آشپز خانه‌دار، قناد یا صاحب کالا؟ پس از تأیید مدیر، کالا با تصویر و قیمت عرضه می‌کنید و گزارش فروش و تسویهٔ شفاف دارید.' },
  { icon: <DeliveryDiningRounded />, title: 'نمایندهٔ تحویل', text: 'سفارش‌های آماده را می‌پذیرید و در برج توزیع می‌کنید؛ تحویل با کد خریدار ثبت و بسته می‌شود.' },
  { icon: <AdminPanelSettingsRounded />, title: 'مدیر برج', text: 'عضویت‌ها و عرضه‌ها را تأیید می‌کند، مقررات را نسخه‌گذاری می‌کند و پنل حکمرانی و رفاه را اداره می‌کند — بدون دسترسی نامحدود به خرید ساکنان.' },
  { icon: <BalanceRounded />, title: 'نقش‌های مستقل حکمرانی', text: 'رسیدگی‌کنندهٔ اختلاف، مسئول مالی، ناظر/بازرس و مسئول خرید تجمیعی — تفکیک داوری و پول از مدیریت فروش؛ داوریِ ذی‌نفع ممنوع.' },
]

const STEPS = [
  { n: '۱', title: 'عضویت با کد برج', text: 'با شمارهٔ موبایل وارد می‌شوید و کد عضویت برجتان را ثبت می‌کنید؛ مدیر تأیید می‌کند.' },
  { n: '۲', title: 'کشف و مقایسه', text: 'فروشگاه برج را با دسته‌ها و جستجو ببینید؛ قیمت هر کالا با مشابه‌هایش مقایسه می‌شود.' },
  { n: '۳', title: 'خرید و پرداخت امن', text: 'به سبد اضافه کنید و در همان سامانه پرداخت کنید؛ فروشنده بلافاصله مطلع می‌شود.' },
  { n: '۴', title: 'تحویل و بازخورد', text: 'وقتی سفارش آماده شد کد تحویل می‌گیرید؛ پس از تحویل، بازخورد ساختاریافته‌تان را ثبت می‌کنید.' },
]

const FAQS = [
  { q: 'سامانهٔ رفاهی برج (بازار برج) چیست؟', a: 'یک بازار خصوصی و امن برای ساکنان یک برج یا مجموعه است؛ ساکنان به‌عنوان فروشندهٔ خرد کالا و خدمات عرضه می‌کنند و بقیه ساکنان همان برج خرید و تحویل درجا انجام می‌دهند. همهٔ چرخه از عضویت تا پرداخت، تحویل، تسویه، بازخورد و حتی رسیدگی به اختلاف در همین یک سامانه انجام می‌شود.' },
  { q: 'چطور عضو شوم؟', a: 'در صفحهٔ ورود شمارهٔ موبایلتان را وارد کنید و کد پیامک‌شده را بزنید؛ سپس از منوی «عضویت در برج‌ها» با کد عضویت برج (مثلاً NGIN100 برای برج نمونه) درخواست عضویت بدهید. مدیر برج پس از بررسی، عضویت را فعال می‌کند. عضویت و خرید کاملاً اختیاری است.' },
  { q: 'اگر با فروشنده اختلاف داشتم چه می‌شود؟', a: 'از «مرکز اختلاف» پرونده ثبت می‌کنید — در هر مرحله‌ای از خرید، حتی قبل از تحویل. سامانه پرونده را به رسیدگی‌کننده‌ای بدون تعارض منافع تخصیص می‌دهد، مدارک هر دو طرف ثبت می‌شود، تصمیم با دلیل و بازپرداخت اعلام و امکان اعتراض و بررسی مستقل ناظر فراهم است. هیچ‌کس دربارهٔ اختلافی که خودش طرف آن است تصمیم نمی‌گیرد.' },
  { q: 'خرید تجمیعی مرکز رفاه چگونه است؟', a: 'مسئول خرید تجمیعی تقاضای ساکنان را جمع می‌کند، از چند تأمین‌کننده استعلام مستند می‌گیرد، دلیل انتخاب و منافع را شفاف اعلام می‌کند و پس از رسیدن به حد نصاب، سفارش ثبت می‌شود. تا حد نصاب، وجه در حساب جداگانهٔ کمپین می‌ماند و اگر کمپین ناتمام بماند، کامل برمی‌گردد.' },
  { q: 'پرداخت چطور انجام می‌شود؟', a: 'پرداخت از درگاه داخل خود سامانه انجام می‌شود و برای هر فروشنده رسید مجزا صادر می‌شود. وجوه خریداران در دفتری جدا از درآمد برج ثبت می‌گردد، هر تغییر مالی با سند معکوس مستند است و گزارش ماهانه در دسترس مسئول مالی است.' },
  { q: 'تحویل سفارش چگونه است؟', a: 'فروشنده سفارش را آماده و اعلام آمادگی می‌کند؛ سامانه کد تحویل یک‌بارمصرف به خریدار می‌دهد. تحویل تنها با همین کد ثبت می‌شود و برای کاهش مواجهه، تحویل در لابی یا محل مرکزی ترجیح دارد. ثبت تحویل، حق اعتراض به کسری و عیب را از بین نمی‌برد.' },
  { q: 'امنیت و حریم خصوصی چقدر تضمین می‌شود؟', a: 'ورود فقط با OTP موبایل؛ دسترسی‌ها بر اساس نقش کنترل می‌شود؛ اطلاعات تماس خریدار فقط بعد از پرداخت برای انجام تحویل نمایان می‌شود و کد تحویل فقط خودِ خریدار می‌بیند. مشاهدهٔ اطلاعات حساس توسط مدیریت، بدون ثبت دلیل عملیاتی ممکن نیست و در لاگ ممیزی می‌ماند. بازخوردها فقط با نام مستعار منتشر می‌شوند.' },
]

/** ویژوال هیرو: ترکیب کارت‌های شیشه‌ای شناور (موبایل/فروشگاه/کد تحویل/کمپین) */
function HeroVisual({ brand, mode }: { brand: ReturnType<typeof useThemeMode>['brand']; mode: string }) {
  const float = (delay: number) => ({ animation: `heroFloat 6s ease-in-out ${delay}s infinite` })
  return (
    <Box sx={{
      position: 'relative', height: { xs: 300, md: 430 }, width: '100%', maxWidth: 460, mx: 'auto',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      '@keyframes heroFloat': { '0%,100%': { transform: 'translateY(0)' }, '50%': { transform: 'translateY(-10px)' } },
    }}>
      {/* هالهٔ مرکزی */}
      <Box sx={{
        position: 'absolute', width: 340, height: 340, borderRadius: '50%',
        background: mode === 'day'
          ? 'radial-gradient(circle, rgba(124,58,237,0.18) 0%, transparent 68%)'
          : 'radial-gradient(circle, rgba(167,139,250,0.25) 0%, transparent 68%)',
        filter: 'blur(14px)',
      }} />
      {/* حلقه‌ها */}
      <Box sx={{ position: 'absolute', width: 300, height: 300, borderRadius: '50%', border: `1px dashed ${brand.divider}` }} />
      <Box sx={{ position: 'absolute', width: 400, height: 400, borderRadius: '50%', border: `1px solid ${brand.divider}`, opacity: 0.6 }} />

      {/* کارت فروشگاه */}
      <Card sx={{ position: 'absolute', top: { xs: 10, md: 26 }, insetInlineStart: { xs: 0, md: 24 }, width: 190, ...float(0) }}>
        <CardContent sx={{ p: 1.8, '&:last-child': { pb: 1.8 } }}>
          <Stack direction="row" alignItems="center" spacing={1}>
            <Box sx={{ width: 30, height: 30, borderRadius: '9px', display: 'flex', alignItems: 'center', justifyContent: 'center', background: brand.gradientPrimary, '& svg': { color: '#fff', fontSize: 16 } }}>
              <StorefrontRounded />
            </Box>
            <Typography sx={{ fontWeight: 800, fontSize: '0.8rem' }}>فروشگاه برج</Typography>
          </Stack>
          <Box sx={{ mt: 1.2, display: 'flex', gap: 0.8 }}>
            {['#8b5cf6', '#0ea5e9', '#f59e0b', '#14b8a6'].map((c) => (
              <Box key={c} sx={{ flex: 1, height: 46, borderRadius: '10px', background: `linear-gradient(160deg, ${c}55, ${c}22)`, border: `1px solid ${c}66` }} />
            ))}
          </Box>
          <Typography variant="caption" sx={{ color: brand.inkSecondary, mt: 1, display: 'block' }}>
            دسته‌ها، جستجو و مقایسهٔ قیمت
          </Typography>
        </CardContent>
      </Card>

      {/* کارت کد تحویل */}
      <Card sx={{ position: 'absolute', bottom: { xs: 6, md: 20 }, insetInlineEnd: { xs: 0, md: 10 }, width: 200, ...float(1.2) }}>
        <CardContent sx={{ p: 1.8, '&:last-child': { pb: 1.8 } }}>
          <Stack direction="row" alignItems="center" spacing={1}>
            <Box sx={{ width: 30, height: 30, borderRadius: '9px', display: 'flex', alignItems: 'center', justifyContent: 'center', background: brand.gradientAmber, '& svg': { color: '#fff', fontSize: 16 } }}>
              <KeyRounded />
            </Box>
            <Typography sx={{ fontWeight: 800, fontSize: '0.8rem' }}>کد تحویل</Typography>
          </Stack>
          <Box sx={{
            mt: 1.1, py: 0.9, textAlign: 'center', borderRadius: '10px', fontWeight: 800, fontSize: '1.15rem', letterSpacing: 4, dir: 'ltr',
            color: mode === 'day' ? '#5b21b6' : '#c4b5fd',
            bgcolor: mode === 'day' ? 'rgba(124,58,237,0.07)' : 'rgba(167,139,250,0.10)',
            border: `1px dashed ${brand.border}`,
          }}>۴۸۲۹۱۳</Box>
          <Typography variant="caption" sx={{ color: brand.inkSecondary, mt: 0.8, display: 'block' }}>
            فقط هنگام دریافت کالا اعلام کنید
          </Typography>
        </CardContent>
      </Card>

      {/* کارت پرداخت موفق */}
      <Card sx={{ position: 'absolute', top: { xs: 128, md: 210 }, insetInlineStart: { xs: 8, md: -14 }, width: 175, ...float(2.1) }}>
        <CardContent sx={{ p: 1.6, '&:last-child': { pb: 1.6 } }}>
          <Stack direction="row" alignItems="center" spacing={0.9}>
            <Box sx={{ width: 26, height: 26, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', bgcolor: 'success.main', '& svg': { color: '#fff', fontSize: 15 } }}>
              <VerifiedUserRounded />
            </Box>
            <Typography sx={{ fontWeight: 800, fontSize: '0.76rem' }}>پرداخت موفق</Typography>
          </Stack>
          <Typography sx={{ fontWeight: 800, fontSize: '0.95rem', mt: 0.8 }} dir="ltr">
            ۸۶۵٫۰۰۰ ریال
          </Typography>
          <Typography variant="caption" sx={{ color: brand.inkSecondary }}>رسید برای هر فروشنده</Typography>
        </CardContent>
      </Card>

      {/* حباب کمپین رفاهی */}
      <Card sx={{ position: 'absolute', top: { xs: 40, md: 64 }, insetInlineEnd: { xs: 6, md: -6 }, width: 168, ...float(0.6) }}>
        <CardContent sx={{ p: 1.7, '&:last-child': { pb: 1.7 } }}>
          <Stack direction="row" alignItems="center" spacing={0.9}>
            <VolunteerActivismRounded sx={{ fontSize: 18, color: mode === 'day' ? '#db2777' : '#f472b6' }} />
            <Typography sx={{ fontWeight: 800, fontSize: '0.76rem' }}>کمپین رفاهی</Typography>
          </Stack>
          <Box sx={{ mt: 1, height: 6, borderRadius: 3, bgcolor: brand.softSurface, overflow: 'hidden' }}>
            <Box sx={{ width: '78%', height: '100%', background: brand.gradientPrimary, borderRadius: 3 }} />
          </Box>
          <Typography variant="caption" sx={{ color: brand.inkSecondary, mt: 0.7, display: 'block' }}>
            ۷۸٪ حد نصاب — خرید گروهی
          </Typography>
        </CardContent>
      </Card>
    </Box>
  )
}

export default function IntroPage() {
  const { brand, mode, toggle } = useThemeMode()
  const { user } = useAuth()
  const [faqOpen, setFaqOpen] = useState<number | null>(0)

  const stats = useQuery({
    queryKey: ['public-stats'],
    queryFn: () => api<PublicStats>('/public/stats'),
    refetchOnWindowFocus: false,
  })
  const s = stats.data
  const statCards = [
    { label: 'برج فعال', value: s?.markets },
    { label: 'ساکن عضو', value: s?.users },
    { label: 'عرضهٔ فعال', value: s?.active_offers },
    { label: 'فروشندهٔ تأییدشده', value: s?.approved_sellers },
  ]
  const entry = user ? '/market' : '/login'

  const chip = (label: string) => (
    <Chip size="small" icon={<AutoAwesomeRounded sx={{ fontSize: 14 }} />}
      sx={{ bgcolor: brand.selectedBg, color: brand.selectedInk, fontWeight: 700, border: `1px solid ${brand.border}`, '& .MuiChip-icon': { color: brand.selectedInk } }}
      label={label} />
  )

  const sectionTitle = (t: string, sub: string) => (
    <>
      <Typography variant="h4" sx={{ fontSize: { xs: '1.35rem', md: '1.75rem' }, textAlign: 'center', mb: 1.4, fontWeight: 800 }}>
        {t}
      </Typography>
      {/* نشانگر گرادیانی زیر عنوان — لهجهٔ زندهٔ برند */}
      <Box sx={{ width: 76, height: 4, borderRadius: 3, mx: 'auto', mb: 1.6, background: brand.gradientPrimary, boxShadow: '0 3px 14px rgba(168,85,247,0.40)' }} />
      <Typography variant="body1" sx={{ color: brand.inkSecondary, textAlign: 'center', mb: 4, fontSize: { xs: '0.88rem', md: '1rem' }, maxWidth: 620, mx: 'auto' }}>
        {sub}
      </Typography>
    </>
  )

  return (
    <Box sx={{
      minHeight: '100dvh', position: 'relative', overflowX: 'hidden',
      bgcolor: brand.bg, color: brand.ink,
    }}>
      {/* هاله‌های آرورا */}
      <Box aria-hidden sx={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
        <Box sx={{
          position: 'absolute', width: 680, height: 680, top: -240, insetInlineStart: -200, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(167,139,250,0.44) 0%, rgba(167,139,250,0) 65%)',
          filter: 'blur(70px)', animation: 'auroraFloat 18s ease-in-out infinite',
        }} />
        <Box sx={{
          position: 'absolute', width: 560, height: 560, top: 320, insetInlineEnd: -220, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(244,114,182,0.34) 0%, rgba(244,114,182,0) 65%)',
          filter: 'blur(70px)', animation: 'auroraFloat 22s ease-in-out infinite reverse',
        }} />
        <Box sx={{
          position: 'absolute', width: 480, height: 480, bottom: -160, insetInlineStart: '30%', borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(56,189,248,0.26) 0%, rgba(56,189,248,0) 65%)',
          filter: 'blur(80px)', animation: 'auroraFloat 26s ease-in-out infinite',
        }} />
        <Box sx={{
          position: 'absolute', width: 420, height: 420, top: '46%', insetInlineStart: '55%', borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(251,191,36,0.16) 0%, rgba(251,191,36,0) 65%)',
          filter: 'blur(76px)', animation: 'auroraFloat 24s ease-in-out infinite reverse',
        }} />
        {/* بافت نقطه‌ای */}
        <Box sx={{
          position: 'absolute', inset: 0, opacity: mode === 'day' ? 0.7 : 0.5,
          backgroundImage: mode === 'day'
            ? 'radial-gradient(rgba(124,58,237,0.14) 1px, transparent 1.4px)'
            : 'radial-gradient(rgba(255,255,255,0.12) 1px, transparent 1.4px)',
          backgroundSize: '26px 26px',
          maskImage: 'radial-gradient(ellipse at 50% 0%, black 12%, transparent 55%)',
          WebkitMaskImage: 'radial-gradient(ellipse at 50% 0%, black 12%, transparent 55%)',
        }} />
      </Box>

      {/* هدر شیشه‌ای */}
      <Box component="header" sx={{
        position: 'sticky', top: 0, zIndex: 20, bgcolor: brand.paperGlass,
        backdropFilter: 'blur(20px) saturate(1.4)', WebkitBackdropFilter: 'blur(20px) saturate(1.4)',
        borderBottom: `1px solid ${brand.divider}`,
      }}>
        <Container maxWidth="lg" sx={{ display: 'flex', alignItems: 'center', gap: 1.6, py: 1.25 }}>
          <Box sx={{
            width: 36, height: 36, borderRadius: '11px', display: 'flex', alignItems: 'center',
            justifyContent: 'center', background: brand.gradientPrimary,
            boxShadow: '0 6px 18px rgba(124,58,237,0.35)', '& svg': { color: '#fff', fontSize: 20 },
          }}>
            <VerifiedUserRounded />
          </Box>
          <Typography sx={{ fontWeight: 800, fontSize: '1rem' }}>بازار برج</Typography>
          <Box sx={{ px: 0.9, py: 0.25, borderRadius: 8, fontSize: '0.64rem', fontWeight: 800, color: '#ffffff', bgcolor: 'rgba(217,70,239,0.22)', border: '1px solid rgba(240,171,252,0.8)' }}>{APP_VERSION}</Box>
          <Stack direction="row" spacing={2.4} sx={{ display: { xs: 'none', lg: 'flex' }, mr: 2 }}>
            {[
              ['#features', 'امکانات'], ['#governance', 'حکمرانی'], ['#welfare', 'مرکز رفاه'],
              ['#roles', 'نقش‌ها'], ['#how', 'نحوهٔ کار'], ['#faq', 'سؤالات'],
            ].map(([href, label]) => (
              <Typography key={href} variant="caption" component="a" href={href}
                sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700, '&:hover': { color: brand.selectedInk } }}>
                {label}
              </Typography>
            ))}
          </Stack>
          <Box sx={{ flexGrow: 1 }} />
          <Tooltip title="نصب نسخهٔ اندروید">
            <Button size="small" href={APK_URL} target="_blank" rel="noopener"
              startIcon={<AndroidRounded />}
              sx={{ color: brand.selectedInk, fontWeight: 800, display: { xs: 'none', sm: 'inline-flex' } }}>
              نسخهٔ اندروید
            </Button>
          </Tooltip>
          <Button size="small" onClick={toggle} startIcon={mode === 'day' ? <DarkModeRounded /> : <LightModeRounded />}
            sx={{ color: brand.inkSecondary, fontWeight: 700 }}>
            {mode === 'day' ? 'تم شب' : 'تم روز'}
          </Button>
          <Button size="small" variant="contained" href={entry}>ورود به سامانه</Button>
        </Container>
      </Box>

      {/* هیرو */}
      <Container maxWidth="lg" sx={{ position: 'relative', pt: { xs: 5, md: 8 }, pb: 2 }}>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={{ xs: 2, md: 4 }} alignItems="center">
          <Box sx={{ flex: '1 1 54%', textAlign: { xs: 'center', md: 'start' } }}>
            {chip('سامانهٔ رفاهی و بازار خصوصی ساکنان برج')}
            <Typography sx={{
              fontSize: { xs: '2rem', md: '3.05rem' }, fontWeight: 800, mt: 2.2, mb: 1.8, lineHeight: 1.35,
              background: brand.gradientPrimary, backgroundSize: '220% 220%',
              WebkitBackgroundClip: 'text', backgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
              animation: 'heroSheen 9s ease-in-out infinite',
              '@keyframes heroSheen': { '0%,100%': { backgroundPosition: '0% 50%' }, '50%': { backgroundPosition: '100% 50%' } },
            }}>
              بازار برج؛ خرید و فروش امن<br />همین داخل ساختمان خودتان
            </Typography>
            <Typography variant="body1" sx={{ color: brand.inkSecondary, maxWidth: 560, mx: { xs: 'auto', md: 'none' }, mb: 3.4, fontSize: { xs: '0.92rem', md: '1.03rem' }, lineHeight: 2 }}>
              فروشندگان خردِ ساکنان، پرداخت آنلاین امن، تحویل با کد یک‌بارمصرف، حکمرانی مستقل برای اختلاف‌ها
              و مرکز رفاه با خرید تجمیعی — همه در یک سامانهٔ شفاف و مدرن.
            </Typography>
            <Stack direction="row" spacing={1.5} flexWrap="wrap" useFlexGap justifyContent={{ xs: 'center', md: 'flex-start' }} sx={{ rowGap: 1.2 }}>
              <Button variant="contained" size="large" href={entry} sx={{ px: 3.4, fontWeight: 800 }}>
                {user ? 'رفتن به فروشگاه' : 'ورود به سامانه'}
              </Button>
              <Button variant="outlined" size="large" href={APK_URL} target="_blank" rel="noopener"
                startIcon={<DownloadRounded />} sx={{ fontWeight: 800, color: brand.selectedInk, borderColor: brand.border }}>
                نصب نسخهٔ اندروید
              </Button>
              <Button variant="outlined" size="large" href="#how" sx={{ color: brand.inkSecondary, borderColor: brand.border, fontWeight: 700 }}>
                نحوهٔ کار را ببینید
              </Button>
            </Stack>
            <Stack direction="row" spacing={1.4} flexWrap="wrap" useFlexGap justifyContent={{ xs: 'center', md: 'flex-start' }} sx={{ mt: 3, rowGap: 1 }}>
              {['پرداخت امن', 'تحویل با کد', 'حکمرانی مستقل', 'خرید تجمیعی'].map((t) => (
                <Stack key={t} direction="row" alignItems="center" spacing={0.7}>
                  <Box sx={{ width: 7, height: 7, borderRadius: '50%', background: brand.gradientPrimary }} />
                  <Typography variant="caption" sx={{ color: brand.ink, fontWeight: 700 }}>{t}</Typography>
                </Stack>
              ))}
            </Stack>
          </Box>
          <Box sx={{ flex: '1 1 46%', width: '100%' }}>
            <HeroVisual brand={brand} mode={mode} />
          </Box>
        </Stack>
      </Container>

      {/* آمار زنده */}
      <Container maxWidth="lg" sx={{ position: 'relative', pb: { xs: 5, md: 7 } }}>
        <Stack direction="row" alignItems="center" justifyContent="center" spacing={1} sx={{ mb: 2 }}>
          <Box sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: 'success.main', boxShadow: '0 0 0 4px rgba(52,211,153,0.18)', animation: 'pulseDot 2s ease infinite' }} />
          <Typography variant="caption" sx={{ color: brand.inkSecondary, fontWeight: 700 }}>آمار زندهٔ سامانه</Typography>
        </Stack>
        <Stack direction="row" flexWrap="wrap" useFlexGap gap={1.6} justifyContent="center">
          {statCards.map((c) => (
            <Card key={c.label} sx={{
              flex: { xs: '1 1 42%', md: '0 1 200px' }, position: 'relative', overflow: 'hidden', transition: 'transform .2s ease',
              '&:hover': { transform: 'translateY(-3px)' },
              '&::before': { content: '""', position: 'absolute', top: 0, left: 0, right: 0, height: 3, background: brand.gradientPrimary },
            }}>
              <CardContent sx={{ py: 2.3, textAlign: 'center' }}>
                <Typography sx={{
                  fontSize: '2rem', fontWeight: 800, lineHeight: 1.1,
                  background: brand.gradientPrimary, WebkitBackgroundClip: 'text', backgroundClip: 'text',
                  WebkitTextFillColor: 'transparent', fontFeatureSettings: '"tnum"',
                }}>
                  {(c.value ?? '—').toLocaleString('fa-IR')}
                </Typography>
                <Typography variant="caption" sx={{ color: brand.inkSecondary, fontWeight: 600 }}>{c.label}</Typography>
              </CardContent>
            </Card>
          ))}
        </Stack>
      </Container>

      {/* ویژگی‌ها */}
      <Box id="features" sx={{ position: 'relative', py: { xs: 5, md: 7 }, bgcolor: brand.paperGlassSoft, borderTop: `1px solid ${brand.divider}`, borderBottom: `1px solid ${brand.divider}` }}>
        <Container maxWidth="lg">
          {sectionTitle('چرا بازار برج؟', 'تجربه‌ای مدرن، ظریف و امن برای اقتصاد همسایگی — از عضویت با کد برج تا بازخورد ساختاریافته پس از تحویل')}
          <Stack direction="row" flexWrap="wrap" useFlexGap gap={2} justifyContent="center">
            {FEATURES.map((f) => (
              <Card key={f.title} sx={{
                flex: { xs: '1 1 100%', sm: '1 1 44%', md: '1 1 30%' },
                position: 'relative', overflow: 'hidden',
                transition: 'transform .2s ease, box-shadow .2s ease',
                '&::before': {
                  content: '""', position: 'absolute', top: 0, left: 0, right: 0, height: 3,
                  background: brand.gradientPrimary, opacity: 0, transition: 'opacity .2s ease',
                },
                '&:hover': { transform: 'translateY(-4px)', boxShadow: brand.shadowHover, '&::before': { opacity: 1 } },
              }}>
                <CardContent sx={{ p: 2.7 }}>
                  <Box sx={{
                    width: 44, height: 44, borderRadius: '13px', display: 'flex', alignItems: 'center', justifyContent: 'center', mb: 1.8,
                    background: `linear-gradient(140deg, ${f.tint} 0%, ${f.tint}b3 100%)`, color: '#ffffff',
                    border: '1px solid rgba(255,255,255,0.40)', '& svg': { fontSize: 22 },
                    boxShadow: `0 8px 20px ${f.tint}55`,
                  }}>{f.icon}</Box>
                  <Typography sx={{ fontWeight: 800, mb: 0.9, fontSize: '1rem' }}>{f.title}</Typography>
                  <Typography variant="body2" sx={{ color: brand.inkSecondary, lineHeight: 2 }}>{f.text}</Typography>
                </CardContent>
              </Card>
            ))}
          </Stack>
        </Container>
      </Box>

      {/* حکمرانی */}
      <Box id="governance" sx={{ position: 'relative', py: { xs: 5, md: 7 } }}>
        <Container maxWidth="lg">
          {sectionTitle('حکمرانی قابل اعتماد', 'تفکیک مدیریت فروش از داوری و امور مالی؛ هیچ‌کس دربارهٔ اختلافی که در آن ذی‌نفع است تصمیم نهایی نمی‌گیرد')}
          <Stack direction="row" flexWrap="wrap" useFlexGap gap={2} justifyContent="center">
            {GOVERNANCE.map((f) => (
              <Card key={f.title} sx={{
                flex: { xs: '1 1 100%', sm: '1 1 44%', md: '1 1 23%' },
                position: 'relative', overflow: 'hidden',
                transition: 'transform .2s ease, box-shadow .2s ease',
                '&::before': {
                  content: '""', position: 'absolute', top: 0, left: 0, right: 0, height: 3,
                  background: brand.gradientPrimary, opacity: 0, transition: 'opacity .2s ease',
                },
                '&:hover': { transform: 'translateY(-4px)', boxShadow: brand.shadowHover, '&::before': { opacity: 1 } },
              }}>
                <CardContent sx={{ p: 2.5 }}>
                  <Box sx={{
                    width: 42, height: 42, borderRadius: '12px', display: 'flex', alignItems: 'center', justifyContent: 'center', mb: 1.6,
                    background: `linear-gradient(140deg, ${f.tint} 0%, ${f.tint}b3 100%)`, color: '#ffffff',
                    border: '1px solid rgba(255,255,255,0.40)', '& svg': { fontSize: 21 },
                    boxShadow: `0 8px 20px ${f.tint}55`,
                  }}>{f.icon}</Box>
                  <Typography sx={{ fontWeight: 800, mb: 0.8, fontSize: '0.95rem' }}>{f.title}</Typography>
                  <Typography variant="body2" sx={{ color: brand.inkSecondary, lineHeight: 1.95 }}>{f.text}</Typography>
                </CardContent>
              </Card>
            ))}
          </Stack>
          <Card sx={{ mt: 3, overflow: 'hidden', position: 'relative' }}>
            <Box sx={{ position: 'absolute', top: 0, left: 0, right: 0, height: 3, background: brand.gradientPrimary }} />
            <CardContent sx={{ p: { xs: 2.4, md: 3 }, display: 'flex', gap: 2, alignItems: 'center', flexWrap: 'wrap' }}>
              <Stack direction="row" spacing={1.2} alignItems="center" sx={{ flex: '1 1 320px' }}>
                <SupportAgentRounded sx={{ color: brand.selectedInk, fontSize: 26 }} />
                <Box>
                  <Typography sx={{ fontWeight: 800, fontSize: '0.95rem' }}>دفتر مالی جدا و ممیزی مشاهده</Typography>
                  <Typography variant="body2" sx={{ color: brand.inkSecondary }}>
                    وجوه خریداران و فروشندگان جدای درآمد برج ثبت می‌شود؛ مشاهدهٔ اطلاعات حساس با ثبت دلیل عملیاتی در لاگ ممیزی می‌ماند.
                  </Typography>
                </Box>
              </Stack>
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                <Chip size="small" label="سند معکوس، نه حذف سابقه" sx={{ bgcolor: brand.selectedBg, color: brand.selectedInk, fontWeight: 700 }} />
                <Chip size="small" label="گزارش ماهانهٔ مسئول مالی" sx={{ bgcolor: brand.selectedBg, color: brand.selectedInk, fontWeight: 700 }} />
                <Chip size="small" label="تعارض منافع = رد خودکار" sx={{ bgcolor: brand.selectedBg, color: brand.selectedInk, fontWeight: 700 }} />
              </Stack>
            </CardContent>
          </Card>
        </Container>
      </Box>

      {/* مرکز رفاه و خرید تجمیعی */}
      <Box id="welfare" sx={{ position: 'relative', py: { xs: 5, md: 7 }, bgcolor: brand.paperGlassSoft, borderTop: `1px solid ${brand.divider}`, borderBottom: `1px solid ${brand.divider}` }}>
        <Container maxWidth="lg">
          {sectionTitle('مرکز رفاه و خرید تجمیعی برج', 'تجمیع تقاضای ساکنان، استعلام رقابتی مستند از تأمین‌کنندگان و خرید گروهی با حد نصاب — شفاف از پیشنهاد تا تخصیص')}
          <Stack direction="row" flexWrap="wrap" useFlexGap gap={{ xs: 2, md: 3 }} justifyContent="center">
            {WELFLOW_STEPS.map((st, i) => (
              <Box key={st.n} sx={{ flex: { xs: '1 1 100%', sm: '1 1 42%', md: '1 1 21%' }, position: 'relative', textAlign: 'center' }}>
                <Box sx={{
                  width: 46, height: 46, mx: 'auto', mb: 1.6, borderRadius: '14px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  background: brand.gradientPrimary, color: '#fff', fontWeight: 800, fontSize: '1.1rem',
                  boxShadow: '0 8px 22px rgba(124,58,237,0.35)',
                }}>{st.n}</Box>
                <Typography sx={{ fontWeight: 800, mb: 0.6, fontSize: '0.92rem' }}>{st.t}</Typography>
                <Typography variant="body2" sx={{ color: brand.inkSecondary, maxWidth: 260, mx: 'auto', lineHeight: 1.9 }}>{st.d}</Typography>
                {i < WELFLOW_STEPS.length - 1 && (
                  <Box sx={{
                    display: { xs: 'none', md: 'block' }, position: 'absolute', top: 23, insetInlineStart: 'calc(-7.4% + 23px)',
                    width: '14.8%', height: 2, background: `linear-gradient(90deg, ${brand.border} 0%, transparent 100%)`,
                  }} />
                )}
              </Box>
            ))}
          </Stack>
          <Stack direction="row" spacing={1.4} flexWrap="wrap" useFlexGap justifyContent="center" sx={{ mt: 3.4, rowGap: 1.2 }}>
            {['بازگشت وجوه در ناتمام', 'حد نصاب بدون نام مشارکت‌کنندگان', 'قیمت پلکانی و مدت اعتبار', 'تخصیص با بچ/لات', 'سهم مصوب و شفاف برج'].map((t) => (
              <Chip key={t} size="small" sx={{ bgcolor: brand.selectedBg, color: brand.selectedInk, fontWeight: 700, border: `1px solid ${brand.border}` }} label={t} />
            ))}
          </Stack>
        </Container>
      </Box>

      {/* نقش‌ها */}
      <Container id="roles" maxWidth="lg" sx={{ position: 'relative', py: { xs: 5, md: 7 } }}>
        {sectionTitle('چه کسانی با سامانه کار می‌کنند؟', 'پنج گروه با دسترسی‌های دقیق — تفکیک کامل مدیریت فروش از داوری و امور مالی')}
        <Stack direction="row" flexWrap="wrap" useFlexGap gap={2} justifyContent="center">
          {ROLES.map((r) => (
            <Card key={r.title} sx={{
              flex: { xs: '1 1 100%', sm: '1 1 44%', md: '1 1 23%' },
              transition: 'transform .2s ease, box-shadow .2s ease',
              '&:hover': { transform: 'translateY(-4px)', boxShadow: brand.shadowHover },
            }}>
              <CardContent sx={{ p: 2.4 }}>
                <Stack direction="row" alignItems="center" spacing={1.2} sx={{ mb: 1.2 }}>
                  <Box sx={{
                    width: 38, height: 38, borderRadius: '11px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                    background: brand.gradientPrimary, color: '#ffffff', '& svg': { fontSize: 20 },
                    boxShadow: '0 8px 20px rgba(168,85,247,0.42)',
                  }}>{r.icon}</Box>
                  <Typography sx={{ fontWeight: 800, fontSize: '0.92rem' }}>{r.title}</Typography>
                </Stack>
                <Typography variant="body2" sx={{ color: brand.inkSecondary, lineHeight: 1.95 }}>{r.text}</Typography>
              </CardContent>
            </Card>
          ))}
        </Stack>
      </Container>

      {/* چگونه کار می‌کند */}
      <Box id="how" sx={{ position: 'relative', py: { xs: 5, md: 7 }, bgcolor: brand.paperGlassSoft, borderTop: `1px solid ${brand.divider}`, borderBottom: `1px solid ${brand.divider}` }}>
        <Container maxWidth="lg">
          {sectionTitle('چگونه کار می‌کند؟', 'از عضویت تا تحویل و بازخورد — چهار گام ساده')}
          <Stack direction="row" flexWrap="wrap" useFlexGap gap={2.4} justifyContent="center">
            {STEPS.map((st, i) => (
              <Box key={st.n} sx={{ flex: { xs: '1 1 100%', sm: '1 1 44%', md: '1 1 21%' }, position: 'relative', textAlign: 'center' }}>
                <Box sx={{
                  width: 46, height: 46, mx: 'auto', mb: 1.6, borderRadius: '14px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  background: brand.gradientPrimary, color: '#fff', fontWeight: 800, fontSize: '1.1rem',
                  boxShadow: '0 8px 22px rgba(124,58,237,0.35)',
                }}>{st.n}</Box>
                <Typography sx={{ fontWeight: 800, mb: 0.6, fontSize: '0.92rem' }}>{st.title}</Typography>
                <Typography variant="body2" sx={{ color: brand.inkSecondary, maxWidth: 250, mx: 'auto' }}>{st.text}</Typography>
                {i < STEPS.length - 1 && (
                  <Box sx={{
                    display: { xs: 'none', md: 'block' }, position: 'absolute', top: 23, insetInlineStart: 'calc(-7.4% + 23px)',
                    width: '14.8%', height: 2, background: `linear-gradient(90deg, ${brand.border} 0%, transparent 100%)`,
                  }} />
                )}
              </Box>
            ))}
          </Stack>
        </Container>
      </Box>

      {/* دانلود اپ اندروید */}
      <Container maxWidth="lg" sx={{ position: 'relative', py: { xs: 5, md: 6 } }}>
        <Card sx={{
          position: 'relative', overflow: 'hidden',
          background: mode === 'day'
            ? 'linear-gradient(128deg, #7c3aed 0%, #db2777 100%)'
            : 'linear-gradient(128deg, #1e1b4b 0%, #4c1d95 55%, #6d28d9 100%)',
          color: '#ffffff',
          '&::after': {
            content: '""', position: 'absolute', top: 0, bottom: 0, width: '36%',
            background: 'linear-gradient(100deg, transparent, rgba(255,255,255,0.20), transparent)',
            animation: 'cardSheen 4.4s ease-in-out infinite',
          },
          '@keyframes cardSheen': { '0%': { left: '-42%' }, '55%,100%': { left: '115%' } },
        }}>
          <Box aria-hidden sx={{
            position: 'absolute', inset: 0, opacity: 0.35,
            backgroundImage: 'radial-gradient(rgba(255,255,255,0.35) 1px, transparent 1.4px)',
            backgroundSize: '22px 22px',
          }} />
          <CardContent sx={{ position: 'relative', p: { xs: 3, md: 4.5 }, display: 'flex', alignItems: 'center', gap: 3, flexWrap: 'wrap' }}>
            <Box sx={{
              width: 64, height: 64, borderRadius: '18px', bgcolor: 'rgba(255,255,255,0.16)', border: '1px solid rgba(255,255,255,0.35)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <SmartphoneRounded sx={{ fontSize: 32, color: '#fff' }} />
            </Box>
            <Box sx={{ flex: '1 1 300px' }}>
              <Typography sx={{ fontWeight: 800, fontSize: { xs: '1.15rem', md: '1.35rem' }, mb: 0.6 }}>
                بازار برج روی گوشی شما — نسخهٔ اندروید v1.8.0 (ویژگی‌های ۱٫۱۰ از سرور می‌آید)
              </Typography>
              <Typography variant="body2" sx={{ color: 'rgba(255,255,255,0.88)', lineHeight: 2 }}>
                اپ رسمی اندروید، مستقیم به همین سامانه وصل می‌شود؛ همهٔ امکانات تازه (حکمرانی، مرکز اختلاف، رفاه)
                بدون به‌روزرسانی مجدد در دسترس است. پس از نصب، اجازهٔ «نصب از منابع ناشناس» را تأیید کنید.
              </Typography>
            </Box>
            <Button
              variant="contained" size="large" href={APK_URL} target="_blank" rel="noopener"
              startIcon={<AndroidRounded />}
              sx={{
                px: 3.6, py: 1.6, fontWeight: 800, fontSize: '1rem', borderRadius: '15px',
                bgcolor: '#ffffff', color: mode === 'day' ? '#6d28d9' : '#4c1d95',
                boxShadow: '0 10px 30px rgba(0,0,0,0.25)',
                '&:hover': { bgcolor: '#ffffff', transform: 'translateY(-2px)', boxShadow: '0 14px 38px rgba(0,0,0,0.3)' },
              }}>
              دریافت APK
            </Button>
          </CardContent>
        </Card>
      </Container>

      {/* سؤالات متداول */}
      <Box id="faq" sx={{ position: 'relative', py: { xs: 5, md: 7 }, bgcolor: brand.paperGlassSoft, borderTop: `1px solid ${brand.divider}`, borderBottom: `1px solid ${brand.divider}` }}>
        <Container maxWidth="md">
          {sectionTitle('سؤالات متداول', 'هر چیزی که برای شروع، خرید، فروش و استفاده از مرکز رفاه لازم است بدانید')}
          <Stack spacing={1.2}>
            {FAQS.map((f, i) => (
              <Accordion key={f.q} expanded={faqOpen === i}
                onChange={(_, v) => setFaqOpen(v ? i : null)}>
                <AccordionSummary expandIcon={<ExpandMoreRounded />}>
                  <Typography sx={{ fontWeight: 700, fontSize: '0.92rem' }}>{f.q}</Typography>
                </AccordionSummary>
                <AccordionDetails>
                  <Typography variant="body2" sx={{ color: brand.inkSecondary, lineHeight: 2.05 }}>{f.a}</Typography>
                </AccordionDetails>
              </Accordion>
            ))}
          </Stack>
        </Container>
      </Box>

      {/* CTA پایانی */}
      <Container maxWidth="lg" sx={{ position: 'relative', py: { xs: 5, md: 7 }, textAlign: 'center' }}>
        <Box sx={{
          width: 54, height: 54, mx: 'auto', mb: 2.4, borderRadius: '16px', display: 'flex', alignItems: 'center', justifyContent: 'center',
          background: brand.gradientPrimary, boxShadow: '0 10px 30px rgba(124,58,237,0.4)', '& svg': { color: '#fff', fontSize: 27 },
        }}>
          <WorkspacePremiumRounded />
        </Box>
        <Typography sx={{ fontSize: { xs: '1.35rem', md: '1.8rem' }, mb: 1.4, fontWeight: 800 }}>
          آمادهٔ اولین خرید همسایگی هستید؟
        </Typography>
        <Typography variant="body1" sx={{ color: brand.inkSecondary, mb: 3.4, fontSize: { xs: '0.88rem', md: '0.97rem' }, maxWidth: 540, mx: 'auto' }}>
          همین حالا وارد شوید؛ با کد عضویت برجتان عضو شوید، منشور را بپذیرید و از فروشگاه برج شروع کنید.
        </Typography>
        <Stack direction="row" spacing={1.5} justifyContent="center" flexWrap="wrap" useFlexGap sx={{ rowGap: 1.2 }}>
          <Button variant="contained" size="large" href={entry} sx={{ px: 3.4, fontWeight: 800 }}>
            {user ? 'رفتن به فروشگاه' : 'ورود به سامانه'}
          </Button>
          <Button variant="outlined" size="large" href={APK_URL} target="_blank" rel="noopener"
            startIcon={<AndroidRounded />} sx={{ fontWeight: 800, color: brand.selectedInk, borderColor: brand.border }}>
            نصب نسخهٔ اندروید
          </Button>
        </Stack>
      </Container>

      {/* فوتر */}
      <Box component="footer" sx={{ position: 'relative', borderTop: `1px solid ${brand.divider}`, bgcolor: brand.paperGlass, py: 3 }}>
        <Container maxWidth="lg">
          <Stack direction={{ xs: 'column', md: 'row' }} alignItems="center" justifyContent="space-between" spacing={1.4}>
            <Stack direction="row" alignItems="center" spacing={1.2}>
              <Box sx={{
                width: 28, height: 28, borderRadius: '9px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: brand.gradientPrimary, '& svg': { color: '#fff', fontSize: 15 },
              }}><VerifiedUserRounded /></Box>
              <Typography variant="caption" sx={{ color: brand.inkSecondary }}>
                بازار برج — بازار خصوصی کنترل‌شده و مرکز رفاه ساکنان • نسخهٔ ۱٫۱۴٫۳
              </Typography>
            </Stack>
            <Stack direction="row" spacing={2.4} flexWrap="wrap" useFlexGap justifyContent="center">
              <Typography variant="caption" component="a" href="#features" sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700 }}>امکانات</Typography>
              <Typography variant="caption" component="a" href="#governance" sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700 }}>حکمرانی</Typography>
              <Typography variant="caption" component="a" href="#welfare" sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700 }}>مرکز رفاه</Typography>
              <Typography variant="caption" component="a" href="#faq" sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700 }}>سؤالات</Typography>
              <Typography variant="caption" component="a" href={APK_URL} target="_blank" rel="noopener" sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700 }}>نسخهٔ اندروید</Typography>
              <Typography variant="caption" component="a" href="/login" sx={{ color: brand.selectedInk, textDecoration: 'none', fontWeight: 800 }}>ورود</Typography>
            </Stack>
          </Stack>
          <Divider sx={{ my: 2 }} />
          <Typography variant="caption" sx={{ display: 'block', textAlign: 'center', color: brand.inkSecondary, opacity: 0.85 }}>
            © ۱۴۰۵ بازار برج — خرید و فروش خصوصی با تأیید مدیر ساختمان؛ اختلاف تجاری نباید به اختلاف محل زندگی تبدیل شود
          </Typography>
        </Container>
      </Box>

      {/* کلیدهای انیمیشن */}
      <Box aria-hidden sx={{
        '@keyframes pulseDot': { '0%,100%': { boxShadow: '0 0 0 4px rgba(52,211,153,0.18)' }, '50%': { boxShadow: '0 0 0 7px rgba(52,211,153,0.10)' } },
      }} />
    </Box>
  )
}
