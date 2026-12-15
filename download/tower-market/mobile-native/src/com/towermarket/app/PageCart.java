package com.towermarket.app;

import android.app.Activity;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

/** تب سبد — اقلام به تفکیک فروشنده، تغییر تعداد، حذف و تسویهٔ کامل */
public final class PageCart {
    private PageCart() {}

    private static String mk() {
        return Store.marketId() == null ? "1" : Store.marketId();
    }

    public static View build(HomeActivity home) {
        Activity a = home;
        LinearLayout root = Theme.col(a);
        int p = Theme.dip(a, 14);
        root.setPadding(p, p, p, Theme.dip(a, 20));
        root.addView(Ui.sectionHeader(a, "سبد خرید", "پاک‌سازی نمایش", home::reload));

        LinearLayout loading = Ui.state(a, "در حال دریافت سبد…", false, null);
        root.addView(loading, cartGap(a, 0));

        Api.get("/api/v1/markets/" + mk() + "/cart", (res, err) -> Api.ui(() -> {
            root.removeView(loading);
            if (err != null || res == null) {
                root.addView(Ui.state(a, "خطا: " + LoginActivity.msgOf(err), true, home::reload),
                        cartGap(a, 0));
                return;
            }
            JSONArray sellers = res.optJSONArray("sellers");
            long total = res.optLong("total_rials");
            int count = 0;
            if (sellers != null) {
                for (int i = 0; i < sellers.length(); i++) {
                    JSONObject s = sellers.optJSONObject(i);
                    if (s == null) continue;
                    long spid = s.optLong("seller_profile_id");
                    long fee = s.optLong("delivery_fee_rials");
                    root.addView(sellerCard(home, s, spid, fee), cartGap(a, 10));
                    JSONArray items = s.optJSONArray("items");
                    if (items != null) count += items.length();
                }
            }
            if (count == 0) {
                root.addView(Ui.state(a, "سبد خرید خالی است — از تب «بازار» کالا اضافه کنید",
                        false, null), cartGap(a, 0));
                return;
            }

            // جمع کل + تسویه
            LinearLayout sum = Theme.cardTint(a, Theme.PINK, 0.12f);
            LinearLayout tr = Theme.row(a);
            tr.addView(Theme.text(a, "جمع کل سبد", 15, Theme.WHITE, true),
                    new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
            tr.addView(Theme.text(a, Theme.money(total), 16, Theme.PINK_SOFT, true));
            sum.addView(tr);
            root.addView(sum, cartGap(a, 12));

            Button checkout = Theme.primary(a, "تسویه و ثبت سفارش");
            root.addView(checkout, cartGap(a, 10));
            checkout.setOnClickListener(v -> doCheckout(home));
        }));
        return Theme.scroller(a, root);
    }

    private static LinearLayout sellerCard(HomeActivity home, JSONObject s, long spid, long fee) {
        Activity a = home;
        LinearLayout card = Theme.card(a);
        card.addView(Theme.text(a, "🧺 " + s.optString("seller_name", "فروشنده"),
                14, Theme.PINK_SOFT, true));
        JSONArray items = s.optJSONArray("items");
        long sub = s.optLong("subtotal_rials");
        if (items != null) {
            for (int i = 0; i < items.length(); i++) {
                JSONObject it = items.optJSONObject(i);
                if (it == null) continue;
                long itemId = it.optLong("id");
                int qty = it.optInt("qty", 1);
                JSONObject offer = it.optJSONObject("offer");
                String title = offer == null ? it.optString("title", "کالا")
                        : offer.optString("title", "کالا");
                long lineTotal = offer == null ? 0 : offer.optLong("price_rials") * qty;

                LinearLayout row = Theme.row(a);
                LinearLayout mid = Theme.col(a);
                mid.addView(Theme.text(a, title, 13, Theme.WHITE, false));
                mid.addView(Theme.muted(a, Theme.money(lineTotal) + " · تعداد: " + Theme.fa(qty)));
                row.addView(mid, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));

                Button plus = Theme.ghost(a, "+", Theme.GREEN);
                Button minus = Theme.ghost(a, "−", Theme.AMBER);
                Button del = Theme.ghost(a, "حذف", Theme.RED);
                set(plus, 44); set(minus, 44); set(del, 52);
                row.addView(plus, rowGap(a));
                row.addView(minus, rowGap(a));
                row.addView(del, rowGap(a));
                card.addView(row, cartGap(a, 8));

                plus.setOnClickListener(v -> changeQty(home, itemId, qty + 1));
                minus.setOnClickListener(v -> changeQty(home, itemId, Math.max(1, qty - 1)));
                del.setOnClickListener(v -> Ui.confirm(a, "این کالا از سبد حذف شود؟",
                        () -> Api.del("/api/v1/markets/" + mk() + "/cart/items/" + itemId, (r, e) ->
                                Api.ui(() -> {
                                    if (e != null) Theme.toast(a, "خطا: " + LoginActivity.msgOf(e));
                                    else {
                                        Theme.toast(a, "حذف شد");
                                        home.reload();
                                    }
                                }))));
            }
        }
        card.addView(Theme.muted(a, "جمع فروشنده: " + Theme.money(sub)
                + (fee > 0 ? " + ارسال " + Theme.money(fee) : " + ارسال رایگان")), cartGap(a, 8));
        return card;
    }

    private static void set(Button b, int minWidthDp) {
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setPadding(Theme.dip(b.getContext(), 10), Theme.dip(b.getContext(), 4),
                Theme.dip(b.getContext(), 10), Theme.dip(b.getContext(), 4));
    }

    private static LinearLayout.LayoutParams rowGap(Activity a) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = Theme.dip(a, 4);
        return lp;
    }

    private static void changeQty(HomeActivity home, long itemId, int qty) {
        JSONObject body = new JSONObject();
        try {
            body.put("qty", qty);
        } catch (Exception ignored) {}
        Api.req("PATCH", "/api/v1/markets/" + mk() + "/cart/items/" + itemId, body, (res, err) ->
                Api.ui(() -> {
                    if (err != null) Theme.toast(home, "خطا: " + LoginActivity.msgOf(err));
                    else home.reload();
                }));
    }

    private static void doCheckout(HomeActivity home) {
        Activity a = home;
        JSONObject options = new JSONObject();
        Api.get("/api/v1/markets/" + mk() + "/checkout-options", (res, err) -> Api.ui(() -> {
            if (err != null || res == null) {
                Theme.toast(a, "خطا: " + LoginActivity.msgOf(err));
                return;
            }
            LinearLayout box = Theme.col(a);
            box.addView(Theme.muted(a, "روش دریافت هر فروشنده را انتخاب کنید:"));
            JSONArray sellers = res.optJSONArray("sellers");
            final JSONObject chosen = new JSONObject();
            final JSONArray deliveries = new JSONArray();
            if (sellers != null) {
                for (int i = 0; i < sellers.length(); i++) {
                    JSONObject s = sellers.optJSONObject(i);
                    if (s == null) continue;
                    long spid = s.optLong("seller_profile_id");
                    String name = s.optString("seller_name", "فروشنده");
                    box.addView(Theme.text(a, name, 13, Theme.WHITE, true), cartGap(a, 8));
                    JSONObject direct = s.optJSONObject("direct");
                    if (direct != null) {
                        Button b = Theme.ghost(a, "ارسال به درب واحد — "
                                + direct.optString("label", "") + " ("
                                + Theme.money(direct.optLong("delivery_fee_rials")) + ")", Theme.CYAN);
                        box.addView(b, cartGap(a, 6));
                        b.setOnClickListener(v -> putDelivery(deliveries, spid, "door"));
                        if (i == 0) putDelivery(deliveries, spid, "door");
                    }
                    JSONArray offers = s.optJSONArray("offers");
                    if (offers != null) {
                        for (int j = 0; j < offers.length(); j++) {
                            JSONObject o = offers.optJSONObject(j);
                            if (o == null) continue;
                            String method = o.optString("method", "");
                            if (method.equals("door")) continue;
                            String label = o.optString("label", method);
                            Button b = Theme.ghost(a, label, Theme.PINK_SOFT);
                            box.addView(b, cartGap(a, 6));
                            b.setOnClickListener(v -> putDelivery(deliveries, spid, method));
                        }
                    }
                }
            }
            EditText note = Theme.input(a, "یادداشت برای فروشنده (اختیاری)");
            box.addView(note, cartGap(a, 10));
            Button go = Theme.primary(a, "ثبت سفارش و پرداخت (درگاه آزمایشی)");
            box.addView(go, cartGap(a, 12));
            go.setOnClickListener(v -> {
                JSONObject body = new JSONObject();
                try {
                    body.put("deliveries", deliveries);
                    String n = note.getText().toString().trim();
                    if (!n.isEmpty()) body.put("buyer_note", n);
                    body.put("payment_method", "mock");
                } catch (Exception ignored) {}
                Theme.toast(a, "در حال ثبت سفارش…");
                Api.post("/api/v1/markets/" + mk() + "/checkout", body, (r2, e2) -> Api.ui(() -> {
                    if (e2 != null || r2 == null) {
                        Theme.toast(a, "ثبت سفارش ناموفق: " + LoginActivity.msgOf(e2));
                        return;
                    }
                    // پرداخت آزمایشی — verify
                    long pid = r2.optLong("payment_id", -1);
                    JSONObject pay = r2.optJSONObject("payment");
                    if (pid < 0 && pay != null) pid = pay.optLong("id");
                    if (pid > 0) {
                        JSONObject vb = new JSONObject();
                        Api.post("/api/v1/payments/" + pid + "/verify", vb, (r3, e3) -> Api.ui(() -> {
                            Theme.toast(a, e3 == null ? "پرداخت موفق — سفارش ثبت شد ✓"
                                    : "سفارش ثبت شد؛ پرداخت تأیید نشد: " + LoginActivity.msgOf(e3));
                            home.select(3);
                        }));
                    } else {
                        Theme.toast(a, "سفارش ثبت شد ✓");
                        home.select(3);
                    }
                }));
            });
            Ui.sheet(home, "تسویهٔ سبد", box);
        }));
    }

    private static void putDelivery(JSONArray deliveries, long spid, String method) {
        for (int i = 0; i < deliveries.length(); i++) {
            JSONObject d = deliveries.optJSONObject(i);
            if (d != null && d.optLong("seller_profile_id") == spid) {
                try {
                    d.put("method", method);
                } catch (Exception ignored) {}
                return;
            }
        }
        try {
            JSONObject d = new JSONObject();
            d.put("seller_profile_id", spid);
            d.put("method", method);
            JSONObject u = Store.user();
            if (u != null && u.opt("unit") != null) d.put("unit_number", String.valueOf(u.optInt("unit")));
            deliveries.put(d);
        } catch (Exception ignored) {}
    }

    private static LinearLayout.LayoutParams cartGap(Activity a, int dp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Theme.dip(a, dp);
        return lp;
    }
}
