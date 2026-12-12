package com.youeye.deck;

import android.app.AppOpsManager;
import android.app.usage.UsageEvents;
import android.app.usage.UsageStatsManager;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Process;
import android.provider.MediaStore;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.OutputStream;

/** Runs X-Rays, keeps the latest one, and saves reports and APKs to Downloads. */
final class Xray {
    private Xray() {}

    static volatile JSONObject last;   // the latest full report (kept in memory)

    /** True when the creator has allowed "Usage access", which tells the deck which app is in front. */
    static boolean usageAllowed(Context c) {
        AppOpsManager ops = c.getSystemService(AppOpsManager.class);
        int m = ops.unsafeCheckOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), c.getPackageName());
        return m == AppOpsManager.MODE_ALLOWED;
    }

    /** The app on screen just before the deck's bubble was tapped (never the deck itself or the home screen). */
    static String appInFront(Context c) {
        if (!usageAllowed(c)) return null;
        UsageStatsManager u = c.getSystemService(UsageStatsManager.class);
        long now = System.currentTimeMillis();
        UsageEvents ev = u.queryEvents(now - 6 * 3600_000L, now);
        UsageEvents.Event e = new UsageEvents.Event();
        String home = home(c), best = null;
        while (ev.hasNextEvent()) {
            ev.getNextEvent(e);
            if (e.getEventType() == UsageEvents.Event.ACTIVITY_RESUMED) {
                String p = e.getPackageName();
                if (!p.equals(c.getPackageName()) && !p.equals(home) && !p.equals("com.android.systemui")) best = p;
            }
        }
        return best;
    }

    private static String home(Context c) {
        try {
            return c.getPackageManager().resolveActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME), 0)
                    .activityInfo.packageName;
        } catch (Exception e) { return ""; }
    }

    static boolean isBrowser(Context c, String pkg) {
        try {
            for (android.content.pm.ResolveInfo ri : c.getPackageManager().queryIntentActivities(
                    new Intent(Intent.ACTION_VIEW, Uri.parse("https://example.com")), PackageManager.MATCH_ALL))
                if (ri.activityInfo.packageName.equals(pkg)) return true;
        } catch (Exception ignored) { }
        return false;
    }

    static void app(Context c, String pkg) {
        try {
            JSONObject r = AppXray.installed(c, pkg);
            AppXray.CACHE.put(pkg, r);
            last = r;
            Deck.log(c, "xray", AppXray.oneLine(r));
        } catch (Exception e) {
            Deck.log(c, "xray_failed", pkg + ": " + e.getClass().getSimpleName() + ": " + e.getMessage());
        }
    }

    static void apk(Context c, Uri uri, String name) {
        File tmp = new File(c.getCacheDir(), "xray.apk");
        try (InputStream in = c.getContentResolver().openInputStream(uri); OutputStream o = new java.io.FileOutputStream(tmp)) {
            byte[] b = new byte[65536];
            int n;
            while ((n = in.read(b)) > 0) o.write(b, 0, n);
            JSONObject r = AppXray.apkFile(c, tmp, name);
            last = r;
            Deck.log(c, "xray", AppXray.oneLine(r) + " (APK file)");
        } catch (Exception e) {
            Deck.log(c, "xray_failed", name + ": " + e.getClass().getSimpleName() + ": " + e.getMessage());
        }
    }

    static void web(Context c, String url) {
        try {
            JSONObject r = WebXray.fetch(url);
            last = r;
            JSONArray b = r.optJSONArray("built_with");
            Deck.log(c, "xray", "web page " + r.optString("final_url") + " · HTTP " + r.optInt("http_status") + " · "
                    + r.optJSONArray("scripts").length() + " scripts" + (b.length() > 0 ? " · built with: " + b.join(", ").replace("\"", "") : ""));
        } catch (Exception e) {
            Deck.log(c, "xray_failed", url + ": " + e.getClass().getSimpleName() + ": " + e.getMessage());
        }
    }

    static String lastText() {
        JSONObject r = last;
        if (r == null) return "";
        return "web page".equals(r.optString("source")) ? WebXray.text(r) : AppXray.text(r);
    }

    static void saveReport(Context c) {
        JSONObject r = last;
        if (r == null) { Deck.log(c, "xray_failed", "no X-Ray yet"); return; }
        try {
            String base = "xray_" + (r.has("package") ? r.optString("package") : "web") + "_" + Deck.now().replace(":", "");
            Deck.saveToDownloads(c, base + ".txt", "text/plain", lastText());
            Deck.saveToDownloads(c, base + ".json", "application/json", r.toString(1));
            if (r.has("html")) Deck.saveToDownloads(c, base + ".html.txt", "text/plain", r.optString("html"));
            Deck.log(c, "xray_report_saved", "Download/Command Deck/" + base + ".txt");
        } catch (Exception e) {
            Deck.log(c, "xray_failed", "save: " + e.getMessage());
        }
    }

    /** Copies an installed app's APK file(s) to Downloads, for the Colab script's full decompile. */
    static void saveApk(Context c, String pkg) {
        try {
            ApplicationInfo ai = c.getPackageManager().getApplicationInfo(pkg, 0);
            copy(c, new File(ai.sourceDir), pkg + ".apk");
            int splits = ai.splitSourceDirs == null ? 0 : ai.splitSourceDirs.length;
            for (int i = 0; i < splits; i++) copy(c, new File(ai.splitSourceDirs[i]), pkg + "-split" + (i + 1) + ".apk");
            Deck.log(c, "apk_saved", "Download/Command Deck/" + pkg + ".apk" + (splits > 0 ? " (+" + splits + " split parts)" : ""));
        } catch (Exception e) {
            Deck.log(c, "xray_failed", "save APK: " + e.getClass().getSimpleName() + ": " + e.getMessage());
        }
    }

    private static void copy(Context c, File src, String name) throws Exception {
        ContentValues v = new ContentValues();
        v.put(MediaStore.Downloads.DISPLAY_NAME, name);
        v.put(MediaStore.Downloads.MIME_TYPE, "application/octet-stream");
        v.put(MediaStore.Downloads.RELATIVE_PATH, "Download/Command Deck");
        v.put(MediaStore.Downloads.IS_PENDING, 1);
        Uri uri = c.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
        try (InputStream in = new FileInputStream(src); OutputStream o = c.getContentResolver().openOutputStream(uri)) {
            byte[] b = new byte[65536];
            int n;
            while ((n = in.read(b)) > 0) o.write(b, 0, n);
        }
        v.clear();
        v.put(MediaStore.Downloads.IS_PENDING, 0);
        c.getContentResolver().update(uri, v, null, null);
    }

    /** Launchable apps for the picker in the deck. */
    static JSONArray apps(Context c) {
        PackageManager pm = c.getPackageManager();
        JSONArray a = new JSONArray();
        java.util.List<android.content.pm.ResolveInfo> l = pm.queryIntentActivities(
                new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0);
        java.util.TreeMap<String, String> sorted = new java.util.TreeMap<>(String.CASE_INSENSITIVE_ORDER);
        for (android.content.pm.ResolveInfo ri : l) sorted.put(String.valueOf(ri.loadLabel(pm)) + "\u0000" + ri.activityInfo.packageName, ri.activityInfo.packageName);
        for (java.util.Map.Entry<String, String> e : sorted.entrySet()) {
            try {
                a.put(new JSONObject().put("name", e.getKey().split("\u0000")[0]).put("package", e.getValue()));
            } catch (Exception ignored) { }
        }
        return a;
    }
}
