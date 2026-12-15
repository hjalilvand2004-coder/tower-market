package com.towermarket.app;

import android.app.Activity;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

/** تب بیشتر — پروفایل + منوی کامل قابلیت‌ها (نقش‌محور) */
public final class PageMore {
    private PageMore() {}

    public static View build(HomeActivity home) {
        Activity a = home;
        LinearLayout root = Theme.col(a);
        int p = Theme.dip(a, 14);
        root.setPadding(p, p, p, Theme.dip(a, 20));

        // کارت پروفایل
        JSONObject u = Store.user();
        String name = u == null ? "کاربر" : u.optString("full_name", u.optString("display_name", "کاربر"));
        String unit = u == null ? "" : u.optString("unit") == null ? "" :
                "واحد " + Theme.fa(u.optInt("unit"));
        LinearLayout card = Theme.cardTint(a, Theme.PINK, 0.14f);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setOrientation(LinearLayout.HORIZONTAL);
        TextView av = Theme.text(a, name.isEmpty() ? "؟" : name.substring(0, 1), 22, Theme.WHITE, true);
        av.setGravity(Gravity.CENTER);
        av.setBackground(Theme.grad(Theme.PINK, Theme.PINK_DARK, 999));
        card.addView(av, new LinearLayout.LayoutParams(Theme.dip(a, 56), Theme.dip(a, 56)));
        LinearLayout mid = Theme.col(a);
        LinearLayout.LayoutParams ml = new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        ml.rightMargin = Theme.dip(a, 10);
        mid.addView(Theme.text(a, name, 16, Theme.WHITE, true));
        mid.addView(Theme.muted(a, PageHome.roleLabel(Store.role())
                + (unit.isEmpty() ? "" : " · " + unit)));
        card.addView(mid, ml);
        TextView edit = Theme.text(a, "ویرایش لقب", 12, Theme.CYAN, true);
        edit.setOnClickListener(v -> Ui.prompt(a, "لقب شما در برج", "مثلاً «همسایهٔ واحد ۳»", "", false,
                alias -> {
                    JSONObject body = new JSONObject();
                    try {
                        body.put("alias", alias);
                    } catch (Exception ignored) {}
                    Api.patch("/api/v1/markets/" + mk() + "/me/alias", body, (r, e) -> Api.ui(() ->
                            Theme.toast(a, e == null ? "ذخیره شد ✓" : "خطا: " + LoginActivity.msgOf(e))));
                }));
        card.addView(edit);
        root.addView(card, gap(a, 0));

        // منوی اصلی
        root.addView(Ui.sectionHeader(a, "مالی", null, null), gap(a, 16));
        root.addView(item(a, "💰", "کیف پول — موجودی، شارژ، تراکنش‌ها", () -> Sheets.wallet(home)));
        root.addView(item(a, "🧾", "شارژ ساختمان — صورتحساب و پرداخت", () -> Sheets.charges(home)));

        root.addView(Ui.sectionHeader(a, "مشارکت و اعتماد", null, null), gap(a, 16));
        root.addView(item(a, "🗳", "نظرسنجی‌ها — رأی و نتایج", () -> Sheets.surveys(home)));
        root.addView(item(a, "🎁", "کمپین‌های رفاهی برج", () -> Sheets.welfare(home)));
        root.addView(item(a, "⚖", "اختلافات و شکایات", () -> Sheets.disputes(home)));
        root.addView(item(a, "📜", "منشور و سیاست‌های برج (حاکمیت)", () -> Sheets.governance(home)));
        root.addView(item(a, "🏅", "امتیاز، نشان‌ها و آموزش", () -> Sheets.reputation(home)));

        root.addView(Ui.sectionHeader(a, "کارگاه و تحویل", null, null), gap(a, 16));
        root.addView(item(a, "🏭", "ایستگاه‌های توزیع (نودهای من)", () -> Panels.nodesMine(home)));

        String role = Store.role();
        root.addView(Ui.sectionHeader(a, "پنل‌های نقش", null, null), gap(a, 16));
        root.addView(item(a, "🧑‍🍳", "پنل فروشندهٔ ساکن — آفرها و سفارش‌ها",
                () -> Panels.sellerPanel(home)));
        root.addView(item(a, "🛵", "مأموریت‌های تحویل من",
                () -> Panels.agentDeliveries(home)));
        root.addView(item(a, "🛠", "پنل مدیریت برج", () -> Panels.adminPanel(home)));
        if (Store.isSuperAdmin()) {
            root.addView(item(a, "🛡", "پنل ابرمدیر — کاربران و برج‌ها",
                    () -> Panels.superPanel(home)));
        }

        root.addView(Ui.sectionHeader(a, "عمومی", null, null), gap(a, 16));
        root.addView(item(a, "🔔", "اعلان‌ها", () -> Sheets.notifications(home)));
        root.addView(item(a, "👥", "پیوستن به برج دیگر با کد عضویت", () -> Sheets.joinMarket(home)));
        root.addView(item(a, "⚙", "تنظیمات — آدرس سرور، درباره", () -> Sheets.settings(home)));

        return Theme.scroller(a, root);
    }

    private static String mk() {
        return Store.marketId() == null ? "1" : Store.marketId();
    }

    private static LinearLayout.LayoutParams gap(Activity a, int dp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp;
        return lp;
    }

    private static LinearLayout item(Activity a, String icon, String label, Runnable open) {
        LinearLayout card = Theme.card(a);
        card.setOrientation(LinearLayout.HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(Theme.dip(a, 12), Theme.dip(a, 10), Theme.dip(a, 12), Theme.dip(a, 10));
        TextView ic = Theme.text(a, icon, 18, Theme.PINK_SOFT, false);
        card.addView(ic);
        TextView t = Theme.text(a, label, 13, Theme.WHITE, false);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        tl.rightMargin = Theme.dip(a, 8);
        t.setLayoutParams(tl);
        card.addView(t);
        TextView arrow = Theme.text(a, "‹", 16, Theme.MUTED, true);
        card.addView(arrow);
        card.setOnClickListener(v -> open.run());
        return card;
    }
}
