/** کارت مقایسهٔ قیمت بیرونی — بازه/یک نمونه/در دسترس نبودن، با یادآوری «تضمین نیست» (v1.16) */
import { useEffect, useState } from 'react'
import { Box, Chip, Divider, Paper, Typography } from '@mui/material'
import { api } from '../api/client'
import { ErrorBox, LoadingBox, Money } from './common'

interface Comparison {
  enabled: boolean
  status: string
  message?: string
  note?: string
  offer_price_toman?: number
  min_toman?: number
  max_toman?: number
  amount_toman?: number
  sources_count?: number
  samples?: { source: string; amount_toman: number | null }[]
  last_checked?: string | null
  shipping_note?: string | null
  stale_observations?: number
}

export default function PriceComparisonCard({ marketId, offerId }: {
  marketId: number
  offerId: number
}) {
  const [data, setData] = useState<Comparison | null>(null)
  const [err, setErr] = useState<string | null>(null)

  useEffect(() => {
    api<Comparison>(`/markets/${marketId}/catalog/offers/${offerId}/price-comparison`)
      .then(setData)
      .catch((e) => setErr((e as Error).message))
  }, [marketId, offerId])

  if (err) return null // وضعیت قیمت برای خرید مانع نیست — بی‌صدا پنهان می‌شود
  if (!data) return <LoadingBox />
  if (!data.enabled) return null

  return (
    <Paper variant="outlined" sx={{ p: 2, mt: 2 }}>
      <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 700 }}>
        شاهد قیمت بیرونی
      </Typography>
      {data.status === 'range' && (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
          <Typography variant="body2">نمونه‌های بیرونی:</Typography>
          <Typography variant="body1" sx={{ fontWeight: 700 }}>
            <Money value={data.min_toman} /> تا <Money value={data.max_toman} /> تومان
          </Typography>
          <Chip size="small" label={`از ${data.sources_count} منبع`} />
          {data.shipping_note && <Chip size="small" color="warning" label={data.shipping_note} />}
        </Box>
      )}
      {data.status === 'single_sample' && (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
          <Typography variant="body2">یک نمونهٔ قیمت بررسی‌شده:</Typography>
          <Typography variant="body1" sx={{ fontWeight: 700 }}>
            <Money value={data.amount_toman} /> تومان
          </Typography>
          <Chip size="small" label="یک منبع" />
        </Box>
      )}
      {data.status === 'unavailable' && (
        <Typography variant="body2" color="text.secondary">
          {data.message}
          {data.stale_observations ? ` · ${data.stale_observations} مشاهدهٔ کهنه` : ''}
        </Typography>
      )}
      <Divider sx={{ my: 1 }} />
      <Typography variant="caption" color="text.secondary">
        این نمونه‌ها شاهد بررسی‌شده‌اند؛ نه تضمین کمترین قیمت بازار.
        قیمت نهایی همین عرضه با روش دریافت انتخابی شما در پرداخت محاسبه می‌شود.
      </Typography>
    </Paper>
  )
}
