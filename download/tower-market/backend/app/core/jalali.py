"""تاریخ جلالی — تبدیل میلادی به شمسی بدون وابستگی بیرونی (الگوریتم استاندارد).

برچسب دورهٔ شارژ ماهانه: «1405-01» = فروردین ۱۴۰۵.
"""
from datetime import date


def to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100) \
        + ((gy2 + 399) // 400) + gd + g_d_m[gm - 1]
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + (days // 31)
        jd = 1 + (days % 31)
    else:
        jm = 7 + ((days - 186) // 30)
        jd = 1 + ((days - 186) % 30)
    return jy, jm, jd


def period_label(d: date | None = None) -> str:
    """برچسب دورهٔ جلالی ماهانه — مثلاً 1405-09."""
    d = d or date.today()
    jy, jm, _ = to_jalali(d.year, d.month, d.day)
    return f"{jy}-{jm:02d}"


JALALI_MONTHS_FA = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
                    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


def period_label_fa(label: str) -> str:
    """1405-09 → آذر ۱۴۰۵ (برای نمایش)."""
    try:
        y, m = label.split("-")
        return f"{JALALI_MONTHS_FA[int(m) - 1]} {int(y)}"
    except Exception:
        return label


def previous_period(label: str) -> str:
    """1405-01 → 1404-12 (برای گزارش روند)."""
    try:
        y, m = int(label.split("-")[0]), int(label.split("-")[1])
        return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"
    except Exception:
        return label
