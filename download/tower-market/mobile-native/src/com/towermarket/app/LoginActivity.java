package com.towermarket.app;

import android.app.Activity;
import android.graphics.Typeface;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONObject;

/** ورود دو مرحله‌ای با OTP + پیوستن به برج با کد + حساب‌های نمونه */
public class LoginActivity extends Activity {

    private EditText phone;
    private LinearLayout step2;
    private EditText code, adminPin;
    private TextView devBadge;
    private String currentPhone = "";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Store.init(this);
        getWindow().setStatusBarColor(Theme.NAVY_2);
        getWindow().setNavigationBarColor(Theme.NAVY_2);

        LinearLayout root = Theme.col(this);
        root.setBackground(new MainActivity.FrameSplash(this).getBackground() == null
                ? Theme.fill(Theme.NAVY, 0) : Theme.fill(Theme.NAVY, 0));
        // پس‌زمینهٔ کیهانی ثابت (بدون انیمیشن) + لایهٔ محتوا
        android.widget.FrameLayout wrap = new android.widget.FrameLayout(this);
        wrap.setBackgroundColor(Theme.NAVY);
        wrap.addView(new MainActivity.FrameSplash(this), new android.widget.FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        ScrollView sc = new ScrollView(this);
        sc.setFillViewport(true);
        LinearLayout col = Theme.col(this);
        int p = Theme.dip(this, 22);
        col.setPadding(p, Theme.dip(this, 48), p, Theme.dip(this, 28));
        col.setGravity(Gravity.CENTER_HORIZONTAL);

        ImageView icon = new ImageView(this);
        icon.setImageResource(R.mipmap.ic_launcher);
        col.addView(icon, new LinearLayout.LayoutParams(Theme.dip(this, 92), Theme.dip(this, 92),
                Gravity.CENTER_HORIZONTAL));
        LinearLayout.LayoutParams il = (LinearLayout.LayoutParams) icon.getLayoutParams();
        il.bottomMargin = Theme.dip(this, 14);
        icon.setLayoutParams(il);

        TextView t1 = Theme.text(this, "بازار برج", 30, Theme.WHITE, true);
        t1.setGravity(Gravity.CENTER);
        col.addView(t1);
        TextView t2 = Theme.muted(this, "بازار خصوصی ساکنان برج — نسخهٔ نیتیو v" + Theme.VERSION);
        t2.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tl.bottomMargin = Theme.dip(this, 20);
        col.addView(t2, tl);

        // کارت ورود
        LinearLayout card = Theme.card(this);
        card.addView(Theme.text(this, "ورود با شمارهٔ همراه", 15, Theme.WHITE, true));
        phone = Theme.input(this, "مثلاً ۰۹۱۲۰۰۰۰۰۰۰");
        phone.setInputType(InputType.TYPE_CLASS_PHONE);
        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        pl.topMargin = Theme.dip(this, 12);
        card.addView(phone, pl);

        android.widget.Button primary = Theme.primary(this, "دریافت کد ورود");
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        bl.topMargin = Theme.dip(this, 14);
        card.addView(primary, bl);
        primary.setOnClickListener(v -> requestOtp());

        // مرحلهٔ ۲ — کد + PIN مدیر
        step2 = Theme.col(this);
        step2.setVisibility(View.GONE);
        LinearLayout.LayoutParams s2 = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        s2.topMargin = Theme.dip(this, 16);
        card.addView(step2, s2);

        devBadge = Theme.chip(this, "", Theme.GREEN);
        devBadge.setVisibility(View.GONE);
        LinearLayout.LayoutParams db = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        db.bottomMargin = Theme.dip(this, 10);
        step2.addView(devBadge, db);

        code = Theme.input(this, "کد ۶ رقمی پیامک‌شده");
        code.setInputType(InputType.TYPE_CLASS_NUMBER);
        step2.addView(code, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        adminPin = Theme.input(this, "PIN مدیر (فقط ابرمدیر/مدیر — اختیاری)");
        adminPin.setInputType(InputType.TYPE_CLASS_NUMBER);
        LinearLayout.LayoutParams apl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        apl.topMargin = Theme.dip(this, 8);
        step2.addView(adminPin, apl);

        android.widget.Button verify = Theme.primary(this, "ورود به بازار برج");
        LinearLayout.LayoutParams vl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        vl.topMargin = Theme.dip(this, 12);
        step2.addView(verify, vl);
        verify.setOnClickListener(v -> verifyOtp());

        col.addView(card, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        // حساب‌های نمونه
        LinearLayout demos = Theme.col(this);
        LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        dl.topMargin = Theme.dip(this, 18);
        demos.addView(Theme.muted(this, "حساب‌های نمونه (حالت دمو):"));
        LinearLayout chips = Theme.row(this);
        addDemo(chips, "ساکن", "09120000003");
        addDemo(chips, "فروشنده", "09120000002");
        addDemo(chips, "مدیر", "09120000001");
        addDemo(chips, "نماینده", "09120000005");
        addDemo(chips, "ابرمدیر", "09120000000");
        demos.addView(chips, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        col.addView(demos, dl);

        // پیوستن با کد برج
        TextView join = Theme.text(this, "ساکن جدید هستید؟ پیوستن به برج با کد عضویت ↗", 13, Theme.CYAN, true);
        join.setPadding(0, Theme.dip(this, 16), 0, 0);
        join.setOnClickListener(v -> joinByCode());
        col.addView(join, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER_HORIZONTAL));

        sc.addView(col);
        wrap.addView(sc, new android.widget.FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(wrap);
    }

    private void addDemo(LinearLayout chips, String label, String num) {
        TextView c = Theme.chip(this, label, Theme.CYAN);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = Theme.dip(this, 6);
        c.setLayoutParams(lp);
        c.setOnClickListener(v -> {
            phone.setText(num);
            requestOtp();
        });
        chips.addView(c);
    }

    private void requestOtp() {
        String ph = phone.getText().toString().trim();
        if (ph.length() < 10) {
            Theme.toast(this, "شمارهٔ همراه را کامل وارد کنید");
            return;
        }
        currentPhone = ph;
        JSONObject body = new JSONObject();
        try {
            body.put("phone", ph);
            body.put("purpose", "login");
        } catch (Exception ignored) {}
        Theme.toast(this, "در حال ارسال کد…");
        Api.post("/api/v1/auth/otp/request", body, (res, err) -> {
            if (err != null || res == null) {
                Theme.toast(this, "ارسال کد ناموفق: " + msgOf(err));
                return;
            }
            Api.ui(() -> {
                step2.setVisibility(View.VISIBLE);
                String dev = res.optString("dev_code", "");
                if (!dev.isEmpty()) {
                    devBadge.setText("حالت توسعه — کد شما: " + Theme.fa(Long.parseLong(dev)));
                    devBadge.setVisibility(View.VISIBLE);
                    code.setText(dev);
                }
                code.requestFocus();
            });
        });
    }

    private void verifyOtp() {
        String cd = code.getText().toString().trim();
        if (cd.length() < 4) {
            Theme.toast(this, "کد را وارد کنید");
            return;
        }
        JSONObject body = new JSONObject();
        try {
            body.put("phone", currentPhone);
            body.put("purpose", "login");
            body.put("code", cd);
            String pin = adminPin.getText().toString().trim();
            if (!pin.isEmpty()) body.put("admin_pin", pin);
        } catch (Exception ignored) {}
        Theme.toast(this, "در حال ورود…");
        Api.post("/api/v1/auth/otp/verify", body, (res, err) -> {
            if (err != null || res == null || res.optString("access_token").isEmpty()) {
                Theme.toast(this, "ورود ناموفق: " + msgOf(err));
                return;
            }
            Store.setToken(res.optString("access_token"));
            try {
                Store.setUser(res.optJSONObject("user"));
                Store.setRoles(res.optJSONArray("roles"));
            } catch (Exception ignored) {}
            Api.get("/api/v1/me/memberships", (mm, mErr) -> {
                if (mErr == null && mm != null) {
                    org.json.JSONArray items = mm.optJSONArray("items");
                    if (items != null && items.length() > 0) {
                        JSONObject m = items.optJSONObject(0);
                        Store.setMarketId(String.valueOf(m.optInt("market_id")));
                        Store.setMarketName(m.optString("market_name"));
                    }
                }
                Api.ui(() -> {
                    startActivity(new android.content.Intent(this, HomeActivity.class));
                    finish();
                });
            });
        });
    }

    private void joinByCode() {
        Ui.prompt(this, "پیوستن به برج", "کد عضویت برج (مثلاً NGIN100)", "", false, value -> {
            if (value.isEmpty()) return;
            JSONObject body = new JSONObject();
            try {
                body.put("code", value);
            } catch (Exception ignored) {}
            Api.post("/api/v1/me/membership-requests/by-code", body, (res, err) -> {
                Theme.toast(this, err == null ? "درخواست عضویت ثبت شد؛ پس از تأیید مدیر وارد شوید."
                        : "خطا: " + msgOf(err));
            });
        });
    }

    static String msgOf(Exception e) {
        return e == null || e.getMessage() == null ? "نامعلوم" : e.getMessage();
    }
}
