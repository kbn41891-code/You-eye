package com.youeye.deck;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;

/** Home-screen widget: Record / Stop, save the X-Ray script, open the deck. */
public class DeckWidget extends AppWidgetProvider {
    static final String XRAY = "com.youeye.deck.XRAY";

    @Override
    public void onReceive(Context c, Intent i) {
        String a = i.getAction();
        if (XRAY.equals(a)) {
            PendingResult r = goAsync();
            new Thread(() -> { try { Deck.saveXray(c); } finally { r.finish(); } }).start();
            return;
        }
        if (RecorderService.STOP.equals(a)) {
            c.startService(new Intent(c, RecorderService.class).setAction(RecorderService.STOP));
            return;
        }
        super.onReceive(c, i);
    }

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        boolean rec = Deck.recording(c);
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget);
        v.setTextViewText(R.id.status, Deck.prefs(c).getString("status", "Ready"));
        v.setTextViewText(R.id.record, rec ? "■ Stop" : "● Record");
        v.setInt(R.id.record, "setBackgroundResource", rec ? R.drawable.key_red : R.drawable.key_bg);
        PendingIntent record = rec
                ? PendingIntent.getBroadcast(c, 2, new Intent(c, DeckWidget.class).setAction(RecorderService.STOP), PendingIntent.FLAG_IMMUTABLE)
                : PendingIntent.getActivity(c, 3, new Intent(c, CaptureActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
        v.setOnClickPendingIntent(R.id.record, record);
        v.setOnClickPendingIntent(R.id.xray, PendingIntent.getBroadcast(c, 4, new Intent(c, DeckWidget.class).setAction(XRAY), PendingIntent.FLAG_IMMUTABLE));
        PendingIntent open = PendingIntent.getActivity(c, 5, new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
        v.setOnClickPendingIntent(R.id.open, open);
        v.setOnClickPendingIntent(R.id.title, open);
        for (int id : ids) m.updateAppWidget(id, v);
    }
}
