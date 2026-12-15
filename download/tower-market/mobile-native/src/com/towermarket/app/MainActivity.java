package com.towermarket.app;

import android.animation.ValueAnimator;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.os.Bundle;
import android.view.View;

import org.json.JSONObject;

/** لانچر: آغاز کیهانی → ورود یا خانه */
public class MainActivity extends Activity {

    private FrameSplash cosmic;

    @SuppressLint("SetTextI18n")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Store.init(this);

        getWindow().setStatusBarColor(Theme.NAVY_2);
        getWindow().setNavigationBarColor(Theme.NAVY_2);

        android.widget.FrameLayout root = new android.widget.FrameLayout(this);
        root.setBackgroundColor(Theme.NAVY);
        cosmic = new FrameSplash(this);
        root.addView(cosmic, new android.widget.FrameLayout.LayoutParams(
                android.widget.FrameLayout.LayoutParams.MATCH_PARENT,
                android.widget.FrameLayout.LayoutParams.MATCH_PARENT));
        setContentView(root);

        decide();
    }

    private void decide() {
        Api.get("/api/v1/health", (res, err) -> {
            ValueAnimator a = ValueAnimator.ofFloat(0, 1);
            a.setDuration(650);
            a.start();
            a.addListener(new android.animation.AnimatorListenerAdapter() {
                @Override
                public void onAnimationEnd(android.animation.Animator animation) {
                    if (Store.token() != null && !Store.token().isEmpty()) {
                        Api.get("/api/v1/me", (me, meErr) -> {
                            if (meErr != null || me == null || me.optJSONObject("user") == null) {
                                Store.logout();
                                go(LoginActivity.class);
                            } else {
                                Store.setUser(me.optJSONObject("user"));
                                Store.setRoles(me.optJSONArray("roles"));
                                pickMarketThenHome();
                            }
                        });
                    } else {
                        go(LoginActivity.class);
                    }
                }
            });
        });
    }

    private void pickMarketThenHome() {
        // انتخاب برج فعال: عضویت فعال اول
        Api.get("/api/v1/me/memberships", (res, err) -> {
            if (err == null && res != null) {
                org.json.JSONArray items = res.optJSONArray("items");
                if (items != null && items.length() > 0) {
                    JSONObject m = items.optJSONObject(0);
                    Store.setMarketId(String.valueOf(m.optInt("market_id")));
                    Store.setMarketName(m.optString("market_name"));
                }
            }
            go(HomeActivity.class);
        });
    }

    private void go(final Class<?> cls) {
        Api.ui(() -> {
            android.content.Intent i = new android.content.Intent(MainActivity.this, cls);
            startActivity(i);
            overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
            finish();
        });
    }

    /** پس‌زمینهٔ کیهانی v1.17 — گرادیان شبانه + ستاره‌های چشمک‌زن + هالهٔ آرورا */
    public static class FrameSplash extends View {
        private final Paint bg = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint auroraPink = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint auroraCyan = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint star = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float[] sx, sy, sr, phase;
        private final int[] starColor;
        private float twinkle;

        public FrameSplash(Context c) {
            super(c);
            java.util.Random r = new java.util.Random(20260214);
            int n = 84;
            sx = new float[n]; sy = new float[n]; sr = new float[n];
            phase = new float[n]; starColor = new int[n];
            int[] palette = {Theme.WHITE, Color.parseColor("#F8C9E6"),
                    Color.parseColor("#BDF2FA"), Theme.PINK_SOFT};
            for (int i = 0; i < n; i++) {
                sx[i] = r.nextFloat();
                sy[i] = r.nextFloat() * 0.72f;
                sr[i] = 0.7f + r.nextFloat() * 1.4f;
                phase[i] = r.nextFloat();
                starColor[i] = palette[r.nextInt(palette.length)];
            }
            ValueAnimator a = ValueAnimator.ofFloat(0f, 1f);
            a.setDuration(2600);
            a.setRepeatCount(ValueAnimator.INFINITE);
            a.setRepeatMode(ValueAnimator.REVERSE);
            a.addUpdateListener(animation -> {
                twinkle = (Float) animation.getAnimatedValue();
                invalidate();
            });
            a.start();
        }

        @Override
        protected void onSizeChanged(int w, int h, int ow, int oh) {
            bg.setShader(new LinearGradient(0, 0, w * 0.35f, h,
                    new int[]{Theme.NAVY, Theme.NAVY_2, Theme.PLUM},
                    new float[]{0f, 0.55f, 1f}, Shader.TileMode.CLAMP));
            float pr = Math.max(w, h) * 0.85f;
            auroraPink.setShader(new RadialGradient(-w * 0.10f, -h * 0.06f, pr,
                    new int[]{Color.parseColor("#5CE44FA0"), Color.parseColor("#00E44FA0")},
                    new float[]{0f, 1f}, Shader.TileMode.CLAMP));
            float cr = Math.max(w, h) * 0.7f;
            auroraCyan.setShader(new RadialGradient(w * 1.05f, h * 0.95f, cr,
                    new int[]{Color.parseColor("#4937DCF2"), Color.parseColor("#0037DCF2")},
                    new float[]{0f, 1f}, Shader.TileMode.CLAMP));
        }

        @Override
        protected void onDraw(Canvas canvas) {
            canvas.drawRect(0, 0, getWidth(), getHeight(), bg);
            canvas.drawRect(0, 0, getWidth(), getHeight(), auroraPink);
            canvas.drawRect(0, 0, getWidth(), getHeight(), auroraCyan);
            float w = getWidth(), h = getHeight();
            for (int i = 0; i < sx.length; i++) {
                float tw = 0.25f + 0.75f * (0.5f + 0.5f
                        * (float) Math.sin((phase[i] + twinkle) * Math.PI * 2));
                star.setColor(starColor[i]);
                star.setAlpha((int) (235 * tw));
                canvas.drawCircle(sx[i] * w, sy[i] * h, sr[i] * (w / 360f), star);
            }
        }
    }
}
