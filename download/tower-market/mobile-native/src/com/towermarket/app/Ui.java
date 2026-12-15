package com.towermarket.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

/** ویجت‌های مشترک صفحات: کارت آمار، ردیف لیست، حالت خالی/خطا، شیت پایین، تأیید */
public final class Ui {
    private Ui() {}

    public interface Action {
        void run();
    }

    /** تیتر بخش با نقطهٔ صورتی */
    public static LinearLayout sectionHeader(Context c, String title, String actionLabel, Action action) {
        LinearLayout row = Theme.row(c);
        View dot = new View(c);
        dot.setBackground(Theme.fill(Theme.PINK, 99));
        row.addView(dot, new LinearLayout.LayoutParams(Theme.dip(c, 8), Theme.dip(c, 8)));
        LinearLayout.LayoutParams dl = (LinearLayout.LayoutParams) dot.getLayoutParams();
        dl.rightMargin = Theme.dip(c, 8);
        dot.setLayoutParams(dl);
        TextView t = Theme.text(c, title, 16, Theme.WHITE, true);
        row.addView(t, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        if (actionLabel != null && action != null) {
            TextView a = Theme.text(c, actionLabel, 12, Theme.CYAN, true);
            a.setPadding(Theme.dip(c, 8), Theme.dip(c, 4), 0, Theme.dip(c, 4));
            a.setOnClickListener(v -> action.run());
            row.addView(a);
        }
        return row;
    }

    /** کارت آمار کوچک (شبکهٔ ۲ستونه) */
    public static LinearLayout statCard(Context c, String label, String value, int color) {
        LinearLayout card = Theme.cardTint(c, color, 0.10f);
        card.setGravity(Gravity.CENTER);
        TextView v = Theme.text(c, value, 19, color, true);
        v.setGravity(Gravity.CENTER);
        TextView l = Theme.muted(c, label);
        l.setGravity(Gravity.CENTER);
        card.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        card.addView(l);
        return card;
    }

    /** ردیف لیست با عنوان + زیرنویس + مقدار انتهایی و رنگ وضعیت */
    public static LinearLayout listRow(Context c, String title, String subtitle,
                                       String trailing, int trailingColor, Action onClick) {
        LinearLayout card = Theme.card(c);
        card.setPadding(Theme.dip(c, 12), Theme.dip(c, 11), Theme.dip(c, 12), Theme.dip(c, 11));
        card.setOrientation(LinearLayout.VERTICAL);
        LinearLayout top = Theme.row(c);
        TextView t = Theme.text(c, title, 14, Theme.WHITE, true);
        top.addView(t, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        if (trailing != null) {
            TextView tr = Theme.text(c, trailing, 12, trailingColor <= 0 ? Theme.PINK_SOFT : trailingColor, true);
            top.addView(tr);
        }
        card.addView(top);
        if (subtitle != null && !subtitle.isEmpty()) {
            TextView s = Theme.muted(c, subtitle);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.topMargin = Theme.dip(c, 3);
            card.addView(s, lp);
        }
        if (onClick != null) {
            card.setOnClickListener(v -> onClick.run());
            card.setForeground(pickBorder(c));
        }
        return card;
    }

    private static android.graphics.drawable.RippleDrawable pickBorder(Context c) {
        android.graphics.drawable.GradientDrawable mask = Theme.fill(Theme.WHITE, 16);
        return new android.graphics.drawable.RippleDrawable(
                android.content.res.ColorStateList.valueOf(Theme.withAlpha(Theme.PINK, 60)), null, mask);
    }

    /** ردیف با آواتار حرف اول */
    public static LinearLayout avatarRow(Context c, String name, String sub, String trailing,
                                         int trailingColor, Action onClick) {
        LinearLayout card = Theme.card(c);
        card.setOrientation(LinearLayout.HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        TextView av = Theme.text(c, name.isEmpty() ? "؟" : name.substring(0, 1), 16, Theme.WHITE, true);
        av.setGravity(Gravity.CENTER);
        av.setBackground(Theme.grad(Theme.PINK, Theme.PINK_DARK, 999));
        LinearLayout.LayoutParams alp = new LinearLayout.LayoutParams(Theme.dip(c, 40), Theme.dip(c, 40));
        card.addView(av, alp);
        LinearLayout mid = Theme.col(c);
        LinearLayout.LayoutParams ml = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        ml.leftMargin = Theme.dip(c, 10);
        TextView t = Theme.text(c, name, 14, Theme.WHITE, true);
        mid.addView(t);
        if (sub != null && !sub.isEmpty()) mid.addView(Theme.muted(c, sub));
        card.addView(mid, ml);
        if (trailing != null) {
            TextView tr = Theme.text(c, trailing, 12, trailingColor <= 0 ? Theme.PINK_SOFT : trailingColor, true);
            card.addView(tr);
        }
        if (onClick != null) card.setOnClickListener(v -> onClick.run());
        return card;
    }

    /** تصویر آفر با جای‌گزار گرادیانی */
    public static ImageView offerImage(Context c, String imageUrl, String title, int heightDp) {
        ImageView iv = new ImageView(c);
        iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Theme.dip(c, heightDp));
        iv.setLayoutParams(lp);
        iv.setBackground(Theme.grad(Theme.PLUM, Theme.NAVY_2, Theme.dp(c, 12)));
        final String initial = title == null || title.isEmpty() ? "ب" : title.substring(0, 1);
        Api.image(imageUrl, bm -> {
            if (bm != null) {
                iv.setImageBitmap(bm);
                iv.setBackground(null);
            } else {
                TextView ph = Theme.text(c, initial, 30, Theme.withAlpha(Theme.PINK_SOFT, 200), true);
                // جای‌گزار متنی به‌صورت لایه — ساده: آیکون گرادیانی می‌ماند
            }
        });
        return iv;
    }

    /** حالت خالی/خطا با دکمهٔ تلاش دوباره */
    public static LinearLayout state(Context c, String msg, boolean error, Action retry) {
        LinearLayout box = Theme.col(c);
        box.setGravity(Gravity.CENTER);
        int p = Theme.dip(c, 30);
        box.setPadding(p, p * 2, p, p * 2);
        TextView icon = Theme.text(c, error ? "☄" : "✦", 34,
                error ? Theme.RED : Theme.PINK_SOFT, true);
        icon.setGravity(Gravity.CENTER);
        box.addView(icon);
        TextView t = Theme.text(c, msg, 14, error ? Theme.MUTED : Theme.FADE, false);
        t.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tl.topMargin = Theme.dip(c, 10);
        box.addView(t, tl);
        if (error && retry != null) {
            Button b = Theme.ghost(c, "تلاش دوباره", Theme.CYAN);
            LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            bl.topMargin = Theme.dip(c, 14);
            box.addView(b, bl);
            b.setOnClickListener(v -> retry.run());
        }
        return box;
    }

    /** شیت پایین کیهانی — بستن با لمس بیرون */
    public static void sheet(Activity a, String title, View content) {
        ScrollView sc = new ScrollView(a);
        LinearLayout box = Theme.col(a);
        box.setBackground(Theme.fill(Theme.NAVY_2, Theme.dp(a, 22)));
        box.setPadding(Theme.dip(a, 18), Theme.dip(a, 16), Theme.dip(a, 18), Theme.dip(a, 22));
        LinearLayout head = Theme.row(a);
        View dot = new View(a);
        dot.setBackground(Theme.fill(Theme.CYAN, 99));
        head.addView(dot, new LinearLayout.LayoutParams(Theme.dip(a, 8), Theme.dip(a, 8)));
        LinearLayout.LayoutParams dl = (LinearLayout.LayoutParams) dot.getLayoutParams();
        dl.rightMargin = Theme.dip(a, 8);
        dot.setLayoutParams(dl);
        head.addView(Theme.title(a, title));
        box.addView(head);
        LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        cl.topMargin = Theme.dip(a, 12);
        box.addView(content, cl);
        sc.addView(box);
        new AlertDialog.Builder(a)
                .setView(sc)
                .setPositiveButton("بستن", null)
                .show();
    }

    /** تأیید ساده */
    public static void confirm(Activity a, String msg, Action yes) {
        new AlertDialog.Builder(a)
                .setTitle("بازار برج")
                .setMessage(msg)
                .setPositiveButton("بله", (d, w) -> yes.run())
                .setNegativeButton("انصراف", null)
                .show();
    }

    /** ورودی متنی داخل دیالوگ و اجرای اکشن */
    public static void prompt(Activity a, String title, String hint, String prefill,
                              boolean numeric, Action2 onOk) {
        LinearLayout box = Theme.col(a);
        int p = Theme.dip(a, 18);
        box.setPadding(p, p, p, 0);
        EditText e = Theme.input(a, hint);
        e.setText(prefill == null ? "" : prefill);
        if (numeric) e.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);
        box.addView(e);
        new AlertDialog.Builder(a)
                .setTitle(title)
                .setView(box)
                .setPositiveButton("ثبت", (d, w) -> onOk.run(e.getText().toString().trim()))
                .setNegativeButton("انصراف", null)
                .show();
    }

    public interface Action2 {
        void run(String value);
    }

    /** رنگ وضعیت فارسی */
    public static int statusColor(String status) {
        if (status == null) return Theme.MUTED;
        switch (status) {
            case "paid": case "delivered": case "active": case "approved": case "ready":
            case "done": case "accepted": case "open": case "published":
                return Theme.GREEN;
            case "pending": case "preparing": case "awaiting": case "requested":
            case "scheduled": case "draft":
                return Theme.AMBER;
            case "rejected": case "canceled": case "cancelled": case "failed": case "void":
            case "overdue": case "unpaid": case "blocked":
                return Theme.RED;
            default:
                return Theme.CYAN;
        }
    }

    public static String statusLabel(String status) {
        if (status == null || status.isEmpty()) return "—";
        switch (status) {
            case "paid": return "پرداخت‌شده";
            case "unpaid": return "پرداخت‌نشده";
            case "delivered": return "تحویل‌شده";
            case "active": return "فعال";
            case "approved": return "تأییدشده";
            case "ready": return "آمادهٔ تحویل";
            case "preparing": return "در حال آماده‌سازی";
            case "pending": return "در انتظار";
            case "requested": return "درخواست‌شده";
            case "open": return "باز";
            case "draft": return "پیش‌نویس";
            case "rejected": return "رد‌شده";
            case "canceled": case "cancelled": return "لغو‌شده";
            case "failed": return "ناموفق";
            case "void": return "ابطال‌شده";
            case "overdue": return "معوق";
            case "published": return "منتشر‌شده";
            case "scheduled": return "زمان‌بندی‌شده";
            default: return status;
        }
    }

    /** تبدیل آرایهٔ امن */
    public static JSONArray arr(JSONObject o, String key) {
        return o == null ? new JSONArray() : o.optJSONArray(key);
    }
}
