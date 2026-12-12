package com.youeye.deck;

import android.annotation.SuppressLint;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.provider.Settings;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.TextView;

/** The floating bubble over every app: Record / Stop, X-Ray the app on screen, open the deck, hide. */
public class BubbleService extends Service {
    static final String HIDE = "com.youeye.deck.BUBBLE_HIDE";
    private static final String CHANNEL = "bubble";
    private WindowManager wm;
    private LinearLayout root, panel;
    private TextView bubble, rec, info;
    private WindowManager.LayoutParams lp;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final Runnable tick = new Runnable() { @Override public void run() { refresh(); main.postDelayed(this, 1000); } };

    static boolean allowed(Context c) { return Settings.canDrawOverlays(c); }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        if (intent != null && HIDE.equals(intent.getAction())) { stopSelf(); return START_NOT_STICKY; }
        startForeground(2, notice(), ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        if (!allowed(this)) {
            Deck.log(this, "bubble_failed", "allow \"Display over other apps\" for Command Deck first");
            stopSelf();
            return START_NOT_STICKY;
        }
        if (root == null) show();
        Deck.prefs(this).edit().putBoolean("bubble", true).apply();
        return START_STICKY;
    }

    private int dp(float v) { return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()); }

    private TextView key(String t, int color) {
        TextView b = new TextView(this);
        b.setText(t);
        b.setTextColor(Color.WHITE);
        b.setTextSize(14);
        b.setGravity(Gravity.CENTER);
        b.setPadding(dp(12), dp(10), dp(12), dp(10));
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(12));
        b.setBackground(g);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        p.topMargin = dp(6);
        b.setLayoutParams(p);
        return b;
    }

    @SuppressLint("ClickableViewAccessibility")
    private void show() {
        wm = getSystemService(WindowManager.class);
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);

        bubble = new TextView(this);
        bubble.setText("X");
        bubble.setTextColor(Color.WHITE);
        bubble.setTextSize(20);
        bubble.setGravity(Gravity.CENTER);
        bubble.setTypeface(bubble.getTypeface(), android.graphics.Typeface.BOLD);
        GradientDrawable circle = new GradientDrawable();
        circle.setShape(GradientDrawable.OVAL);
        circle.setColor(0xEE4169E1);
        circle.setStroke(dp(2), 0xFFEDF2FF);
        bubble.setBackground(circle);
        root.addView(bubble, new LinearLayout.LayoutParams(dp(56), dp(56)));

        panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(10), dp(8), dp(10), dp(10));
        GradientDrawable pb = new GradientDrawable();
        pb.setColor(0xF2151E35);
        pb.setCornerRadius(dp(14));
        pb.setStroke(dp(1), 0xFF344365);
        panel.setBackground(pb);
        info = new TextView(this);
        info.setTextColor(0xFFAAB6D3);
        info.setTextSize(12);
        info.setMaxLines(6);
        info.setText("Command Deck");
        panel.addView(info, new LinearLayout.LayoutParams(dp(230), LinearLayout.LayoutParams.WRAP_CONTENT));
        rec = key("● Record screen", 0xFF4169E1);
        TextView xr = key("X-Ray the app on screen", 0xFF4169E1);
        TextView open = key("Open the deck (full report)", 0xFF2A3657);
        TextView hide = key("Hide bubble", 0xFF2A3657);
        panel.addView(rec);
        panel.addView(xr);
        panel.addView(open);
        panel.addView(hide);
        panel.setVisibility(View.GONE);
        LinearLayout.LayoutParams pp = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        pp.topMargin = dp(6);
        root.addView(panel, pp);

        rec.setOnClickListener(v -> {
            if (Deck.recording(this)) startService(new Intent(this, RecorderService.class).setAction(RecorderService.STOP));
            else startActivity(new Intent(this, CaptureActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            panel.setVisibility(View.GONE);
        });
        xr.setOnClickListener(v -> xray());
        open.setOnClickListener(v -> {
            startActivity(new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            panel.setVisibility(View.GONE);
        });
        hide.setOnClickListener(v -> stopSelf());

        lp = new WindowManager.LayoutParams(WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = Deck.prefs(this).getInt("bx", dp(8));
        lp.y = Deck.prefs(this).getInt("by", dp(200));

        // drag the bubble anywhere; a short tap opens or closes the panel
        bubble.setOnTouchListener(new View.OnTouchListener() {
            int sx, sy; float tx, ty; boolean moved;
            @Override public boolean onTouch(View v, MotionEvent e) {
                switch (e.getAction()) {
                    case MotionEvent.ACTION_DOWN: sx = lp.x; sy = lp.y; tx = e.getRawX(); ty = e.getRawY(); moved = false; return true;
                    case MotionEvent.ACTION_MOVE:
                        int dx = (int) (e.getRawX() - tx), dy = (int) (e.getRawY() - ty);
                        if (Math.abs(dx) > dp(6) || Math.abs(dy) > dp(6)) moved = true;
                        lp.x = sx + dx; lp.y = sy + dy;
                        wm.updateViewLayout(root, lp);
                        return true;
                    case MotionEvent.ACTION_UP:
                        if (moved) Deck.prefs(BubbleService.this).edit().putInt("bx", lp.x).putInt("by", lp.y).apply();
                        else { panel.setVisibility(panel.getVisibility() == View.VISIBLE ? View.GONE : View.VISIBLE); refresh(); }
                        return true;
                }
                return false;
            }
        });
        wm.addView(root, lp);
        main.post(tick);
    }

    private void refresh() {
        if (rec == null) return;
        boolean r = Deck.recording(this);
        rec.setText(r ? "■ Stop recording" : "● Record screen");
        ((GradientDrawable) rec.getBackground()).setColor(r ? 0xFFC0392B : 0xFF4169E1);
        ((GradientDrawable) bubble.getBackground()).setColor(r ? 0xEEC0392B : 0xEE4169E1);
    }

    private void xray() {
        if (!Xray.usageAllowed(this)) {
            info.setText("To know which app is on screen, allow Usage access for Command Deck (opening Settings).");
            startActivity(new Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            return;
        }
        String pkg = Xray.appInFront(this);
        if (pkg == null) { info.setText("No app found on screen. Open an app, then tap X-Ray."); return; }
        if (Xray.isBrowser(this, pkg)) {
            info.setText("For a web page: in the browser tap Share → Command Deck. Below: the browser app itself.");
        } else {
            info.setText("X-Raying " + pkg + " …");
        }
        new Thread(() -> {
            Xray.app(this, pkg);
            String line = Xray.last != null ? AppXray.oneLine(Xray.last) : "failed";
            main.post(() -> info.setText("X-RAY: " + line + "\nTap \"Open the deck\" for the full report."));
        }).start();
    }

    private Notification notice() {
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL, "Bubble", NotificationManager.IMPORTANCE_MIN));
        PendingIntent hide = PendingIntent.getService(this, 3, new Intent(this, BubbleService.class).setAction(HIDE), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this, CHANNEL).setSmallIcon(R.drawable.ic_stat_rec)
                .setContentTitle("Command Deck bubble is on").setContentText("Tap Hide to remove it.")
                .addAction(new Notification.Action.Builder(null, "Hide", hide).build()).setOngoing(true).build();
    }

    @Override
    public void onDestroy() {
        main.removeCallbacks(tick);
        try { if (root != null) wm.removeView(root); } catch (Exception ignored) { }
        root = null;
        Deck.prefs(this).edit().putBoolean("bubble", false).apply();
        Deck.updateWidgets(this);
        super.onDestroy();
    }
}
