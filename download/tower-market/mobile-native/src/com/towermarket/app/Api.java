package com.towermarket.app;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Handler;
import android.os.Looper;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** شبکهٔ بومی — HttpURLConnection + org.json، بدون هیچ وابستگی بیرونی */
public final class Api {
    private static final ExecutorService POOL = Executors.newFixedThreadPool(4);
    private static final Handler UI = new Handler(Looper.getMainLooper());
    private static final Map<String, Bitmap> IMG_CACHE = new HashMap<>();

    public interface Cb {
        void done(JSONObject res, Exception err);
    }

    public interface ArrCb {
        void done(JSONArray res, Exception err);
    }

    public interface RawCb {
        void done(String res, Exception err);
    }

    private Api() {}

    public static void ui(Runnable r) {
        UI.post(r);
    }

    public static void bg(Runnable r) {
        POOL.execute(r);
    }

    private static String base() {
        String b = Store.baseUrl();
        while (b.endsWith("/")) b = b.substring(0, b.length() - 1);
        return b;
    }

    public static String abs(String pathOrUrl) {
        if (pathOrUrl == null) return null;
        if (pathOrUrl.startsWith("http://") || pathOrUrl.startsWith("https://")) return pathOrUrl;
        return base() + (pathOrUrl.startsWith("/") ? "" : "/") + pathOrUrl;
    }

    /** GET/POST/PUT/PATCH/DELETE با JSON — مسیر نسبی مثل /api/v1/me */
    public static void req(String method, String path, JSONObject body, final Cb cb) {
        bg(new Runnable() {
            @Override
            public void run() {
                Exception[] err = new Exception[1];
                JSONObject res = rawJson(method, path, body == null ? null : body.toString(), err);
                final JSONObject rr = res;
                final Exception ee = err[0];
                ui(new Runnable() {
                    @Override
                    public void run() {
                        cb.done(rr, ee);
                    }
                });
            }
        });
    }

    public static void get(String path, Cb cb) {
        req("GET", path, null, cb);
    }

    public static void post(String path, JSONObject body, Cb cb) {
        req("POST", path, body, cb);
    }

    public static void patch(String path, JSONObject body, Cb cb) {
        req("PATCH", path, body, cb);
    }

    public static void put(String path, JSONObject body, Cb cb) {
        req("PUT", path, body, cb);
    }

    public static void del(String path, Cb cb) {
        req("DELETE", path, null, cb);
    }

    /** هم‌امضای req ولی خروجی JSONArray (برای پاسخ‌های لیستی) */
    public static void reqArr(String method, String path, JSONObject body, final ArrCb cb) {
        bg(new Runnable() {
            @Override
            public void run() {
                Exception[] err = new Exception[1];
                JSONObject res = rawJson(method, path, body == null ? null : body.toString(), err);
                final JSONArray arr = res == null ? null : res.optJSONArray("items");
                final Exception ee = err[0];
                ui(new Runnable() {
                    @Override
                    public void run() {
                        if (arr != null) cb.done(arr, null);
                        else cb.done(null, ee == null ? new Exception("no items") : ee);
                    }
                });
            }
        });
    }

    /** آپلود فایل به /uploads (multipart/form-data) */
    public static void upload(String filePath, final Cb cb) {
        bg(new Runnable() {
            @Override
            public void run() {
                Exception[] err = new Exception[1];
                JSONObject out = doUpload(filePath, err);
                final JSONObject rr = out;
                final Exception ee = err[0];
                ui(new Runnable() {
                    @Override
                    public void run() {
                        cb.done(rr, ee);
                    }
                });
            }
        });
    }

    public static JSONObject rawJson(String method, String path, String bodyStr, Exception[] err) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(abs(path)).openConnection();
            c.setRequestMethod(method);
            c.setConnectTimeout(12000);
            c.setReadTimeout(20000);
            c.setRequestProperty("Accept", "application/json");
            String tok = Store.token();
            if (tok != null && !tok.isEmpty()) c.setRequestProperty("Authorization", "Bearer " + tok);
            String mk = Store.marketId();
            if (mk != null && !mk.isEmpty() && path.contains("/markets/") == false) {
                c.setRequestProperty("X-Market-Id", mk);
            }
            if (bodyStr != null) {
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                c.getOutputStream().write(bodyStr.getBytes("UTF-8"));
            }
            int code = c.getResponseCode();
            InputStream in = code < 400 ? c.getInputStream() : c.getErrorStream();
            String text = readAll(in);
            JSONObject o = new JSONObject();
            o.put("_http", code);
            if (text != null && text.trim().startsWith("[")) {
                o.put("_array", new JSONArray(text));
            } else if (text != null && text.trim().startsWith("{")) {
                JSONObject p = new JSONObject(text);
                Iterator<String> it = p.keys();
                while (it.hasNext()) {
                    String k = it.next();
                    o.put(k, p.opt(k));
                }
            } else {
                o.put("_text", text == null ? "" : text);
            }
            if (code >= 400) {
                String msg = o.optJSONObject("error") != null
                        ? o.optJSONObject("error").optString("message")
                        : (o.has("detail") ? String.valueOf(o.opt("detail")) : "خطای سرور " + code);
                err[0] = new Exception(msg);
            }
            return o;
        } catch (Exception e) {
            err[0] = e;
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    private static JSONObject doUpload(String filePath, Exception[] err) {
        HttpURLConnection c = null;
        try {
            String boundary = "----tw" + System.currentTimeMillis();
            c = (HttpURLConnection) new URL(abs("/api/v1/uploads")).openConnection();
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + boundary);
            String tok = Store.token();
            if (tok != null && !tok.isEmpty()) c.setRequestProperty("Authorization", "Bearer " + tok);
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            bos.write(("--" + boundary + "\r\nContent-Disposition: form-data; name=\"file\"; filename=\""
                    + new File(filePath).getName() + "\"\r\nContent-Type: image/png\r\n\r\n").getBytes("UTF-8"));
            java.io.InputStream fis = new java.io.FileInputStream(filePath);
            byte[] buf = new byte[8192];
            int n;
            while ((n = fis.read(buf)) > 0) bos.write(buf, 0, n);
            fis.close();
            bos.write(("\r\n--" + boundary + "--\r\n").getBytes("UTF-8"));
            c.getOutputStream().write(bos.toByteArray());
            int code = c.getResponseCode();
            String text = readAll(code < 400 ? c.getInputStream() : c.getErrorStream());
            return new JSONObject(text == null || text.isEmpty() ? "{}" : text);
        } catch (Exception e) {
            err[0] = e;
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    private static String readAll(InputStream in) throws Exception {
        if (in == null) return "";
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = in.read(buf)) > 0) b.write(buf, 0, n);
        in.close();
        return new String(b.toByteArray(), "UTF-8");
    }

    /** بارگذاری تصویر با کش حافظه + کش دیسک */
    public static void image(final String url, final ImageViewSetter setter) {
        if (url == null || url.isEmpty()) {
            setter.set(null);
            return;
        }
        Bitmap hit = IMG_CACHE.get(url);
        if (hit != null) {
            setter.set(hit);
            return;
        }
        bg(new Runnable() {
            @Override
            public void run() {
                try {
                    File f = new File(Store.cacheDir(), "img" + Math.abs(url.hashCode()) + ".img");
                    Bitmap bm = null;
                    if (f.exists()) bm = BitmapFactory.decodeFile(f.getAbsolutePath());
                    if (bm == null) {
                        HttpURLConnection c = (HttpURLConnection) new URL(abs(url)).openConnection();
                        c.setConnectTimeout(10000);
                        InputStream in = c.getInputStream();
                        bm = BitmapFactory.decodeStream(in);
                        in.close();
                        if (bm != null) {
                            FileOutputStream fo = new FileOutputStream(f);
                            bm.compress(Bitmap.CompressFormat.PNG, 85, fo);
                            fo.close();
                        }
                    }
                    if (bm != null) IMG_CACHE.put(url, bm);
                    final Bitmap fbm = bm;
                    ui(new Runnable() {
                        @Override
                        public void run() {
                            setter.set(fbm);
                        }
                    });
                } catch (Exception e) {
                    ui(new Runnable() {
                        @Override
                        public void run() {
                            setter.set(null);
                        }
                    });
                }
            }
        });
    }

    public interface ImageViewSetter {
        void set(Bitmap bm);
    }
}
