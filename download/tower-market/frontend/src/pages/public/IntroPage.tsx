/** صفحهٔ معرفی جامع سامانهٔ رفاهی برج — الگو: darsyar360.ir (هیرو، آمار زنده، ویژگی‌ها، نقش‌ها، مراحل، FAQ) */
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
import ExpandMoreRounded from '@mui/icons-material/ExpandMoreRounded'
import DarkModeRounded from '@mui/icons-material/DarkModeRounded'
import LightModeRounded from '@mui/icons-material/LightModeRounded'
import StorefrontRounded from '@mui/icons-material/StorefrontRounded'
import ShoppingBagRounded from '@mui/icons-material/ShoppingBagRounded'
import DeliveryDiningRounded from '@mui/icons-material/DeliveryDiningRounded'
import AdminPanelSettingsRounded from '@mui/icons-material/AdminPanelSettingsRounded'
import KeyRounded from '@mui/icons-material/KeyRounded'
import SmartphoneRounded from '@mui/icons-material/SmartphoneRounded'
import PaymentRounded from '@mui/icons-material/PaymentRounded'
import RateReviewRounded from '@mui/icons-material/RateReviewRounded'
import VerifiedUserRounded from '@mui/icons-material/VerifiedUserRounded'
import WorkspacePremiumRounded from '@mui/icons-material/WorkspacePremiumRounded'
import BalanceRounded from '@mui/icons-material/BalanceRounded'
import SpeedRounded from '@mui/icons-material/SpeedRounded'
import PhotoCameraRounded from '@mui/icons-material/PhotoCameraRounded'
import CompareArrowsRounded from '@mui/icons-material/CompareArrowsRounded'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../api/client'
import { useAuth } from '../../state/auth'
import { useThemeMode } from '../../state/themeMode'

interface PublicStats {
  markets: number; active_members: number; active_offers: number
  approved_sellers: number; users: number
}

const FEATURES = [
  { icon: <VerifiedUserRounded />, title: 'فقط ساکنان تأییدشده', text: 'عضویت با کد اختصاصی برج و تأیید مدیر ساختمان؛ هیچ غریبه‌ای راه ندارد. خرید و فروش در جمع امن همسایه‌ها انجام می‌شود.' },
  { icon: <PaymentRounded />, title: 'پرداخت آنلاین امن', text: 'سبد خرید، پرداخت درگاه و رسید خودکار برای هر زیرسفارش فروشنده. ردیابی لحظه‌ای وضعیت از پرداخت تا تحویل.' },
  { icon: <KeyRounded />, title: 'تحویل با کد یک‌بارمصرف', text: 'پس از آماده‌شدن سفارش، کد تحویل اختصاصی صادر می‌شود؛ تحویل فقط با همین کد معتبر است و تاریخچهٔ دقیقی می‌سازد.' },
  { icon: <PhotoCameraRounded />, title: 'فروش با تصویر کالا', text: 'فروشندهٔ خرد در فرم ثبت عرضه تا ۴ تصویر از کالا الصاق می‌کند؛ همان تصاویر در گالری لندینگ و کارت‌ها دیده می‌شود.' },
  { icon: <CompareArrowsRounded />, title: 'مقایسهٔ قیمت هوشمند', text: 'در صفحهٔ هر کالا، قیمت با ارزان‌ترین و گران‌ترین کالاهای همان دسته مقایسه می‌شود تا با اطمینان خرید کنید.' },
  { icon: <RateReviewRounded />, title: 'نظر و امتیاز واقعی', text: 'پس از تحویل، خریدار با ستاره (ضعیف تا عالی) نظر می‌دهد؛ امتیاز تجمیعی هر فروشنده کنار نامش نمایش داده می‌شود.' },
]

const ROLES = [
  { icon: <ShoppingBagRounded />, title: 'ساکن خریدار', text: 'عضو برج می‌شوید، از فروشگاه برج خرید می‌کنید و با کد تحویل، سفارش را در لابی می‌گیرید؛ بعد از خرید هم نظرتان را ثبت می‌کنید.' },
  { icon: <StorefrontRounded />, title: 'فروشندهٔ خرد', text: 'آشپز خانه‌دار، قناد یا صاحب کالا؟ درخواست فروشندگی می‌دهید، پس از تأیید مدیر، کالا با تصویر و قیمت عرضه می‌کنید و گزارش فروش و تسویه دارید.' },
  { icon: <DeliveryDiningRounded />, title: 'نمایندهٔ تحویل', text: 'سفارش‌های آماده را می‌پذیرید و در برج توزیع می‌کنید؛ تحویل با کد خریدار ثبت و بسته می‌شود.' },
  { icon: <AdminPanelSettingsRounded />, title: 'مدیر برج', text: 'عضویت‌ها را تأیید می‌کند، فروشندگان و عرضه‌ها را کنترل می‌کند، قوانین بازار را تنظیم می‌کند و شکایات را رسیدگی می‌کند.' },
]

const STEPS = [
  { n: '۱', title: 'عضویت با کد برج', text: 'با شمارهٔ موبایل وارد می‌شوید و کد عضویت برجتان را ثبت می‌کنید؛ مدیر تأیید می‌کند.' },
  { n: '۲', title: 'کشف و مقایسه', text: 'فروشگاه برج را با دسته‌ها و جستجو ببینید؛ قیمت هر کالا با مشابه‌هایش مقایسه می‌شود.' },
  { n: '۳', title: 'خرید و پرداخت امن', text: 'به سبد اضافه کنید و در همان سامانه پرداخت کنید؛ فروشنده بلافاصله مطلع می‌شود.' },
  { n: '۴', title: 'تحویل و نظر', text: 'وقتی سفارش آماده شد کد تحویل می‌گیرید؛ پس از تحویل، ستاره و نظرتان را ثبت می‌کنید.' },
]

const FAQS = [
  { q: 'سامانهٔ رفاهی برج (بازار خرد برج) چیست؟', a: 'یک بازار خصوصی و امن برای ساکنان یک برج یا مجموعه است؛ ساکنان به‌عنوان فروشندهٔ خرد کالا و خدمات عرضه می‌کنند و بقیه ساکنان همان برج خرید و تحویل درجا انجام می‌دهند. همهٔ چرخه از عضویت تا پرداخت، تحویل، تسویه و نظر در همین یک سامانه انجام می‌شود.' },
  { q: 'چطور عضو شوم؟', a: 'در صفحهٔ ورود شمارهٔ موبایلتان را وارد کنید و کد پیامک‌شده را بزنید؛ سپس از منوی «عضویت در برج‌ها» با کد عضویت برج (مثلاً NGIN100 برای برج نمونه) درخواست عضویت بدهید. مدیر برج پس از بررسی، عضویت را فعال می‌کند.' },
  { q: 'چگونه فروشندهٔ خرد شوم؟', a: 'پس از عضویت، از بخش «فروشندهٔ خرد شوید» درخواست می‌دهید (نام نمایشی و توضیح). مدیر برج تأیید می‌کند و آن‌وقت در پنل فروشنده کالا با تصویر، قیمت، موجودی و روش تحویل ثبت می‌کنید.' },
  { q: 'پرداخت چطور انجام می‌شود؟', a: 'پرداخت از درگاه آنلاین داخل خود سامانه انجام می‌شود و برای هر فروشنده رسید مجزا صادر می‌شود. مدیر برج گزارش فروش هر فروشنده را می‌بیند و فرآیند تسویه دوره‌ای انجام می‌شود.' },
  { q: 'تحویل سفارش چگونه است؟', a: 'فروشنده سفارش را می‌پذیرد، آماده می‌کند و اعلام آمادگی می‌شود؛ سامانه کد تحویل یک‌بارمصرف به خریدار می‌دهد. تحویل تنها با همین کد تأیید می‌شود — روش رایج در برج، تحویل در لابی یا پارکینگ است.' },
  { q: 'امنیت سامانه چقدر است؟', a: 'ورود فقط با OTP موبایل؛ دسترسی‌ها بر اساس نقش (ساکن، فروشنده، پیک، مدیر، ابرمدیر) کنترل می‌شود؛ اطلاعات تماس خریدار فقط بعد از پرداخت برای انجام تحویل نمایان می‌شود و کد تحویل فقط خودِ خریدار می‌بیند. همهٔ اقدامات حساس در لاگ ممیزی ثبت می‌شود.' },
]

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

  const chip = (label: string) => (
    <Chip size="small" sx={{ bgcolor: brand.selectedBg, color: brand.selectedInk, fontWeight: 700, border: `1px solid ${brand.border}` }} label={label} />
  )

  return (
    <Box sx={{
      minHeight: '100dvh', position: 'relative', overflowX: 'hidden',
      bgcolor: brand.bg, color: brand.ink,
    }}>
      {/* هاله‌های آرورا */}
      <Box aria-hidden sx={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
        <Box sx={{
          position: 'absolute', width: 620, height: 620, top: -220, insetInlineStart: -180, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(167,139,250,0.28) 0%, rgba(167,139,250,0) 65%)',
          filter: 'blur(70px)', animation: 'auroraFloat 18s ease-in-out infinite',
        }} />
        <Box sx={{
          position: 'absolute', width: 540, height: 540, top: 260, insetInlineEnd: -200, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(244,114,182,0.20) 0%, rgba(244,114,182,0) 65%)',
          filter: 'blur(70px)', animation: 'auroraFloat 22s ease-in-out infinite reverse',
        }} />
      </Box>

      {/* هدر */}
      <Box component="header" sx={{
        position: 'sticky', top: 0, zIndex: 20, bgcolor: brand.paperGlass,
        backdropFilter: 'blur(18px)', WebkitBackdropFilter: 'blur(18px)',
        borderBottom: `1px solid ${brand.divider}`,
      }}>
        <Container maxWidth="lg" sx={{ display: 'flex', alignItems: 'center', gap: 1.6, py: 1.3 }}>
          <Box sx={{
            width: 36, height: 36, borderRadius: '11px', display: 'flex', alignItems: 'center',
            justifyContent: 'center', background: brand.gradientPrimary,
            boxShadow: '0 6px 18px rgba(124,58,237,0.35)', '& svg': { color: '#fff', fontSize: 20 },
          }}>
            <VerifiedUserRounded />
          </Box>
          <Typography sx={{ fontWeight: 800, fontSize: '0.98rem' }}>بازار برج</Typography>
          <Box sx={{ px: 0.9, py: 0.25, borderRadius: 8, fontSize: '0.62rem', fontWeight: 800, color: brand.selectedInk, bgcolor: brand.selectedBg, border: `1px solid ${brand.border}` }}>v1.5</Box>
          <Box sx={{ flexGrow: 1 }} />
          <Button size="small" onClick={toggle} startIcon={mode === 'day' ? <DarkModeRounded /> : <LightModeRounded />}
            sx={{ color: brand.inkSecondary, fontWeight: 700 }}>
            {mode === 'day' ? 'تم شب' : 'تم روز'}
          </Button>
          <Button size="small" variant="contained" href={user ? '/market' : '/login'}>ورود به سامانه</Button>
        </Container>
      </Box>

      {/* هیرو */}
      <Container maxWidth="lg" sx={{ position: 'relative', pt: { xs: 6, md: 10 }, pb: 4, textAlign: 'center' }}>
        {chip('سامانهٔ رفاهی و خرید خصوصی ساکنان برج')}
        <Typography variant="h2" sx={{
          fontSize: { xs: '1.9rem', md: '3rem' }, fontWeight: 800, mt: 2.2, mb: 1.6, lineHeight: 1.35,
          background: brand.gradientPrimary, WebkitBackgroundClip: 'text', backgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
        }}>
          بازار برج؛ خرید و فروش امن<br />همین داخل ساختمان خودتان
        </Typography>
        <Typography variant="body1" sx={{ color: brand.inkSecondary, maxWidth: 640, mx: 'auto', mb: 3.5, fontSize: { xs: '0.9rem', md: '1rem' } }}>
          سامانه‌ای شفاف، سریع و امن برای فروشندگان خردِ ساکنان؛ از عضویت با کد برج تا پرداخت آنلاین،
          تحویل با کد یک‌بارمصرف، نظر و امتیاز واقعی — همه در یک سامانه.
        </Typography>
        <Stack direction="row" spacing={1.5} justifyContent="center" flexWrap="wrap" useFlexGap sx={{ rowGap: 1.2 }}>
          <Button variant="contained" size="large" href={user ? '/market' : '/login'}>ورود به سامانه</Button>
          <Button variant="outlined" size="large" href="#how" sx={{ color: brand.inkSecondary, borderColor: brand.border }}>نحوهٔ کار را ببینید</Button>
        </Stack>
      </Container>

      {/* آمار زنده */}
      <Container maxWidth="lg" sx={{ position: 'relative', pb: { xs: 5, md: 7 } }}>
        <Stack direction="row" alignItems="center" justifyContent="center" spacing={1} sx={{ mb: 2 }}>
          <Box sx={{ width: 7, height: 7, borderRadius: '50%', bgcolor: 'success.main', boxShadow: '0 0 0 4px rgba(52,211,153,0.18)' }} />
          <Typography variant="caption" sx={{ color: brand.inkSecondary, fontWeight: 700 }}>آمار زندهٔ سامانه</Typography>
        </Stack>
        <Stack direction="row" flexWrap="wrap" useFlexGap gap={1.6} justifyContent="center">
          {statCards.map((c) => (
            <Card key={c.label} sx={{
              flex: { xs: '1 1 42%', md: '0 1 200px' }, position: 'relative', overflow: 'hidden', transition: 'transform .2s ease',
              '&:hover': { transform: 'translateY(-3px)' },
              '&::before': { content: '""', position: 'absolute', top: 0, left: 0, right: 0, height: 3, background: brand.gradientPrimary },
            }}>
              <CardContent sx={{ py: 2.2, textAlign: 'center' }}>
                <Typography sx={{
                  fontSize: '1.9rem', fontWeight: 800, lineHeight: 1.1,
                  background: brand.gradientPrimary, WebkitBackgroundClip: 'text', backgroundClip: 'text',
                  WebkitTextFillColor: 'transparent', fontFeatureSettings: '"tnum"',
                }}>
                  {(c.value ?? '—').toLocaleString('fa-IR')}
                </Typography>
                <Typography variant="caption" sx={{ color: brand.inkSecondary }}>{c.label}</Typography>
              </CardContent>
            </Card>
          ))}
        </Stack>
      </Container>

      {/* ویژگی‌ها */}
      <Box id="features" sx={{ position: 'relative', py: { xs: 4, md: 6 }, bgcolor: brand.paperGlassSoft, borderTop: `1px solid ${brand.divider}`, borderBottom: `1px solid ${brand.divider}` }}>
        <Container maxWidth="lg">
          <Typography variant="h4" sx={{ fontSize: { xs: '1.3rem', md: '1.6rem' }, textAlign: 'center', mb: 0.8 }}>
            چرا بازار برج؟
          </Typography>
          <Typography variant="body1" sx={{ color: brand.inkSecondary, textAlign: 'center', mb: 4, fontSize: { xs: '0.85rem', md: '0.95rem' } }}>
            تجربه‌ای مدرن، ظریف و امن برای اقتصاد همسایگی
          </Typography>
          <Stack direction="row" flexWrap="wrap" useFlexGap gap={2} justifyContent="center">
            {FEATURES.map((f) => (
              <Card key={f.title} sx={{ flex: { xs: '1 1 100%', sm: '1 1 44%', md: '1 1 30%' }, transition: 'transform .2s ease, box-shadow .2s ease', '&:hover': { transform: 'translateY(-3px)', boxShadow: brand.shadowHover } }}>
                <CardContent sx={{ p: 2.6 }}>
                  <Box sx={{
                    width: 42, height: 42, borderRadius: '12px', display: 'flex', alignItems: 'center', justifyContent: 'center', mb: 1.6,
                    background: brand.gradientSoft, color: mode === 'day' ? BRAND_TEAL_DAY : BRAND_TEAL_NIGHT, border: `1px solid ${brand.border}`,
                    '& svg': { fontSize: 21 },
                  }}>{f.icon}</Box>
                  <Typography sx={{ fontWeight: 700, mb: 0.8, fontSize: '0.95rem' }}>{f.title}</Typography>
                  <Typography variant="body2" sx={{ color: brand.inkSecondary }}>{f.text}</Typography>
                </CardContent>
              </Card>
            ))}
          </Stack>
        </Container>
      </Box>

      {/* نقش‌ها */}
      <Container maxWidth="lg" sx={{ position: 'relative', py: { xs: 4, md: 6 } }}>
        <Typography variant="h4" sx={{ fontSize: { xs: '1.3rem', md: '1.6rem' }, textAlign: 'center', mb: 0.8 }}>چه کسانی با سامانه کار می‌کنند؟</Typography>
        <Typography variant="body1" sx={{ color: brand.inkSecondary, textAlign: 'center', mb: 4, fontSize: { xs: '0.85rem', md: '0.95rem' } }}>
          چهار نقش با دسترسی‌های دقیق و کنترل کامل مدیر برج
        </Typography>
        <Stack direction="row" flexWrap="wrap" useFlexGap gap={2}>
          {ROLES.map((r) => (
            <Card key={r.title} sx={{ flex: { xs: '1 1 100%', sm: '1 1 44%', md: '1 1 23%' } }}>
              <CardContent sx={{ p: 2.4 }}>
                <Stack direction="row" alignItems="center" spacing={1.2} sx={{ mb: 1.2 }}>
                  <Box sx={{
                    width: 36, height: 36, borderRadius: '10px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                    background: brand.gradientSoft, color: mode === 'day' ? BRAND_TEAL_DAY : BRAND_TEAL_NIGHT, '& svg': { fontSize: 19 },
                  }}>{r.icon}</Box>
                  <Typography sx={{ fontWeight: 700, fontSize: '0.9rem' }}>{r.title}</Typography>
                </Stack>
                <Typography variant="body2" sx={{ color: brand.inkSecondary }}>{r.text}</Typography>
              </CardContent>
            </Card>
          ))}
        </Stack>
      </Container>

      {/* چگونه کار می‌کند */}
      <Box id="how" sx={{ position: 'relative', py: { xs: 4, md: 6 }, bgcolor: brand.paperGlassSoft, borderTop: `1px solid ${brand.divider}`, borderBottom: `1px solid ${brand.divider}` }}>
        <Container maxWidth="lg">
          <Typography variant="h4" sx={{ fontSize: { xs: '1.3rem', md: '1.6rem' }, textAlign: 'center', mb: 4 }}>چگونه کار می‌کند؟</Typography>
          <Stack direction="row" flexWrap="wrap" useFlexGap gap={2.4} justifyContent="center">
            {STEPS.map((st, i) => (
              <Box key={st.n} sx={{ flex: { xs: '1 1 100%', sm: '1 1 44%', md: '1 1 21%' }, position: 'relative', textAlign: 'center' }}>
                <Box sx={{
                  width: 46, height: 46, mx: 'auto', mb: 1.6, borderRadius: '14px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  background: brand.gradientPrimary, color: '#fff', fontWeight: 800, fontSize: '1.1rem',
                  boxShadow: '0 8px 22px rgba(124,58,237,0.35)',
                }}>{st.n}</Box>
                <Typography sx={{ fontWeight: 700, mb: 0.6, fontSize: '0.92rem' }}>{st.title}</Typography>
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

      {/* جزئیات ممتاز */}
      <Container maxWidth="lg" sx={{ position: 'relative', py: { xs: 4, md: 6 } }}>
        <Stack direction="row" flexWrap="wrap" useFlexGap gap={2}>
          {[
            { icon: <SpeedRounded />, t: 'سرعت و ظرافت', d: 'رابط شیشه‌ای مدرن با دو تم شب و روز، اسکلتون بارگذاری و انیمیشن‌های لطیف؛ همهٔ صفحه‌ها روی موبایل هم دقیق‌اند.' },
            { icon: <BalanceRounded />, d: 'پنل مدیر برج برای تأیید عضویت‌ها، فروشندگان و عرضه‌ها، قوانین بازار، شکایات و لاگ ممیزی کامل.', t: 'کنترل و شفافیت' },
            { icon: <WorkspacePremiumRounded />, t: 'اقتصاد همسایگی', d: 'درآمد برای ساکنان، دسترسی راحت برای خریدارها، تسویهٔ شفاف فروشندگان و اعتماد با نظر و امتیاز واقعی.' },
          ].map((x) => (
            <Card key={x.t} sx={{ flex: { xs: '1 1 100%', md: '1 1 30%' } }}>
              <CardContent sx={{ p: 2.6, display: 'flex', gap: 1.8 }}>
                <Box sx={{
                  width: 40, height: 40, borderRadius: '11px', flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
                  background: brand.gradientSoft, color: mode === 'day' ? BRAND_TEAL_DAY : BRAND_TEAL_NIGHT, '& svg': { fontSize: 20 },
                }}>{x.icon}</Box>
                <Box>
                  <Typography sx={{ fontWeight: 700, mb: 0.6, fontSize: '0.92rem' }}>{x.t}</Typography>
                  <Typography variant="body2" sx={{ color: brand.inkSecondary }}>{x.d}</Typography>
                </Box>
              </CardContent>
            </Card>
          ))}
        </Stack>
      </Container>

      {/* سؤالات متداول */}
      <Box id="faq" sx={{ position: 'relative', py: { xs: 4, md: 6 }, bgcolor: brand.paperGlassSoft, borderTop: `1px solid ${brand.divider}`, borderBottom: `1px solid ${brand.divider}` }}>
        <Container maxWidth="md">
          <Typography variant="h4" sx={{ fontSize: { xs: '1.3rem', md: '1.6rem' }, textAlign: 'center', mb: 3.4 }}>سؤالات متداول</Typography>
          <Stack spacing={1.2}>
            {FAQS.map((f, i) => (
              <Accordion key={f.q} expanded={faqOpen === i}
                onChange={(_, v) => setFaqOpen(v ? i : null)}>
                <AccordionSummary expandIcon={<ExpandMoreRounded />}>
                  <Typography sx={{ fontWeight: 700, fontSize: '0.9rem' }}>{f.q}</Typography>
                </AccordionSummary>
                <AccordionDetails>
                  <Typography variant="body2" sx={{ color: brand.inkSecondary, lineHeight: 2 }}>{f.a}</Typography>
                </AccordionDetails>
              </Accordion>
            ))}
          </Stack>
        </Container>
      </Box>

      {/* CTA پایانی */}
      <Container maxWidth="lg" sx={{ position: 'relative', py: { xs: 5, md: 7 }, textAlign: 'center' }}>
        <Typography variant="h4" sx={{ fontSize: { xs: '1.3rem', md: '1.7rem' }, mb: 1.4, fontWeight: 800 }}>آمادهٔ اولین خرید همسایگی هستید؟</Typography>
        <Typography variant="body1" sx={{ color: brand.inkSecondary, mb: 3.2, fontSize: { xs: '0.85rem', md: '0.95rem' } }}>
          همین حالا وارد شوید؛ با کد عضویت برجتان عضو شوید و از فروشگاه برج شروع کنید.
        </Typography>
        <Button variant="contained" size="large" href={user ? '/market' : '/login'}>ورود به سامانه</Button>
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
                بازار برج — سامانهٔ خصوصی ساکنان برج • نسخهٔ ۱٫۵
              </Typography>
            </Stack>
            <Stack direction="row" spacing={2.4}>
              <Typography variant="caption" component="a" href="#features" sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700 }}>ویژگی‌ها</Typography>
              <Typography variant="caption" component="a" href="#how" sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700 }}>نحوهٔ کار</Typography>
              <Typography variant="caption" component="a" href="#faq" sx={{ color: brand.inkSecondary, textDecoration: 'none', fontWeight: 700 }}>سؤالات متداول</Typography>
              <Typography variant="caption" component="a" href="/login" sx={{ color: brand.selectedInk, textDecoration: 'none', fontWeight: 800 }}>ورود</Typography>
            </Stack>
          </Stack>
          <Divider sx={{ my: 2 }} />
          <Typography variant="caption" sx={{ display: 'block', textAlign: 'center', color: brand.inkSecondary, opacity: 0.8 }}>
            © ۱۴۰۵ بازار برج — خرید و فروش خصوصی با تأیید مدیر ساختمان
          </Typography>
        </Container>
      </Box>
    </Box>
  )
}

const BRAND_TEAL_DAY = '#7c3aed'
const BRAND_TEAL_NIGHT = '#a78bfa'
