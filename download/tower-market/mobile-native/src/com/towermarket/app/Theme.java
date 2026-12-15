package com.towermarket.app;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

/** پاکت کیهانی «سرخابی + فیروزه‌ای روی سرمه‌ای» — هم‌سو با تم v1.16.2 + کارخانهٔ ویجت‌ها */
public final class Theme {
    public static final int NAVY = Color.parseColor("#0B0721");
    public static final int NAVY_2 = Color.parseColor("#16122B");
    public static final int CARD = Color.parseColor("#1D1433");
    public static final int CARD_2 = Color.parseColor("#241840");
    public static final int PLUM = Color.parseColor("#2A1240");
    public static final int LINE = Color.parseColor("#2E2447");
    public static final int PINK = Color.parseColor("#E44FA0");
    public static final int PINK_DARK = Color.parseColor("#B13C86");
    public static final int PINK_SOFT = Color.parseColor("#F27BC0");
    public static final int CYAN = Color.parseColor("#37DCF2");
    public static final int GREEN = Color.parseColor("#3DDC97");
    public static final int AMBER = Color.parseColor("#FFC857");
    public static final int RED = Color.parseColor("#FF5D7A");
    public static final int WHITE = Color.parseColor("#FFFFFF");
    public static final int MUTED = Color.parseColor("#B9C0CF");
    public static final int FADE = Color.parseColor("#8C93A8");
    public static final String VERSION = "1.17.0";

    private Theme() {}

    public static float dp(Context c, float v) {
        return v * c.getResources().getDisplayMetrics().density;
    }

    public static int dip(Context c, float v) {
        return (int) dp(c, v);
    }

    public static GradientDrawable fill(int color, float radiusDp) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(radiusDp);
        return g;
    }

    public static GradientDrawable grad(int from, int to, float radiusDp) {
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{from, to});
        g.setCornerRadius(radiusDp);
        return g;
    }

    public static GradientDrawable stroke(int strokeColor, float strokeDp, int fillColor, float radiusDp) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(fillColor);
        g.setCornerRadius(radiusDp);
        g.setStroke(Math.max(1, (int) strokeDp), strokeColor);
        return g;
    }

    // ── متن‌ها ────────────────────────────────────────────────────────────
    public static TextView text(Context c, String s, float sp, int color, boolean bold) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(color);
        t.setTypeface(Typeface.DEFAULT_BOLD, bold ? Typeface.BOLD : Typeface.NORMAL);
        return t;
    }

    public static TextView title(Context c, String s) {
        return text(c, s, 20, WHITE, true);
    }

    public static TextView muted(Context c, String s) {
        return text(c, s, 12, MUTED, false);
    }

    public static TextView chip(Context c, String s, int color) {
        TextView t = text(c, s, 11, color, true);
        t.setBackground(stroke(color, 1, withAlpha(color, 0x22), 999));
        t.setPadding(dip(c, 10), dip(c, 4), dip(c, 10), dip(c, 4));
        return t;
    }

    public static int withAlpha(int color, int alpha) {
        return Color.argb(alpha, Color.red(color), Color.green(color), Color.blue(color));
    }

    public static LinearLayout row(Context c) {
        LinearLayout l = new LinearLayout(c);
        l.setOrientation(LinearLayout.HORIZONTAL);
        l.setGravity(Gravity.CENTER_VERTICAL);
        return l;
    }

    public static LinearLayout col(Context c) {
        LinearLayout l = new LinearLayout(c);
        l.setOrientation(LinearLayout.VERTICAL);
        return l;
    }

    /** کارت استاندارد با حاشیهٔ نرم و گوشهٔ گرد */
    public static LinearLayout card(Context c) {
        LinearLayout l = col(c);
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{CARD, withAlpha(PLUM, 0xAA)});
        g.setCornerRadius(dp(c, 16));
        g.setStroke(1, LINE);
        l.setBackground(g);
        int p = dip(c, 14);
        l.setPadding(p, p, p, p);
        return l;
    }

    public static LinearLayout cardTint(Context c, int color, float alpha) {
        LinearLayout l = col(c);
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{withAlpha(color, (int) (alpha * 255)), withAlpha(color, (int) (alpha * 90))});
        g.setCornerRadius(dp(c, 16));
        g.setStroke(1, withAlpha(color, 0x55));
        l.setBackground(g);
        int p = dip(c, 14);
        l.setPadding(p, p, p, p);
        return l;
    }

    public static Button button(Context c, String label, int from, int to) {
        Button b = new Button(c);
        b.setText(label);
        b.setTextSize(14);
        b.setTextColor(WHITE);
        b.setTypeface(Typeface.DEFAULT_BOLD, Typeface.BOLD);
        b.setAllCaps(false);
        b.setBackground(grad(from, to, dp(c, 22)));
        b.setPadding(dip(c, 22), dip(c, 10), dip(c, 22), dip(c, 10));
        b.setStateListAnimator(null);
        return b;
    }

    public static Button primary(Context c, String label) {
        return button(c, label, PINK, PINK_DARK);
    }

    public static Button ghost(Context c, String label, int color) {
        Button b = button(c, label, withAlpha(color, 0x33), withAlpha(color, 0x22));
        b.setBackground(stroke(color, 1, withAlpha(color, 0x1A), dp(c, 22)));
        b.setTextColor(color);
        return b;
    }

    public static EditText input(Context c, String hint) {
        EditText e = new EditText(c);
        e.setHint(hint);
        e.setHintTextColor(FADE);
        e.setTextColor(WHITE);
        e.setTextSize(14);
        e.setBackground(stroke(LINE, 1, withAlpha(CARD_2, 0xCC), dp(c, 14)));
        e.setPadding(dip(c, 14), dip(c, 11), dip(c, 14), dip(c, 11));
        return e;
    }

    public static ScrollView scroller(Context c, View content) {
        ScrollView s = new ScrollView(c);
        s.setFillViewport(true);
        s.setBackgroundColor(Color.TRANSPARENT);
        s.addView(content);
        return s;
    }

    /** ردیف چیپ‌های اسکرول‌افقی (دسته‌بندی‌ها/فیلترها) */
    public static HorizontalScrollView chipsRow(Context c, LinearLayout inner) {
        HorizontalScrollView h = new HorizontalScrollView(c);
        h.setHorizontalScrollBarEnabled(false);
        inner.setOrientation(LinearLayout.HORIZONTAL);
        inner.setGravity(Gravity.CENTER_VERTICAL);
        int p = dip(c, 4);
        inner.setPadding(p, p, p, p);
        h.addView(inner);
        return h;
    }

    public static void toast(Context c, String msg) {
        Toast t = Toast.makeText(c.getApplicationContext(), msg, Toast.LENGTH_SHORT);
        TextView v = text(c, msg, 13, WHITE, true);
        v.setBackground(fill(withAlpha(NAVY_2, 0xF2), dp(c, 14)));
        v.setPadding(dip(c, 16), dip(c, 10), dip(c, 16), dip(c, 10));
        t.setView(v);
        t.show();
    }

    // ── قالب‌بندی اعداد و پول ─────────────────────────────────────────────
    public static final String FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";

    public static String fa(long n) {
        String s = String.valueOf(n);
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            b.append(ch >= '0' && ch <= '9' ? FA_DIGITS.charAt(ch - '0') : ch);
        }
        return b.toString();
    }

    public static String grouped(long n) {
        String s = String.valueOf(n);
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            b.append(s.charAt(i));
            int left = s.length() - 1 - i;
            if (left > 0 && left % 3 == 0) b.append('٬');
        }
        return fa(Long.parseLong(b.toString().replace("٬", "").replace("٫", "")));
    }

    /** ریال → تومان با جداکنندهٔ فارسی */
    public static String money(long rials) {
        return grouped(rials / 10) + " تومان";
    }

    public static String moneyShort(long rials) {
        long t = rials / 10;
        if (t >= 1000000) return fa(Math.round(t / 100000.0) / 10.0 > 0 ? (t / 1000000) : 0)
                + (t / 1000000 > 0 ? " م" : "");
        if (t >= 1000) return fa(t / 1000) + " هـ";
        return fa(t);
    }
}
