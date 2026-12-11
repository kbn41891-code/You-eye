package com.youeye.hive;

import android.app.Application;

import java.io.PrintWriter;
import java.io.StringWriter;

/** Keeps the last crash so the app can show it on the next start (the creator can screenshot it for Claude). */
public class HiveApp extends Application {
    @Override public void onCreate() {
        super.onCreate();
        final Thread.UncaughtExceptionHandler previous = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler((t, e) -> {
            try {
                StringWriter w = new StringWriter();
                e.printStackTrace(new PrintWriter(w));
                String s = w.toString();
                Hive.prefs(this).edit().putString("crash", "Android " + android.os.Build.VERSION.RELEASE + " (API "
                        + android.os.Build.VERSION.SDK_INT + "), " + android.os.Build.MODEL + "\n"
                        + s.substring(0, Math.min(s.length(), 3000))).commit();
            } catch (Throwable ignored) { }
            if (previous != null) previous.uncaughtException(t, e);
        });
    }
}
