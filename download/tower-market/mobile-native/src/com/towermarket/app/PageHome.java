package com.towermarket.app;

import android.app.Activity;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

/** تب خانه — داشبورد نقش‌محور از /me/dashboard + آمار عمومی */
public final class PageHome {
    private PageHome() {}

    public static View build(HomeActivity home) {
        Activity a = home;
        LinearLayout root = Theme.col(a);
        int p = Theme.dip(a, 14);
        root.setPadding(p, p, p, Theme.dip(a, 20));

        // کارت خوش‌آمد
        LinearLayout hero = Theme.cardTint(a, Theme.PINK, 0.12f);
        JSONObject u = Store.user();
        String name = u == null ? "" : u.optString("display_name", u.optString("full_name", "همسایه"));
        TextView hello = Theme.text(a, "سلام " + name + " 👋", 18, Theme.WHITE, true);
        hero.addView(hello);
        String role = Store.role();
        String roleFa = roleLabel(role);
        TextView sub = Theme.muted(a, roleFa + " برج «" + Store.marketName() + "» — همه‌چیز همین‌جاست: بازار، سفارش‌ها، کیف پول و شارژ.");
        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        sl.topMargin = Theme.dip(a, 4);
        hero.addView(sub, sl);
        root.addView(hero, match(a, Theme.dip(a, 12)));

        LinearLayout grid = grid(a, 2);
        root.addView(grid, match(a, Theme.dip(a, 12)));

        LinearLayout wrap = Theme.col(a);
        root.addView(wrap, match(a, 0));

        LinearLayout loading = Ui.state(a, "در حال دریافت داشبورد…", false, null);
        root.addView(loading, match(a, 0));

        Api.get("/api/v1/me/dashboard", (res, err) -> Api.ui(() -> {
            root.removeView(loading);
            if (err != null || res == null) {
                root.addView(Ui.state(a, "دریافت داشبورد ناموفق: " + LoginActivity.msgOf(err),
                        true, () -> home.reload()), match(a, 0));
                return;
            }
            fillGrid(a, grid, res);
            fillSections(home, wrap, res);
        }));
        return Theme.scroller(a, root);
    }

    private static LinearLayout.LayoutParams match(Activity a, int topDp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = topDp;
        return lp;
    }

    private static LinearLayout grid(Activity a, int cols) {
        LinearLayout g = Theme.col(a);
        g.setTag(cols);
        return g;
    }

    private static void addPair(LinearLayout grid, LinearLayout c1, LinearLayout c2, Activity a) {
        LinearLayout row = Theme.row(a);
        LinearLayout.LayoutParams p1 = new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        p1.rightMargin = Theme.dip(a, 6);
        LinearLayout.LayoutParams p2 = new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        p2.leftMargin = Theme.dip(a, 6);
        row.addView(c1, p1);
        row.addView(c2, p2);
        LinearLayout.LayoutParams rl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        rl.topMargin = Theme.dip(a, 6);
        grid.addView(row, rl);
    }

    private static void fillGrid(Activity a, LinearLayout grid, JSONObject d) {
        JSONObject wallet = d.optJSONObject("wallet");
        JSONObject ch = d.optJSONObject("my_charges");
        JSONObject buyer = d.optJSONObject("buyer");
        long balance = wallet == null ? 0 : wallet.optLong("balance_rials");
        long credit = wallet == null ? 0 : wallet.optLong("credit_limit_rials");
        long debt = ch == null ? 0 : ch.optLong("total_debt_rials", ch.optLong("remaining_rials"));
        long unpaid = ch == null ? 0 : ch.optLong("unpaid_count");
        int ordersTotal = buyer == null ? 0 : buyer.optInt("orders_total");
        int ordersOpen = buyer == null ? 0 : buyer.optInt("orders_open");
        int unread = d.optInt("notifications_unread");
        int surveys = d.optInt("open_surveys");

        addPair(grid, Ui.statCard(a, "موجودی کیف پول", Theme.money(balance), Theme.GREEN),
                Ui.statCard(a, "سقف اعتبار", Theme.money(credit), Theme.CYAN), a);
        addPair(grid, Ui.statCard(a, "بدهی شارژ" + (unpaid > 0 ? " (" + Theme.fa(unpaid) + " قسط)" : ""),
                        Theme.money(debt), debt > 0 ? Theme.RED : Theme.GREEN),
                Ui.statCard(a, "سفارش‌های من", Theme.fa(ordersTotal) + " (باز: " + Theme.fa(ordersOpen) + ")",
                        Theme.PINK_SOFT), a);
        addPair(grid, Ui.statCard(a, "اعلان‌های نخوانده", Theme.fa(unread), unread > 0 ? Theme.AMBER : Theme.MUTED),
                Ui.statCard(a, "نظرسنجی‌های باز", Theme.fa(surveys), surveys > 0 ? Theme.CYAN : Theme.MUTED), a);
        JSONObject seller = d.optJSONObject("seller");
        if (seller != null) {
            addPair(grid, Ui.statCard(a, "سفارش‌های فروشگاه من",
                            Theme.fa(seller.optInt("orders_total")) + " (باز: " + Theme.fa(seller.optInt("orders_open")) + ")",
                            Theme.AMBER),
                    Ui.statCard(a, "آفرهای من", Theme.fa(seller.optInt("offers_total")),
                            Theme.AMBER), a);
        }
        JSONObject admin = d.optJSONObject("admin");
        if (admin != null) {
            addPair(grid, Ui.statCard(a, "تأییدهای معلق (مدیر)",
                            Theme.fa(admin.optInt("approvals_pending")), Theme.AMBER),
                    Ui.statCard(a, "درآمد برج",
                            Theme.money(admin.optLong("revenue_rials")), Theme.GREEN), a);
        }
        JSONObject op = d.optJSONObject("operator");
        if (op != null) {
            addPair(grid, Ui.statCard(a, "تحویل‌های من", Theme.fa(op.optInt("deliveries_open", op.optInt("total"))),
                            Theme.CYAN),
                    Ui.statCard(a, "آمادهٔ برداشت", Theme.fa(op.optInt("pickup_ready_count")),
                            Theme.AMBER), a);
        }
    }

    private static void fillSections(HomeActivity home, LinearLayout wrap, JSONObject d) {
        Activity a = home;
        // امروز
        JSONObject today = d.optJSONObject("today");
        if (today != null && today.length() > 0) {
            wrap.addView(Ui.sectionHeader(a, "امروز در برج", null, null), match(a, Theme.dip(a, 14)));
            LinearLayout card = Theme.card(a);
            java.util.Iterator<String> it = today.keys();
            boolean any = false;
            while (it.hasNext()) {
                String k = it.next();
                Object v = today.opt(k);
                if (v == null) continue;
                any = true;
                String label;
                switch (k) {
                    case "orders_count": label = "سفارش امروز"; break;
                    case "orders_rials": label = "ارزش سفارش‌های امروز"; break;
                    case "new_members": label = "همسایه‌های تازه"; break;
                    default: label = k;
                }
                LinearLayout r = Theme.row(a);
                r.addView(Theme.muted(a, label),
                        new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
                r.addView(Theme.text(a, v instanceof Number ? Theme.fa(((Number) v).longValue())
                        : String.valueOf(v), 13, Theme.PINK_SOFT, true));
                card.addView(r, match(a, Theme.dip(a, 6)));
            }
            if (any) wrap.addView(card, match(a, Theme.dip(a, 8)));
        }

        // آخرین کمپین رفاهی
        JSONObject camp = d.optJSONObject("latest_campaign");
        if (camp != null && camp.length() > 0) {
            wrap.addView(Ui.sectionHeader(a, "کمپین رفاهی فعال", "مشاهدهٔ همه",
                    () -> Sheets.welfare(home)), match(a, Theme.dip(a, 14)));
            LinearLayout card = Theme.card(a);
            card.addView(Theme.text(a, camp.optString("title", "کمپین"), 14, Theme.WHITE, true));
            String desc = camp.optString("description", camp.optString("purpose", ""));
            if (!desc.isEmpty()) card.addView(Theme.muted(a, desc));
            wrap.addView(card, match(a, Theme.dip(a, 8)));
        }

        // اکشن‌های سریع
        wrap.addView(Ui.sectionHeader(a, "میان‌برها", null, null), match(a, Theme.dip(a, 14)));
        LinearLayout q1 = Theme.row(a);
        q1.addView(quick(a, "🛒 بازار", () -> home.select(1)), weight(a, true));
        q1.addView(quick(a, "🧺 سبد خرید", () -> home.select(2)), weight(a, false));
        wrap.addView(q1, match(a, Theme.dip(a, 6)));
        LinearLayout q2 = Theme.row(a);
        q2.addView(quick(a, "📦 سفارش‌ها", () -> home.select(3)), weight(a, true));
        q2.addView(quick(a, "💰 کیف پول", () -> Sheets.wallet(home)), weight(a, false));
        wrap.addView(q2, match(a, Theme.dip(a, 6)));
        LinearLayout q3 = Theme.row(a);
        q3.addView(quick(a, "🗳 نظرسنجی‌ها", () -> Sheets.surveys(home)), weight(a, true));
        q3.addView(quick(a, "🔔 اعلان‌ها", () -> Sheets.notifications(home)), weight(a, false));
        wrap.addView(q3, match(a, Theme.dip(a, 6)));

        // نسخه و سرور
        TextView foot = Theme.muted(a, "نسخهٔ نیتیو " + Theme.VERSION + " — سرور: " + Store.baseUrl());
        foot.setGravity(Gravity.CENTER);
        wrap.addView(foot, match(a, Theme.dip(a, 18)));
    }

    private static LinearLayout.LayoutParams weight(Activity a, boolean right) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        if (right) lp.rightMargin = Theme.dip(a, 6);
        else lp.leftMargin = Theme.dip(a, 6);
        return lp;
    }

    private static LinearLayout quick(Activity a, String label, Runnable action) {
        LinearLayout c = Theme.card(a);
        c.setPadding(Theme.dip(a, 14), Theme.dip(a, 12), Theme.dip(a, 14), Theme.dip(a, 12));
        c.setGravity(Gravity.CENTER);
        TextView t = Theme.text(a, label, 14, Theme.WHITE, true);
        c.addView(t);
        c.setOnClickListener(v -> action.run());
        return c;
    }

    public static String roleLabel(String role) {
        if (role == null) return "ساکن";
        switch (role) {
            case "market_admin": return "مدیر برج";
            case "seller": return "فروشندهٔ ساکن";
            case "operator": return "نمایندهٔ تحویل";
            case "finance": return "خزانه‌دار برج";
            case "buyer": return "ساکن خریدار";
            case "super_admin": return "ابرمدیر سامانه";
            default: return "ساکن";
        }
    }
}
