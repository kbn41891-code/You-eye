package com.youeye.deck;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.hardware.display.DisplayManager;
import android.hardware.display.VirtualDisplay;
import android.media.MediaRecorder;
import android.media.projection.MediaProjection;
import android.media.projection.MediaProjectionManager;
import android.net.Uri;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.provider.MediaStore;
import android.util.DisplayMetrics;

import org.json.JSONObject;

/** Records the screen (video only, never sound) into Movies/Command Deck while its notification shows. */
public class RecorderService extends Service {
    static final String STOP = "com.youeye.deck.STOP";
    private static final String CHANNEL = "recording";

    private MediaProjection projection;
    private VirtualDisplay display;
    private MediaRecorder recorder;
    private ParcelFileDescriptor pfd;
    private Uri uri;
    private long started;
    private boolean stopping;
    private final Handler watch = new Handler(Looper.getMainLooper());
    private String lastApp;
    /** While recording: each time a different app comes on screen, its X-Ray line is added to the live log. */
    private final Runnable follow = new Runnable() {
        @Override public void run() {
            if (started == 0) return;
            new Thread(() -> {
                String p = Xray.appInFront(RecorderService.this);
                if (p != null && !p.equals(lastApp)) {
                    lastApp = p;
                    org.json.JSONObject r = AppXray.CACHE.get(p);
                    if (r == null) Xray.app(RecorderService.this, p);
                    else { Xray.last = r; Deck.log(RecorderService.this, "xray", "on screen: " + AppXray.oneLine(r)); }
                }
            }).start();
            watch.postDelayed(this, 3000);
        }
    };

    @Override public IBinder onBind(Intent i) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        if (intent == null || STOP.equals(intent.getAction())) { finishRecording(); return START_NOT_STICKY; }
        if (projection != null) return START_NOT_STICKY;
        // Android 14+ requires the foreground notification before the capture token is used.
        startForeground(1, notice(), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION);
        try {
            begin(intent.getIntExtra("code", 0), intent.getParcelableExtra("data", Intent.class));
        } catch (Exception e) {
            Deck.log(this, "screen_capture_failed", e.getClass().getSimpleName() + ": " + e.getMessage());
            cleanup(false);
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    private void begin(int code, Intent data) throws Exception {
        MediaProjectionManager m = getSystemService(MediaProjectionManager.class);
        projection = m.getMediaProjection(code, data);
        if (projection == null) throw new IllegalStateException("no capture permission");
        projection.registerCallback(new MediaProjection.Callback() {
            @Override public void onStop() { finishRecording(); }   // stopped from Android's own status-bar chip
        }, new Handler(Looper.getMainLooper()));

        DisplayMetrics dm = getResources().getDisplayMetrics();
        int w = dm.widthPixels, h = dm.heightPixels;
        double scale = Math.min(1.0, 1920.0 / Math.max(w, h));   // most phone encoders handle up to 1920
        w = Math.max(16, ((int) (w * scale)) / 16 * 16);
        h = Math.max(16, ((int) (h * scale)) / 16 * 16);

        ContentValues v = new ContentValues();
        v.put(MediaStore.Video.Media.DISPLAY_NAME, "screen_" + Deck.now().replace(":", "") + ".mp4");
        v.put(MediaStore.Video.Media.MIME_TYPE, "video/mp4");
        v.put(MediaStore.Video.Media.RELATIVE_PATH, "Movies/Command Deck");
        v.put(MediaStore.Video.Media.IS_PENDING, 1);
        uri = getContentResolver().insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, v);
        if (uri == null) throw new IllegalStateException("Movies folder refused the file");
        pfd = getContentResolver().openFileDescriptor(uri, "w");

        recorder = new MediaRecorder(this);
        recorder.setVideoSource(MediaRecorder.VideoSource.SURFACE);   // no audio source: recordings are silent
        recorder.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4);
        recorder.setOutputFile(pfd.getFileDescriptor());
        recorder.setVideoEncoder(MediaRecorder.VideoEncoder.H264);
        recorder.setVideoSize(w, h);
        recorder.setVideoFrameRate(30);
        recorder.setVideoEncodingBitRate(6_000_000);
        recorder.prepare();
        display = projection.createVirtualDisplay("command-deck", w, h, dm.densityDpi,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, recorder.getSurface(), null, null);
        recorder.start();
        started = System.currentTimeMillis();
        Deck.prefs(this).edit().putBoolean("recording", true).apply();
        JSONObject d = new JSONObject();
        d.put("width", w);
        d.put("height", h);
        d.put("audio", false);
        Deck.log(this, "screen_capture_started", d);
        if (Xray.usageAllowed(this)) watch.postDelayed(follow, 2000);
        else Deck.log(this, "xray_live_off", "allow Usage access to have each app X-Rayed while recording");
    }

    private synchronized void finishRecording() {
        if (stopping) return;
        stopping = true;
        watch.removeCallbacks(follow);
        boolean ok = recorder != null && started > 0;
        long secs = (System.currentTimeMillis() - started) / 1000;
        cleanup(ok);
        if (ok) {
            try {
                JSONObject d = new JSONObject();
                d.put("seconds", secs);
                d.put("saved", "Movies/Command Deck");
                Deck.log(this, "screen_capture_stopped", d);
            } catch (Exception ignored) { }
        }
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
    }

    private void cleanup(boolean keep) {
        boolean saved = false;
        try { if (recorder != null && started > 0) { recorder.stop(); saved = true; } } catch (Exception e) {
            Deck.log(this, "screen_capture_failed", "too short to save (" + e.getClass().getSimpleName() + ")");
        }
        try { if (recorder != null) recorder.release(); } catch (Exception ignored) { }
        try { if (display != null) display.release(); } catch (Exception ignored) { }
        try { if (projection != null) projection.stop(); } catch (Exception ignored) { }
        try { if (pfd != null) pfd.close(); } catch (Exception ignored) { }
        if (uri != null) {
            try {
                if (keep && saved) {
                    ContentValues v = new ContentValues();
                    v.put(MediaStore.Video.Media.IS_PENDING, 0);
                    getContentResolver().update(uri, v, null, null);
                } else {
                    getContentResolver().delete(uri, null, null);   // never leave a broken half-file behind
                }
            } catch (Exception ignored) { }
        }
        recorder = null; display = null; projection = null; pfd = null; uri = null; started = 0;
        Deck.prefs(this).edit().putBoolean("recording", false).apply();
        Deck.updateWidgets(this);
    }

    @Override public void onDestroy() { finishRecording(); super.onDestroy(); }

    private Notification notice() {
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL, "Screen recording", NotificationManager.IMPORTANCE_LOW));
        PendingIntent stop = PendingIntent.getService(this, 1, new Intent(this, RecorderService.class).setAction(STOP),
                PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this, CHANNEL)
                .setSmallIcon(R.drawable.ic_stat_rec)
                .setContentTitle("Command Deck is recording the screen")
                .setContentText("No sound. Tap Stop to save it to Movies/Command Deck.")
                .setOngoing(true)
                .addAction(new Notification.Action.Builder(null, "Stop", stop).build())
                .build();
    }
}
