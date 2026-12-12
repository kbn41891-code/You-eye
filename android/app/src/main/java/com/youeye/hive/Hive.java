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
    static final String[] COLOURS = {"yellow", "green", "blue", "orange"};
    private static final Pattern[] OTHER = {Pattern.compile("(\\d+) problem"), Pattern.compile("(\\d+) done"),
            Pattern.compile("(\\d+) update"), Pattern.compile("(\\d+) running low")};
    private static final Pattern APP = Pattern.compile("app 1\\.(\\d+)");
    /** The newest app, always under the same name on the release page (the browser downloads it straight away). */
    static final String DOWNLOAD = "https://github.com/kbn41891-code/You-eye/releases/download/hive-widget/hive-widget.apk";

    /** This app's own build number (1.N -> N). */
    static int build(Context c) {
        try { String v = c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionName;
              return Integer.parseInt(v.substring(v.indexOf('.') + 1)); }
        catch (Exception e) { return 0; }
    }

    /** Remember the newest version heard of (from the hive's notice or the app); the widget shows a bubble if it is newer. */
    static void newest(Context c, int n) {
        if (n > prefs(c).getInt("newest", 0)) prefs(c).edit().putInt("newest", n).apply();
    }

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
                for (int k = 0; k < OTHER.length; k++) {
                    Matcher o = OTHER[k].matcher(last);
                    e.putInt(COLOURS[k], o.find() ? Integer.parseInt(o.group(1)) : 0);
                }
                Matcher a = APP.matcher(last);
                if (a.find()) newest(c, Integer.parseInt(a.group(1)));
                if (count > before) notifyNew(c, last);
            }
            e.putString("error", null).apply();
        } catch (Exception ex) {
            p.edit().putString("error", "offline").apply();
        }
        checkDiscoveries(c, topic);
        updateWidgets(c);
        return true;
    }

    /** Discovery alerts (hive/discovery.py) have their own topic, so they never disturb the widget's counts. */
    static void checkDiscoveries(Context c, String topic) {
        SharedPreferences p = prefs(c);
        try {
            HttpURLConnection h = (HttpURLConnection) new URL("https://ntfy.sh/" + topic + "-disc/json?poll=1&since=12h").openConnection();
            h.setConnectTimeout(20000); h.setReadTimeout(30000);
            h.setRequestProperty("User-Agent", "youeye-hive-widget/1.0");
            long seen = p.getLong("disc_seen", 0), newest = seen;
            try (BufferedReader r = new BufferedReader(new InputStreamReader(h.getInputStream(), "UTF-8"))) {
                for (String line; (line = r.readLine()) != null; ) {
                    JSONObject ev = new JSONObject(line);
                    if (!"message".equals(ev.optString("event")) || ev.optLong("time") <= seen) continue;
                    newest = Math.max(newest, ev.optLong("time"));
                    notifyDiscovery(c, ev.optString("message"), ev.optString("click", null), ev.optInt("priority", 4),
                            (int) (ev.optLong("time") % 100000));
                }
            }
            p.edit().putLong("disc_seen", newest).apply();
        } catch (Exception ignored) {
            // the main check already reports "offline"
        }
    }

    /** Its own channel and its own telescope icon, so a discovery is recognisable at a glance. */
    static void notifyDiscovery(Context c, String text, String link, int priority, int id) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("discoveries", "Discoveries 🔭", NotificationManager.IMPORTANCE_HIGH));
        PendingIntent open = link != null && link.startsWith("https://")
                ? PendingIntent.getActivity(c, 100 + id % 1000, new Intent(Intent.ACTION_VIEW, android.net.Uri.parse(link))
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE)
                : openHive(c, "", 4);
        Notification n = new Notification.Builder(c, "discoveries")
                .setSmallIcon(R.drawable.ic_stat_discovery)
                .setColor(0xFFF5B301)
                .setContentTitle(priority >= 5 ? "🔭‼️ Potentially major discovery" : "🔭 Hive discovery")
                .setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text))
                .setContentIntent(open)
                .setAutoCancel(true)
                .build();
        nm.notify(1000 + id % 1000, n);
    }

    /** Opens the full-screen hive app; action "inbox" opens Decisions, "type" puts the cursor in the bar. */
    static PendingIntent openHive(Context c, String action, int code) {
        Intent i = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        if (action != null && !action.isEmpty()) i.putExtra("action", action);
        return PendingIntent.getActivity(c, code, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    /** A long answer finished while the app was in the background (council debate, chosen by the creator). On the phone only. */
    static void notifyAnswer(Context c, String question) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("answers", "Answers ready", NotificationManager.IMPORTANCE_DEFAULT));
        Notification n = new Notification.Builder(c, "answers")
                .setSmallIcon(R.drawable.ic_stat_hive)
                .setContentTitle("The hive has answered")
                .setContentText(question == null || question.isEmpty() ? "Tap to read it" : question)
                .setContentIntent(openHive(c, "", 3))
                .setAutoCancel(true)
                .build();
        nm.notify(2, n);
    }

    static void notifyNew(Context c, String text) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL, "Decisions waiting", NotificationManager.IMPORTANCE_HIGH));
        Notification n = new Notification.Builder(c, CHANNEL)
                .setSmallIcon(R.drawable.ic_stat_hive)
                .setContentTitle("Hive")
                .setContentText(text)
                .setContentIntent(openHive(c, "alerts:red", 1))
                .addAction(new Notification.Action.Builder(null, "Review", openHive(c, "alerts:red", 2)).build())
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
        if (topic(c) == null) status = "Open the Hive app once to connect";
        else {
            long checked = p.getLong("checked", 0);
            status = p.getString("error", null) != null ? "Offline · tap a colour to open the hive"
                    : checked == 0 ? "Connected" : "Checked " + DateFormat.getTimeInstance(DateFormat.SHORT).format(new Date(checked));
        }
        v.setTextViewText(R.id.status, status);
        // Coloured pop-ups: the number is how many; a tap opens the app on that colour's numbered summary.
        // Orange is the fifth set: resources the hive is running low on, most lacking first.
        int[] dots = {R.id.dot_red, R.id.dot_yellow, R.id.dot_green, R.id.dot_blue, R.id.dot_orange};
        String[] names = {"red", "yellow", "green", "blue", "orange"};
        for (int k = 0; k < dots.length; k++) {
            int n = k == 0 ? p.getInt("count", 0) : p.getInt(names[k], 0);
            v.setTextViewText(dots[k], n > 9 ? "9+" : String.valueOf(n));
            v.setOnClickPendingIntent(dots[k], openHive(c, "alerts:" + names[k], 10 + k));
        }
        v.setOnClickPendingIntent(R.id.bar, openHive(c, "type", 5));
        v.setOnClickPendingIntent(R.id.k_talk, openHive(c, "talk", 20));
        v.setOnClickPendingIntent(R.id.k_camera, openHive(c, "camera", 21));
        v.setOnClickPendingIntent(R.id.k_photo, openHive(c, "photo", 22));
        v.setOnClickPendingIntent(R.id.k_voice, openHive(c, "voice", 23));
        v.setOnClickPendingIntent(R.id.status, openHive(c, "", 6));
        // Update bubble (creator, 2026-12-11): shown only when a newer app is out; a tap downloads it.
        int newest = p.getInt("newest", 0);
        v.setViewVisibility(R.id.dot_update, newest > build(c) ? android.view.View.VISIBLE : android.view.View.GONE);
        v.setTextViewText(R.id.dot_update, "⬆");
        v.setOnClickPendingIntent(R.id.dot_update, PendingIntent.getActivity(c, 40,
                new Intent(Intent.ACTION_VIEW, android.net.Uri.parse(DOWNLOAD)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
        int[] jobs = {R.id.j_game, R.id.j_app, R.id.j_song, R.id.j_write, R.id.j_picture, R.id.j_research};
        String[] jobNames = {"game", "app", "song", "write", "picture", "research"};
        for (int k = 0; k < jobs.length; k++) v.setOnClickPendingIntent(jobs[k], openHive(c, "job:" + jobNames[k], 30 + k));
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
