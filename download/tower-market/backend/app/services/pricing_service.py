"""سرویس شاهد قیمت بیرونی — ثبت لینک + تأیید انسانی، واکشی امن قابل توقف، تطبیق و نمایش (v1.16).

قاعده‌ها: قیمت ادعایی تا بررسی «تأییدنشده» است؛ سرور هر URL را خودکار باز نمی‌کند؛
ریال/تومان حدس زده نمی‌شود؛ شباهت عنوان فقط نامزد تطبیق است؛ چند لینک از یک منبع
چند شاهد مستقل نیستند؛ مشاهدهٔ قیمت هرگز قیمت عرضه را تغییر نمی‌دهد.
"""
import ipaddress
import json
import re
import socket
from datetime import timedelta
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from sqlalchemy.orm import Session

from app.core.errors import PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import User
from app.models import (MatchConfidence, Offer, OfferStatus, PriceFetchJob, PriceFetchJobStatus,
                        PriceLinkSubmission, PriceObservation, PriceSource, PriceSourceStatus,
                        PriceSubmissionStatus, Product, ProductPriceMatch)

FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
FRESH_DAYS = 3          # تازگی شاهد برای نمایش عمومی
MAX_FETCH_BYTES = 1 << 20
FETCH_TIMEOUT = 10
CIRCUIT_BREAK_AT = 3    # خرابی مکرر → توقف منبع + هشدار بررسی


# ── نرمال‌سازی ارقام و واحد ──

def normalize_digits(text: str) -> str:
    return (text or "").translate(FA_DIGITS)


def parse_amount(raw: str | int | None) -> int | None:
    """مبلغ عددی از متن — «۶۵۰٬۰۰۰» یا «650,000»؛ بدون حدس واحد پول."""
    if raw is None:
        return None
    if isinstance(raw, int):
        return raw
    digits = re.sub(r"[^\d]", "", normalize_digits(str(raw)))
    return int(digits) if digits else None


def detect_currency(text: str) -> str | None:
    """ریال و تومان حدس زده نمی‌شوند — واحد مبهم → None (شاهد نامطمئن)."""
    t = normalize_digits(text).lower()
    has_toman = "تومان" in t or "toman" in t
    has_rial = "ریال" in t or "rial" in t or "irr" in t
    if has_toman and has_rial:
        return None  # متن ترکیبی مبهم است
    if has_toman:
        return "TOMAN"
    if has_rial:
        return "IRR"
    return None


def to_toman(amount: int, currency: str | None) -> int | None:
    if currency == "TOMAN":
        return amount
    if currency == "IRR":
        return amount // 10
    return None  # واحد مبهم منتشر نمی‌شود


SIZE_UNITS = {"kg": "kg", "کیلو": "kg", "کیلوگرم": "kg", "kilogram": "kg", "kilo": "kg",
              "lit": "l", "لیتر": "l", "litre": "l", "liter": "l",
              "عدد": "count", "عددی": "count", "حجم": "count", "count": "count"}
SIZE_CONVERSION = {"kg": 1.0, "l": 1.0, "count": 1.0, "g": 0.001, "گرم": 0.001, "گرمی": 0.001}


def parse_size(text: str) -> tuple[float | None, str | None]:
    """(مقدار، واحد نرمال) — «بستهٔ ۵ کیلویی» → (5, 'kg')؛ مبهم → (None, None)."""
    t = normalize_digits(text or "").lower()
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(کیلوگرم|کیلو|kilogram|kilo|kg|گرم|g|لیتر|لیتری|litre|liter|lit|عدد|عددی)\b", t)
    if m is None:
        return None, None
    value = float(m.group(1).replace(",", "."))
    unit_raw = m.group(2)
    if unit_raw in ("گرم", "g", "گرمی"):
        return value * SIZE_CONVERSION["g"], "kg"
    unit = SIZE_UNITS.get(unit_raw)
    if unit is None:
        return value, "count" if "عدد" in unit_raw else None
    return value, unit


# ── گارد واکشی امن ──

class _SafeRedirectHandler(HTTPRedirectHandler):
    def __init__(self, allowed_domains: set[str]):
        self.allowed_domains = allowed_domains

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = urlparse(newurl).hostname or ""
        if not _host_allowed(host, self.allowed_domains):
            raise ValidationError("تغییرمسیر به دامنهٔ خارج از فهرست مجاز — واکشی انجام نمی‌شود")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _host_allowed(host: str, allowed_domains: set[str]) -> bool:
    host = (host or "").lower()
    return any(host == d or host.endswith("." + d) for d in allowed_domains)


def _is_public_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    return not (addr.is_private or addr.is_loopback or addr.is_link_local
                or addr.is_reserved or addr.is_multicast or addr.is_unspecified)


def validate_fetch_url(url: str, allowed_domains: set[str]) -> str:
    """اعتبارسنجی مقصد و تغییرمسیرها — دسترسی واکشی‌گر به شبکهٔ خصوصی/داخلی مسدود است."""
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        raise ValidationError("فقط http/https واکشی می‌شود")
    if p.username or p.password:
        raise ValidationError("URL دارای اطلاعات ورود است")
    host = (p.hostname or "").lower()
    if not _host_allowed(host, allowed_domains):
        raise ValidationError("دامنهٔ مقصد در فهرست مجاز نیست؛ لینک فقط در صف بررسی می‌ماند")
    if p.port not in (None, 80, 443):
        raise ValidationError("پورت مقصد مجاز نیست")
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError as exc:
        raise ValidationError(f"دامنهٔ مقصد قابل حل نیست: {exc}") from exc
    for info in infos:
        ip = info[4][0]
        if not _is_public_ip(ip):
            raise ValidationError("مقصد به شبکهٔ خصوصی/داخلی اشاره می‌کند — واکشی مسدود شد")
    return url


def fetch_url(url: str, allowed_domains: set[str]) -> str:
    """واکشی محدود: سقف حجم، مهلت، تغییرمسیر داخل فهرست مجاز؛ بدون ارسال دادهٔ برج."""
    url = validate_fetch_url(url, allowed_domains)
    handler = _SafeRedirectHandler(allowed_domains)
    opener = build_opener(handler)
    req = Request(url, headers={"User-Agent": "TowerMarketPriceWatcher/1.0", "Accept-Language": "fa,en"})
    with opener.open(req, timeout=FETCH_TIMEOUT) as resp:
        return resp.read(MAX_FETCH_BYTES).decode("utf-8", "replace")


def extract_observation(html: str) -> dict:
    """استخراج محافظه‌کار: JSON-LD/meta قیمت؛ در نبودش «نامطمئن» — ساختگی ساخته نمی‌شود."""
    out = {"price_raw": None, "currency_text": "", "title": None, "external_id": None,
           "in_stock": True}
    for m in re.finditer(
            r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(m.group(1))
        except (ValueError, TypeError):
            continue
        items = data if isinstance(data, list) else [data]
        for d in items:
            if not isinstance(d, dict):
                continue
            if d.get("@type") in ("Product", "Offer") or "offers" in d:
                out["title"] = out["title"] or d.get("name")
                offer = d.get("offers") or d
                if isinstance(offer, dict):
                    out["price_raw"] = out["price_raw"] or offer.get("price")
                    cur = offer.get("priceCurrency") or ""
                    out["currency_text"] = out["currency_text"] or cur
    meta = re.search(r'itemprop=["\']price["\'][^>]*content=["\']([^"\']+)', html, re.I)
    if meta and out["price_raw"] is None:
        out["price_raw"] = meta.group(1)
    return out


# ── تطبیق و نمایش ──

def match_confidence(db: Session, obs: PriceObservation, offer: Offer) -> tuple[str, str | None]:
    """«همان کالا / مشابه قابل‌مقایسه / نامطمئن» — اولویت با شناسهٔ دقیق، سپس مشخصات تعیین‌کننده."""
    product = db.get(Product, offer.product_id)
    if obs.currency is None or obs.amount_toman is None:
        return MatchConfidence.uncertain, "ambiguous_currency"
    if obs.size_unit is None or obs.size_value is None:
        return MatchConfidence.uncertain, "ambiguous_size"
    if obs.condition != "new":
        return MatchConfidence.uncertain, "used_item"
    if obs.external_id and product and product.external_product_id \
            and obs.external_id == product.external_product_id:
        return MatchConfidence.exact, "external_id"
    offer_size, offer_unit = offer.unit_qty, _offer_unit(db, offer)
    if offer_size is not None and offer_unit == obs.size_unit:
        if abs(offer_size - obs.size_value) < 1e-9:
            same_brand = bool(obs.brand_model and product and product.brand
                              and obs.brand_model.lower() == product.brand.lower())
            return (MatchConfidence.exact, "specs") if same_brand else (MatchConfidence.comparable, "specs")
        return MatchConfidence.uncertain, "size_mismatch"  # کالای ۱ کیلویی ≠ بستهٔ ۵ کیلویی
    return MatchConfidence.uncertain, "title_only"  # شباهت عنوان فقط نامزد تطبیق است


def _offer_unit(db: Session, offer: Offer) -> str | None:
    """واحد اندازه‌گیری عرضه — از برچسب واحد و در نبودش از عنوان محصول (مثل «قند ۵ کیلو»)."""
    product = db.get(Product, offer.product_id)
    for text in ((product.unit_label or "") if product else "", (product.title or "") if product else ""):
        if text:
            _, unit = parse_size(text)
            if unit is not None:
                return unit
    return "count"


def auto_match(db: Session, obs: PriceObservation) -> list[ProductPriceMatch]:
    """تطبیق خودکار فقط برای شواهد با واحد و ارز روشن؛ بقیه برای بررسی داخلی می‌مانند."""
    matches = []
    offers = db.query(Offer).filter(Offer.market_id == obs.market_id,
                                    Offer.status == OfferStatus.active).all()
    for offer in offers:
        conf, basis = match_confidence(db, obs, offer)
        if conf == MatchConfidence.uncertain:
            continue
        m = ProductPriceMatch(market_id=obs.market_id, offer_id=offer.id,
                              observation_id=obs.id, confidence=conf, basis=basis,
                              verified_by_id=obs.recorded_by_id, verified_at=now_utc())
        db.add(m)
        matches.append(m)
    db.flush()
    return matches


def verify_match(db: Session, obs: PriceObservation, offer: Offer, confidence: str,
                 basis: str | None, verifier_id: int) -> ProductPriceMatch:
    """تأیید انسانی تطبیق — رد تطبیق قبلی، شاهد تاریخیِ پروندهٔ قبلی را پاک نمی‌کند."""
    if confidence not in (MatchConfidence.exact, MatchConfidence.comparable,
                          MatchConfidence.uncertain):
        raise ValidationError("سطح اطمینان نامعتبر است")
    m = ProductPriceMatch(market_id=obs.market_id, offer_id=offer.id, observation_id=obs.id,
                          confidence=confidence, basis=basis, verified_by_id=verifier_id,
                          verified_at=now_utc())
    db.add(m)
    db.flush()
    return m


def price_comparison(db: Session, offer: Offer, show_to_buyer_allowed: bool = True) -> dict:
    """نمایش به خریدار — بازهٔ نمونه‌هاست، نه تضمین کمترین قیمت بازار."""
    if not show_to_buyer_allowed:
        return {"enabled": False, "status": "hidden",
                "message": "نمایش قیمت بیرونی برای این برج فعال نیست"}
    now = now_utc()
    fresh_from = now - timedelta(days=FRESH_DAYS)
    rows = db.query(ProductPriceMatch, PriceObservation, PriceSource).join(
        PriceObservation, ProductPriceMatch.observation_id == PriceObservation.id).join(
        PriceSource, PriceObservation.source_id == PriceSource.id).filter(
        ProductPriceMatch.offer_id == offer.id,
        ProductPriceMatch.is_active == True,  # noqa: E712
        ProductPriceMatch.confidence.in_([MatchConfidence.exact, MatchConfidence.comparable]),
        PriceObservation.in_stock == True,  # noqa: E712
        PriceObservation.condition == "new",
        PriceObservation.currency.isnot(None),
        PriceObservation.observed_at >= fresh_from,
        PriceSource.status == PriceSourceStatus.active,
    ).all()
    witnesses: dict[int, list[int]] = {}  # چند لینک از یک منبع = یک شاهد مستقل
    stale_count = 0
    for match, obs, src in rows:
        if obs.observed_at < fresh_from or obs.amount_toman is None:
            stale_count += 1
            continue
        witnesses.setdefault(src.id, []).append(obs.amount_toman)
    stale_total = stale_count + db.query(PriceObservation).join(PriceSource).filter(
        PriceObservation.market_id == offer.market_id,
        PriceObservation.observed_at < fresh_from,
        PriceSource.status == PriceSourceStatus.active).count()
    source_rows = [db.get(PriceSource, sid) for sid in witnesses]
    sample = [{"source": s.name, "amount_toman": min(v) if v else None}
              for s, v in zip(source_rows, witnesses.values()) if s is not None]
    if len(witnesses) == 0:
        return {"enabled": True, "status": "unavailable",
                "message": "قیمت بیرونی قابل اتکا در دسترس نیست",
                "stale_observations": stale_total,
                "note": "این وضعیت خرید و انتشار عادی را متوقف نمی‌کند"}
    amounts = [a for vals in witnesses.values() for a in vals]
    payload = {
        "enabled": True, "offer_price_toman": offer.price_rials // 10,
        "last_checked": rows[0][1].observed_at.isoformat() if rows else None,
        "sources_count": len(witnesses), "samples": sample,
        "note": "این نمونه‌ها شاهد بررسی‌شده‌اند؛ نه تضمین کمترین قیمت بازار",
    }
    if len(witnesses) == 1:
        payload["status"] = "single_sample"
        payload["message"] = "یک نمونهٔ قیمت بررسی‌شده"  # نه «بازهٔ بازار»
        payload["amount_toman"] = amounts[0]
    else:
        payload["status"] = "range"
        payload["message"] = f"نمونه‌های بیرونی از {len(witnesses)} منبع مستقل"
        payload["min_toman"] = min(amounts)
        payload["max_toman"] = max(amounts)
        shipping_known = all(o.shipping_known for _, o, _s in rows)
        payload["shipping_note"] = None if shipping_known else "هزینهٔ ارسال بعضی منابع نامشخص است"
    return payload


# ── گردش کار ثبت/تأیید/واکشی ──

def submit_link(db: Session, market_id: int, url: str, user_id: int,
                offer_id: int | None = None, note: str | None = None) -> PriceLinkSubmission:
    if not url.startswith(("http://", "https://")):
        raise ValidationError("لینک باید با http/https شروع شود")
    sub = PriceLinkSubmission(market_id=market_id, offer_id=offer_id, url=url[:600],
                              note=note, submitted_by_id=user_id)
    db.add(sub)
    db.flush()
    return sub


def verify_submission(db: Session, sub: PriceLinkSubmission, verifier: User,
                      source_name: str, kind: str, base_domain: str,
                      robots_note: str | None = None) -> PriceSource:
    """بررسی انسانی — پس از تأیید، منبع با دامنهٔ مصوب ثبت می‌شود؛ بدون تأیید فقط صف بررسی."""
    if sub.status != PriceSubmissionStatus.pending:
        raise Conflict("این پیشنهاد قبلاً بررسی شده است")
    host = (urlparse(sub.url).hostname or "").lower()
    domain = (base_domain or host).lower().lstrip(".")
    if not host.endswith(domain) and host != domain:
        raise ValidationError("دامنهٔ منبع با لینک پیشنهادی هم‌خوان نیست")
    src = PriceSource(market_id=sub.market_id, name=source_name, kind=kind, base_domain=domain,
                      robots_note=robots_note, verified_by_id=verifier.id)
    db.add(src)
    db.flush()
    sub.status = PriceSubmissionStatus.verified
    sub.source_id = src.id
    sub.verified_by_id = verifier.id
    sub.decided_at = now_utc()
    return src


def reject_submission(db: Session, sub: PriceLinkSubmission, verifier: User, note: str | None) -> None:
    if sub.status != PriceSubmissionStatus.pending:
        raise Conflict("این پیشنهاد قبلاً بررسی شده است")
    sub.status = PriceSubmissionStatus.rejected
    sub.verified_by_id = verifier.id
    sub.verify_note = note
    sub.decided_at = now_utc()


def queue_fetch_job(db: Session, source: PriceSource, url: str,
                    submission_id: int | None = None, requested_by_id: int | None = None) -> PriceFetchJob:
    """صف واکشی — اجرا در پردازشگر جدا؛ در پرتیبل با اجرای دستی مدیر."""
    job = PriceFetchJob(market_id=source.market_id, source_id=source.id,
                        submission_id=submission_id, url=url[:600],
                        requested_by_id=requested_by_id)
    db.add(job)
    db.flush()
    return job


def run_pending_jobs(db: Session, max_jobs: int = 10) -> dict:
    """پردازشگر قیمت — جدا از درخواست خرید؛ خرابی مکرر منبع را متوقف می‌کند."""
    jobs = db.query(PriceFetchJob).filter(
        PriceFetchJob.status == PriceFetchJobStatus.queued).order_by(
        PriceFetchJob.id.asc()).limit(max_jobs).all()
    done = failed = skipped = 0
    for job in jobs:
        src = db.get(PriceSource, job.source_id)
        if src is None or src.status != PriceSourceStatus.active:
            job.status = PriceFetchJobStatus.skipped
            job.error = job.error or "منبع فعال نیست؛ واکشی انجام نمی‌شود"
            skipped += 1
            continue
        job.status = PriceFetchJobStatus.running
        try:
            html = fetch_url(job.url, {src.base_domain})
            data = extract_observation(html)
            price_raw = parse_amount(str(data.get("price_raw"))) if data.get("price_raw") is not None else None
            currency = detect_currency(str(data.get("price_raw"))) if data.get("price_raw") is not None \
                else (detect_currency(data.get("currency_text") or ""))
            if price_raw is None:
                raise ValidationError("قیمت قابل استخراج نبود — شاهد ساختگی ثبت نمی‌شود")
            obs = PriceObservation(
                market_id=job.market_id, source_id=src.id, submission_id=job.submission_id,
                url=job.url, product_title=(data.get("title") or src.name)[:200],
                brand_model=None, external_id=None,
                size_value=None, size_unit=None, condition="new", in_stock=True,
                amount=price_raw, currency=currency, amount_toman=to_toman(price_raw, currency),
                shipping_known=False, observed_at=now_utc(),
                confidence=MatchConfidence.uncertain, recorded_by_id=job.requested_by_id)
            db.add(obs)
            db.flush()
            auto_match(db, obs)
            job.observation_id = obs.id
            job.status = PriceFetchJobStatus.done
            src.consecutive_failures = 0
            src.last_error = None
            done += 1
        except Exception as exc:  # noqa: BLE001 — خطا در وضعیت کار ثبت می‌شود
            job.status = PriceFetchJobStatus.failed
            job.error = str(exc)[:300]
            job.attempts += 1
            src.consecutive_failures += 1
            src.last_error = job.error
            if src.consecutive_failures >= CIRCUIT_BREAK_AT:
                src.status = PriceSourceStatus.broken  # توقف واکشی + هشدار بررسی
            failed += 1
        job.finished_at = now_utc()
    db.flush()
    return {"done": done, "failed": failed, "skipped": skipped}
