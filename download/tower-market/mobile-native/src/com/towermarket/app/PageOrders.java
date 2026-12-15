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

/** تب سفارش‌ها — خریدار: سفارش‌ها/رسید/لغو/اختلاف/نظر؛ فروشنده: پذیرش تا تحویل؛ نماینده: برداشت/تحویل */
public final class PageOrders {
    private PageOrders() {}

    private static String mk() {
        return Store.marketId() == null ? "1" : Store.marketId();
    }

    public static View build(HomeActivity home) {
        Activity a = home;
        LinearLayout root = Theme.col(a);
        int p = Theme.dip(a, 14);
        root.setPadding(p, p, p, Theme.dip(a, 20));

        String role = Store.role();
        LinearLayout tabs = Theme.row(a);
        tabs.addView(tab(a, "سفارش‌های من", true, () -> home.select(3)));
        if (role.equals("seller")) {
            tabs.addView(tab(a, "فروشگاه من", false, () -> Panels.sellerOrders(home)));
        }
        if (role.equals("operator")) {
            tabs.addView(tab(a, "تحویل‌های من", false, () -> Panels.agentDeliveries(home)));
        }
        root.addView(tabs, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        LinearLayout list = Theme.col(a);
        root.addView(list, gap(a, 12));
        list.addView(Ui.state(a, "در حال دریافت سفارش‌ها…", false, null));

        Api.get("/api/v1/me/orders", (res, err) -> Api.ui(() -> {
            list.removeAllViews();
            if (err != null || res == null) {
                list.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, home::reload));
                return;
            }
            JSONArray items = res.optJSONArray("items");
            if (items == null || items.length() == 0) {
                list.addView(Ui.state(a, "هنوز سفارشی ثبت نکرده‌اید", false, null));
                return;
            }
            for (int i = 0; i < items.length(); i++) {
                JSONObject o = items.optJSONObject(i);
                if (o == null) continue;
                String status = o.optString("status", "pending");
                String title = "سفارش #" + Theme.fa(o.optLong("id"))
                        + " — " + Theme.money(o.optLong("total_rials"));
                String sub = Ui.statusLabel(status)
                        + (o.optString("created_at").isEmpty() ? "" :
                        " · " + Sheets.shortDate(o.optString("created_at")))
                        + " · " + Theme.fa(o.optJSONArray("seller_orders") == null ? 0
                        : o.optJSONArray("seller_orders").length()) + " فروشنده";
                list.addView(Ui.listRow(a, title, sub, Ui.statusLabel(status),
                        Ui.statusColor(status), () -> orderDetail(home, o)), gap(a, 8));
            }
        }));
        return Theme.scroller(a, root);
    }

    private static TextView tab(Activity a, String label, boolean active, Runnable open) {
        TextView t = Theme.chip(a, label, active ? Theme.PINK : Theme.CYAN);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = Theme.dip(a, 6);
        t.setLayoutParams(lp);
        t.setOnClickListener(v -> open.run());
        return t;
    }

    private static LinearLayout.LayoutParams gap(Activity a, int dp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Theme.dip(a, dp);
        return lp;
    }

    private static void orderDetail(HomeActivity home, JSONObject o) {
        Activity a = home;
        long id = o.optLong("id");
        LinearLayout box = Theme.col(a);

        LinearLayout head = Theme.row(a);
        head.addView(Theme.text(a, "سفارش #" + Theme.fa(id), 16, Theme.WHITE, true),
                new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        head.addView(Theme.chip(a, Ui.statusLabel(o.optString("status")),
                Ui.statusColor(o.optString("status"))));
        box.addView(head);

        box.addView(Theme.muted(a, "جمع: " + Theme.money(o.optLong("total_rials"))
                + " · ثبت: " + Sheets.shortDate(o.optString("created_at"))), gap(a, 6));
        String note = o.optString("buyer_note", "");
        if (!note.isEmpty()) box.addView(Theme.muted(a, "یادداشت: " + note), gap(a, 4));

        LinearLayout detail = Theme.col(a);
        box.addView(detail, gap(a, 10));

        Api.get("/api/v1/me/orders/" + id, (res, err) -> Api.ui(() -> {
            if (err != null || res == null) return;
            JSONArray sos = res.optJSONArray("seller_orders");
            if (sos == null) sos = res.optJSONObject("order") == null ? null
                    : res.optJSONObject("order").optJSONArray("seller_orders");
            if (sos == null) {
                JSONArray fallback = o.optJSONArray("seller_orders");
                if (fallback != null) sos = fallback;
            }
            if (sos == null) return;
            for (int i = 0; i < sos.length(); i++) {
                JSONObject so = sos.optJSONObject(i);
                if (so == null) continue;
                renderSellerOrder(home, detail, id, so);
            }
        }));

        // رسید + لغو + اختلاف
        LinearLayout acts = Theme.row(a);
        Button receipt = Theme.ghost(a, "رسید", Theme.CYAN);
        Button cancel = Theme.ghost(a, "لغو سفارش", Theme.RED);
        Button dispute = Theme.ghost(a, "ثبت اختلاف", Theme.AMBER);
        acts.addView(receipt, weight(a));
        acts.addView(dispute, weight(a));
        acts.addView(cancel, weight(a));
        box.addView(acts, gap(a, 12));

        receipt.setOnClickListener(v -> Api.get("/api/v1/me/orders/" + id + "/receipt", (r, e) ->
                Api.ui(() -> {
                    if (e != null || r == null) {
                        Theme.toast(a, "خطا: " + LoginActivity.msgOf(e));
                        return;
                    }
                    LinearLayout rb = Theme.col(a);
                    java.util.Iterator<String> it = r.keys();
                    while (it.hasNext()) {
                        String k = it.next();
                        if (k.startsWith("_")) continue;
                        rb.addView(Theme.muted(a, k + ": " + String.valueOf(r.opt(k))), gap(a, 3));
                    }
                    Ui.sheet(home, "رسید سفارش", rb);
                })));

        cancel.setOnClickListener(v -> Ui.confirm(a, "سفارش لغو شود؟", () -> {
            Api.post("/api/v1/me/orders/" + id + "/cancel", new JSONObject(), (r, e) -> Api.ui(() -> {
                Theme.toast(a, e == null ? "سفارش لغو شد" : "خطا: " + LoginActivity.msgOf(e));
                if (e == null) home.reload();
            }));
        }));

        dispute.setOnClickListener(v -> Ui.prompt(a, "ثبت اختلاف برای سفارش #" + Theme.fa(id),
                "شرح مشکل را بنویسید…", "", false, txt -> {
                    if (txt.isEmpty()) return;
                    JSONObject body = new JSONObject();
                    try {
                        body.put("reason", txt);
                        body.put("description", txt);
                    } catch (Exception ignored) {}
                    Api.post("/api/v1/me/orders/" + id + "/disputes", body, (r, e) -> Api.ui(() ->
                            Theme.toast(a, e == null ? "پروندهٔ اختلاف ثبت شد ✓"
                                    : "خطا: " + LoginActivity.msgOf(e))));
                }));

        Ui.sheet(home, "جزئیات سفارش", box);
    }

    private static void renderSellerOrder(HomeActivity home, LinearLayout detail, long orderId, JSONObject so) {
        Activity a = home;
        long soid = so.optLong("id");
        String status = so.optString("status", "pending");
        LinearLayout card = Theme.cardTint(a, Theme.CYAN, 0.07f);
        LinearLayout top = Theme.row(a);
        top.addView(Theme.text(a, "📦 فروشنده: " + so.optString("seller_name", "—"),
                13, Theme.WHITE, true), new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        top.addView(Theme.chip(a, Ui.statusLabel(status), Ui.statusColor(status)));
        card.addView(top);
        JSONArray items = so.optJSONArray("items");
        if (items != null) {
            for (int i = 0; i < items.length(); i++) {
                JSONObject it = items.optJSONObject(i);
                if (it == null) continue;
                JSONObject offer = it.optJSONObject("offer");
                String t = offer == null ? it.optString("title", "کالا")
                        : offer.optString("title", "کالا");
                card.addView(Theme.muted(a, "• " + t + " × " + Theme.fa(it.optInt("qty", 1))
                        + " — " + Theme.money(it.optLong("line_total_rials",
                        it.optLong("subtotal_rials")))), gap(a, 4));
            }
        }
        // دکمهٔ نظر برای فروشنده
        Button review = Theme.ghost(a, "ثبت نظر برای این فروشنده", Theme.PINK_SOFT);
        card.addView(review, gap(a, 8));
        review.setOnClickListener(v -> Ui.prompt(a, "نظر و امتیاز (۱ تا ۵)",
                "مثلاً: کیفیت خوب بود — امتیاز ۴", "", false, txt -> {
                    int rating = 5;
                    String comment = txt;
                    java.util.regex.Matcher m = java.util.regex.Pattern
                            .compile("([۱-۵1-5])").matcher(txt);
                    if (m.find()) {
                        char c = m.group(1).charAt(0);
                        rating = c >= '۱' && c <= '۵' ? (c - '۱') + 1 : Character.getNumericValue(c);
                        comment = txt.replaceAll("—?\\s*[۱-۵1-5]\\s*$", "").trim();
                    }
                    JSONObject body = new JSONObject();
                    try {
                        body.put("rating", rating);
                        body.put("comment", comment);
                    } catch (Exception ignored) {}
                    Api.post("/api/v1/me/seller-orders/" + soid + "/reviews", body, (r, e) ->
                            Api.ui(() -> Theme.toast(a, e == null ? "نظر ثبت شد ✓"
                                    : "خطا: " + LoginActivity.msgOf(e))));
                }));
        detail.addView(card, gap(a, 8));
    }

    private static LinearLayout.LayoutParams weight(Activity a) {
        return new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
    }
}
