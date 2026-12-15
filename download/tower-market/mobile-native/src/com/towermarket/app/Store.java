package com.towermarket.app;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

/** نشست و تنظیمات — SharedPreferences بومی */
public final class Store {
    private static SharedPreferences p;
    private static Context app;

    private Store() {}

    public static void init(Context c) {
        app = c.getApplicationContext();
        if (p == null) p = app.getSharedPreferences("tower_native", Context.MODE_PRIVATE);
    }

    public static String baseUrl() {
        return p.getString("base_url", "http://188.212.96.235:8074");
    }

    public static void setBaseUrl(String v) {
        while (v.endsWith("/")) v = v.substring(0, v.length() - 1);
        p.edit().putString("base_url", v).apply();
    }

    public static String token() {
        return p.getString("token", null);
    }

    public static void setToken(String t) {
        p.edit().putString("token", t).apply();
    }

    public static String marketId() {
        return p.getString("market_id", null);
    }

    public static void setMarketId(String m) {
        p.edit().putString("market_id", m).apply();
    }

    public static String marketName() {
        return p.getString("market_name", "");
    }

    public static void setMarketName(String m) {
        p.edit().putString("market_name", m).apply();
    }

    public static String userJson() {
        return p.getString("user", null);
    }

    public static void setUser(JSONObject u) {
        p.edit().putString("user", u == null ? null : u.toString()).apply();
    }

    public static JSONObject user() {
        try {
            String s = userJson();
            return s == null ? null : new JSONObject(s);
        } catch (Exception e) {
            return null;
        }
    }

    public static String rolesJson() {
        return p.getString("roles", "[]");
    }

    public static void setRoles(JSONArray r) {
        p.edit().putString("roles", r == null ? "[]" : r.toString()).apply();
    }

    /** نقش در برج فعال — buyer/seller/operator/market_admin/finance/... */
    public static String role() {
        try {
            JSONArray arr = new JSONArray(rolesJson());
            String mk = marketId();
            for (int i = 0; i < arr.length(); i++) {
                JSONObject o = arr.optJSONObject(i);
                if (o == null) continue;
                if (mk != null && String.valueOf(o.optInt("market_id", -1)).equals(mk)) {
                    return o.optString("role", "buyer");
                }
            }
            for (int i = 0; i < arr.length(); i++) {
                JSONObject o = arr.optJSONObject(i);
                if (o != null && o.optString("role").equals("market_admin")) return "market_admin";
            }
        } catch (Exception ignored) {}
        return "buyer";
    }

    public static boolean isSuperAdmin() {
        JSONObject u = user();
        return u != null && u.optBoolean("is_super_admin");
    }

    public static String userName() {
        JSONObject u = user();
        return u == null ? "" : u.optString("full_name", u.optString("display_name", ""));
    }

    public static void logout() {
        p.edit().remove("token").remove("user").remove("roles").remove("market_id")
                .remove("market_name").apply();
    }

    public static java.io.File cacheDir() {
        return app == null ? null : app.getCacheDir();
    }
}
