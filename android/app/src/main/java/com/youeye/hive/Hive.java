package com.youeye.hive;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobScheduler;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.widget.RemoteViews;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.DateFormat;
import java.util.Date;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Shared logic. The widget learns how many decisions are waiting from the hive's notification topic on
 * ntfy.sh (a short plain line such as "2 decisions waiting for you"); the work itself stays encrypted and
 * is only shown inside the hive app. The topic name comes from pairing (the hive app shows it).
 */
final class Hive {
    static final String APP_URL = "https://huggingface.co/spaces/Kory9366/youeye-hive";
    static final String CHANNEL = "decisions";
    private static final Pattern COUNT = Pattern.compile("^(\\d+) decision");

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("hive", Context.MODE_PRIVATE); }

    static String topic(Context c) { return prefs(c).getString("topic", null); }

    /** Fetch the newest notice (runs off the main thread). Returns true if the widget changed. */
    static boolean check(Context c) {
        String topic = topic(c);
        if (topic == null) return false;
        SharedPreferences p = prefs(c);
        try {
            HttpURLConnection h = (HttpURLConnection) new URL("https://ntfy.sh/" + topic + "/json?poll=1&since=12h").openConnection();
            h.setConnectTimeout(20000); h.setReadTimeout(30000);
            h.setRequestProperty("User-Agent", "youeye-hive-widget/1.0");
            String last = null; long when = 0;
            try (BufferedReader r = new BufferedReader(new InputStreamReader(h.getInputStream(), "UTF-8"))) {
                for (String line; (line = r.readLine()) != null; ) {
                    JSONObject ev = new JSONObject(line);
                    if ("message".equals(ev.optString("event"))) { last = ev.optString("message"); when = ev.optLong("time"); }
                }
            }
            int before = p.getInt("count", 0);
            SharedPreferences.Editor e = p.edit().putLong("checked", System.currentTimeMillis());
            if (last != null && when > p.getLong("seen", 0)) {
                Matcher m = COUNT.matcher(last);
                int count = m.find() ? Integer.parseInt(m.group(1)) : 0;
                e.putInt("count", count).putLong("seen", when);
                if (count > before) notifyNew(c, last);
            }
            e.putString("error", null).apply();
        } catch (Exception ex) {
            p.edit().putString("error", "offline").apply();
        }
        updateWidgets(c);
        return true;
    }

    /** Opens the full-screen hive app; action "inbox" opens Decisions, "type" puts the cursor in the bar. */
    static PendingIntent openHive(Context c, String action, int code) {
        Intent i = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        if (action != null && !action.isEmpty()) i.putExtra("action", action);
        return PendingIntent.getActivity(c, code, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    static void notifyNew(Context c, String text) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL, "Decisions waiting", NotificationManager.IMPORTANCE_HIGH));
        Notification n = new Notification.Builder(c, CHANNEL)
                .setSmallIcon(R.drawable.ic_stat_hive)
                .setContentTitle("Hive")
                .setContentText(text)
                .setContentIntent(openHive(c, "inbox", 1))
                .addAction(new Notification.Action.Builder(null, "Review", openHive(c, "inbox", 2)).build())
                .setAutoCancel(true)
                .build();
        nm.notify(1, n);
    }

    static void updateWidgets(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        int[] ids = m.getAppWidgetIds(new ComponentName(c, HiveWidget.class));
        if (ids.length == 0) return;
        SharedPreferences p = prefs(c);
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget);
        String status;
        if (topic(c) == null) {
            status = "Open the Hive app once to connect";
            v.setOnClickPendingIntent(R.id.status, openHive(c, "", 3));
        } else {
            int n = p.getInt("count", 0);
            long checked = p.getLong("checked", 0);
            String when = checked == 0 ? "" : " · " + DateFormat.getTimeInstance(DateFormat.SHORT).format(new Date(checked));
            status = (n > 0 ? "🔔 " + n + " decision" + (n == 1 ? "" : "s") + " waiting" : "✓ Nothing waiting")
                    + (p.getString("error", null) != null ? " · offline" : when);
            v.setOnClickPendingIntent(R.id.status, openHive(c, "inbox", 4));
        }
        v.setTextViewText(R.id.status, status);
        v.setOnClickPendingIntent(R.id.bar, openHive(c, "type", 5));
        v.setOnClickPendingIntent(R.id.title, openHive(c, "", 6));
        m.updateAppWidget(ids, v);
    }

    /** Check every 30 minutes while the phone has a connection (Android may stretch this to save battery). */
    static void schedule(Context c) {
        JobScheduler js = c.getSystemService(JobScheduler.class);
        try {
            js.schedule(new JobInfo.Builder(1, new ComponentName(c, CheckJob.class))
                    .setPeriodic(30 * 60 * 1000L)
                    .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                    .setPersisted(true).build());
            js.schedule(new JobInfo.Builder(2, new ComponentName(c, CheckJob.class))   // and once now
                    .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).build());
        } catch (RuntimeException e) {
            // Never let the background check take the app down (it did on Android 16): note it and carry on.
            prefs(c).edit().putString("error", "check not scheduled").apply();
        }
    }

    private Hive() {}
}
