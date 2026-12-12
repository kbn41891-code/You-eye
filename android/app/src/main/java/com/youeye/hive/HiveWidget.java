package com.youeye.hive;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;

public class HiveWidget extends AppWidgetProvider {
    @Override public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        try { Hive.updateWidgets(c); } catch (RuntimeException ignored) { }
        Hive.schedule(c);
    }
}
