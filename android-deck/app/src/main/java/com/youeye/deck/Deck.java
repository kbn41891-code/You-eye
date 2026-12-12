package com.youeye.deck;

import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.provider.MediaStore;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;

/** Shared helpers: the test log (kept on the phone only), saving files to Downloads, widget refresh. */
final class Deck {
    static final String PREFS = "deck";
    static final String XRAY_NAME = "hive_xray_colab_v1.py";

    private Deck() {}

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE); }

    static String iso(long ms) {
        SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US);
        f.setTimeZone(TimeZone.getTimeZone("UTC"));
        return f.format(new Date(ms));
    }

    static String now() {
        SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US);
        f.setTimeZone(TimeZone.getTimeZone("UTC"));
        return f.format(new Date());
    }

    /** Adds one event to the test log and refreshes the widget's status line. */
    static synchronized void log(Context c, String type, Object details) {
        try {
            JSONArray a = new JSONArray(prefs(c).getString("log", "[]"));
            JSONObject e = new JSONObject();
            e.put("time", now());
            e.put("type", type);
            e.put("details", details == null ? JSONObject.NULL : details);
            a.put(e);
            while (a.length() > 500) a.remove(0);
            prefs(c).edit().putString("log", a.toString()).putString("status", statusLine(type, details)).apply();
        } catch (Exception ignored) {
            // the log must never break the action it records
        }
        updateWidgets(c);
    }

    static String statusLine(String type, Object details) {
        String d = details == null ? "" : String.valueOf(details);
        switch (type) {
            case "screen_capture_started": return "Recording… tap Stop to save";
            case "screen_capture_stopped": return "Saved to Movies/Command Deck";
            case "screen_capture_denied": return "Recording not allowed (prompt declined)";
            case "screen_capture_failed": return "Recording failed: " + d;
            case "xray_script_saved": return "X-Ray script saved to Downloads";
            case "test_log_exported": return "Test log saved to Downloads";
            default: return type.replace('_', ' ');
        }
    }

    static String logJson(Context c) { return prefs(c).getString("log", "[]"); }

    static String readAsset(Context c, String name) throws Exception {
        try (InputStream in = c.getAssets().open(name)) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[8192];
            int n;
            while ((n = in.read(b)) > 0) out.write(b, 0, n);
            return out.toString("UTF-8");
        }
    }

    /** Saves a file into the phone's Downloads folder. No storage permission is needed for this on Android 10+. */
    static Uri saveToDownloads(Context c, String name, String mime, String text) throws Exception {
        ContentValues v = new ContentValues();
        v.put(MediaStore.Downloads.DISPLAY_NAME, name);
        v.put(MediaStore.Downloads.MIME_TYPE, mime);
        v.put(MediaStore.Downloads.RELATIVE_PATH, "Download/Command Deck");
        v.put(MediaStore.Downloads.IS_PENDING, 1);
        Uri uri = c.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
        if (uri == null) throw new IllegalStateException("Downloads refused the file");
        try (OutputStream o = c.getContentResolver().openOutputStream(uri)) {
            o.write(text.getBytes(StandardCharsets.UTF_8));
        }
        v.clear();
        v.put(MediaStore.Downloads.IS_PENDING, 0);
        c.getContentResolver().update(uri, v, null, null);
        return uri;
    }

    static void saveXray(Context c) {
        try {
            saveToDownloads(c, XRAY_NAME, "text/x-python", readAsset(c, XRAY_NAME));
            log(c, "xray_script_saved", "Download/Command Deck/" + XRAY_NAME);
        } catch (Exception e) {
            log(c, "xray_script_failed", e.getClass().getSimpleName() + ": " + e.getMessage());
        }
    }

    static void exportLog(Context c) {
        try {
            saveToDownloads(c, "hive_command_deck_test_log_" + now().replace(":", "") + ".json", "application/json",
                    new JSONArray(logJson(c)).toString(2));
            log(c, "test_log_exported", "Download/Command Deck");
        } catch (Exception e) {
            log(c, "test_log_export_failed", e.getClass().getSimpleName() + ": " + e.getMessage());
        }
    }

    static boolean recording(Context c) { return prefs(c).getBoolean("recording", false); }

    static void updateWidgets(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        int[] ids = m.getAppWidgetIds(new ComponentName(c, DeckWidget.class));
        if (ids.length == 0) return;
        Intent i = new Intent(c, DeckWidget.class).setAction(AppWidgetManager.ACTION_APPWIDGET_UPDATE)
                .putExtra(AppWidgetManager.EXTRA_APPWIDGET_IDS, ids);
        c.sendBroadcast(i);
    }
}
