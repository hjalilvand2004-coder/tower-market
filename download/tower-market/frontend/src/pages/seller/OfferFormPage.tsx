/** ثبت عرضهٔ جدید: محصول محلی یا واردکردن از کاتالوگ زنجیرهٔ تأمین */
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Divider from '@mui/material/Divider'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import PhotoCameraRounded from '@mui/icons-material/PhotoCameraRounded'
import CloseRounded from '@mui/icons-material/CloseRounded'
import { useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { CatalogItem, Category, Offer, Product } from '../../api/types'
import { Money, PageContainer, PageHeader, StatusChip } from '../../components/common'
import { DELIVERY_METHOD_LABELS, SUPPLY_SOURCE_LABELS } from '../../lib/format'
import { useAuth } from '../../state/auth'

export default function OfferFormPage() {
  const { activeMarket } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [source, setSource] = useState<'local' | 'supply'>('local')
  const [title, setTitle] = useState('')
  const [categoryId, setCategoryId] = useState('')
  const [unit, setUnit] = useState('عدد')
  const [productId, setProductId] = useState('')
  const [extId, setExtId] = useState('')
  const [price, setPrice] = useState('')
  const [stock, setStock] = useState('10')
  const [supplySource, setSupplySource] = useState('seller_own')
  const [deliveryFee, setDeliveryFee] = useState('0')
  const [freeOver, setFreeOver] = useState('')
  const [prepHours, setPrepHours] = useState('24')
  const [methods, setMethods] = useState<string>('door')
  const [images, setImages] = useState<string[]>([])
  const [uploading, setUploading] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const catsQ = useQuery({
    queryKey: ['categories', activeMarket?.market_id],
    queryFn: () => api<{ items: Category[] }>(`/markets/${activeMarket?.market_id}/categories`),
    enabled: !!activeMarket,
  })
  const myProductsQ = useQuery({
    queryKey: ['my-products', activeMarket?.market_id],
    queryFn: () => api<{ items: Product[] }>(`/markets/${activeMarket?.market_id}/seller/products`),
    enabled: !!activeMarket && source === 'local',
  })
  const catalogQ = useQuery({
    queryKey: ['supply-catalog'],
    queryFn: () => api<{ items: CatalogItem[] }>('/integrations/supply/catalog'),
    enabled: source === 'supply',
  })

  /** الصاق تصویر کالا: آپلود فوری به /uploads و افزودن مسیر عمومی به فهرست */
  const pickImage = async (files: FileList | null) => {
    if (!files?.length) return
    setUploading(true)
    setMsg(null)
    try {
      const added: string[] = []
      for (const f of Array.from(files).slice(0, 3)) {
        const fd = new FormData()
        fd.append('file', f)
        const r = await api<{ url: string }>('/uploads', { body: fd })
        added.push(r.url)
      }
      setImages((prev) => [...prev, ...added].slice(0, 4))
    } catch (e) {
      setMsg(e instanceof ApiError ? e.message : 'آپلود تصویر ناموفق بود')
    } finally {
      setUploading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  const createProduct = useMutation({
    mutationFn: () => api<{ id: number }>(`/markets/${activeMarket?.market_id}/seller/products`, {
      body: { title: title.trim(), category_id: Number(categoryId), unit_label: unit.trim() || undefined,
              images: images.length ? images : undefined },
    }),
  })

  const importProduct = useMutation({
    mutationFn: () => api<{ id: number }>(`/markets/${activeMarket?.market_id}/seller/products/import`, {
      body: { external_product_id: extId },
    }),
  })

  const createOffer = useMutation({
    mutationFn: (pid: number) => api<Offer>(`/markets/${activeMarket?.market_id}/seller/offers`, {
      body: {
        product_id: pid,
        price_rials: Number(price) * 10, // فرم تومان → ریال
        supply_source: source === 'supply' ? 'supply_chain' : 'seller_own',
        initial_stock: Number(stock) || 0,
        prep_hours: Number(prepHours) || 24,
        delivery_methods: methods.split(',').map((m) => m.trim()).filter(Boolean),
        delivery_fee_rials: Number(deliveryFee) * 10,
        free_delivery_over_rials: freeOver ? Number(freeOver) * 10 : undefined,
      },
    }),
    onSuccess: async () => {
      queryClient.invalidateQueries({ queryKey: ['seller-offers'] })
      navigate('/seller-offers')
    },
    onError: (e) => setMsg(e instanceof ApiError ? e.message : 'خطای شبکه'),
  })

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setMsg(null)
    try {
      let pid = 0
      if (source === 'local') {
        if (productId) pid = Number(productId)
        else {
          const r = await createProduct.mutateAsync()
          pid = r.id
        }
      } else {
        const r = await importProduct.mutateAsync()
        pid = r.id
      }
      await createOffer.mutateAsync(pid)
    } catch (err) {
      setMsg(err instanceof ApiError ? err.message : 'خطای شبکه')
    }
  }

  return (
    <PageContainer maxWidth="md">
      <PageHeader title="ثبت عرضهٔ جدید" subtitle="پیش‌نویس ثبت می‌شود؛ پس از ارسال و تأیید مدیریت برج، فعال خواهد شد." />

      <Card>
        <CardContent>
          <form onSubmit={submit}>
            <Stack spacing={2}>
              <Stack direction="row" spacing={2}>
                <Button variant={source === 'local' ? 'contained' : 'outlined'} onClick={() => setSource('local')}>
                  محصول محلی (موجودی شخصی)
                </Button>
                <Button variant={source === 'supply' ? 'contained' : 'outlined'} onClick={() => setSource('supply')}>
                  از کاتالوگ زنجیرهٔ تأمین
                </Button>
              </Stack>

              {source === 'local' ? (
                <>
                  {!productId ? (
                    <>
                      <TextField label="عنوان محصول" value={title} onChange={(e) => setTitle(e.target.value)} required />
                      <Stack direction="row" spacing={2}>
                        <TextField select label="دسته" value={categoryId} onChange={(e) => setCategoryId(e.target.value)} required sx={{ minWidth: 200 }}>
                          {(catsQ.data?.items ?? []).filter((c) => c.is_allowed).map((c) => (
                            <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>
                          ))}
                        </TextField>
                        <TextField label="واحد فروش" value={unit} onChange={(e) => setUnit(e.target.value)} sx={{ width: 140 }} />
                      </Stack>

                      {/* الصاق تصویر کالا */}
                      <Box>
                        <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" multiple hidden
                          onChange={(e) => { void pickImage(e.target.files) }} />
                        <Stack direction="row" spacing={1.2} alignItems="center" flexWrap="wrap" useFlexGap>
                          {images.map((url) => (
                            <Box key={url} sx={{
                              position: 'relative', width: 74, height: 74, borderRadius: '12px', overflow: 'hidden',
                              border: '1px solid', borderColor: 'divider', boxShadow: '0 3px 10px rgba(0,0,0,0.12)',
                            }}>
                              <Box sx={{
                                position: 'absolute', inset: 0, backgroundImage: `url(${url})`,
                                backgroundSize: 'cover', backgroundPosition: 'center',
                              }} />
                              <Box component="button" type="button" aria-label="حذف تصویر"
                                onClick={() => setImages((prev) => prev.filter((u) => u !== url))}
                                sx={{
                                  position: 'absolute', top: 3, left: 3, width: 20, height: 20, borderRadius: '50%',
                                  display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer',
                                  bgcolor: 'rgba(0,0,0,0.55)', color: '#fff', border: 'none', p: 0,
                                  '& svg': { fontSize: 13 },
                                  '&:hover': { bgcolor: 'rgba(0,0,0,0.75)' },
                                }}>
                                <CloseRounded />
                              </Box>
                            </Box>
                          ))}
                          {images.length < 4 && (
                            <Button variant="outlined" size="small" startIcon={<PhotoCameraRounded />}
                              disabled={uploading} onClick={() => fileRef.current?.click()}>
                              {uploading ? 'در حال آپلود…' : images.length ? 'افزودن تصویر دیگر' : 'الصاق تصویر کالا'}
                            </Button>
                          )}
                          {images.length > 0 && (
                            <Typography variant="caption" color="text.secondary">
                              تا ۴ تصویر — JPG/PNG/WebP تا ۲ مگابایت
                            </Typography>
                          )}
                        </Stack>
                      </Box>
                    </>
                  ) : (
                    <Stack direction="row" spacing={2} alignItems="center">
                      <TextField select label="محصول ثبت‌شده من" value={productId}
                        onChange={(e) => setProductId(e.target.value)} sx={{ minWidth: 280 }}>
                        {(myProductsQ.data?.items ?? []).map((p) => (
                          <MenuItem key={p.id} value={p.id}>{p.title}</MenuItem>
                        ))}
                      </TextField>
                      <Button variant="text" onClick={() => setProductId('')}>محصول جدید…</Button>
                    </Stack>
                  )}
                </>
              ) : (
                <>
                  <Typography variant="body2" color="text.secondary">
                    کالا را از کاتالوگ تأمین‌کننده انتخاب کنید — موجودی و قیمت پایه از سامانهٔ زنجیرهٔ تأمین می‌آید.
                    وجود کالا در کاتالوگ، به‌تنهایی مجوز عرضه در برج نیست.
                  </Typography>
                  <TextField select label="کالای تأمین‌کننده" value={extId}
                    onChange={(e) => setExtId(e.target.value)} required sx={{ minWidth: 300 }}>
                    {(catalogQ.data?.items ?? []).map((c) => (
                      <MenuItem key={c.external_product_id} value={c.external_product_id}>
                        {c.title} — موجودی: {c.available_qty.toLocaleString('fa-IR')}
                      </MenuItem>
                    ))}
                  </TextField>
                </>
              )}

              <Divider />
              <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
                <TextField label="قیمت فروش (تومان)" value={price} onChange={(e) => setPrice(e.target.value)}
                  required dir="ltr" type="number" sx={{ width: 170 }} />
                {source === 'local' && (
                  <TextField label="موجودی اولیه" value={stock} onChange={(e) => setStock(e.target.value)}
                    dir="ltr" type="number" sx={{ width: 140 }} />
                )}
                <TextField label="هزینهٔ تحویل (تومان)" value={deliveryFee} onChange={(e) => setDeliveryFee(e.target.value)}
                  dir="ltr" type="number" sx={{ width: 170 }} />
                <TextField label="تحویل رایگان از (تومان)" value={freeOver} onChange={(e) => setFreeOver(e.target.value)}
                  dir="ltr" type="number" sx={{ width: 190 }} />
                <TextField label="آماده‌سازی (ساعت)" value={prepHours} onChange={(e) => setPrepHours(e.target.value)}
                  dir="ltr" type="number" sx={{ width: 150 }} />
                <TextField select label="روش تحویل (با ,)" value={methods} onChange={(e) => setMethods(e.target.value)}
                  sx={{ minWidth: 220 }} SelectProps={{ native: true }}>
                  {Object.entries(DELIVERY_METHOD_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>{v}</option>
                  ))}
                </TextField>
              </Stack>
              <Typography variant="caption" color="text.secondary">
                قیمت‌ها در سامانه به «ریال» ذخیره می‌شود؛ فرم ورودی «تومان» است.
              </Typography>

              {msg && <Alert severity="error">{msg}</Alert>}
              <Button type="submit" variant="contained" size="large" disabled={createOffer.isPending}>
                ثبت پیش‌نویس عرضه
              </Button>
            </Stack>
          </form>
        </CardContent>
      </Card>
    </PageContainer>
  )
}
