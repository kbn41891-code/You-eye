package com.face.toface;
import com.face.toface.sexlayer.R;
import android.app.*;import android.content.*;import android.content.pm.ServiceInfo;import android.os.*;import java.util.*;
/** Keeps the car's line and the sleep timer going while YouTube Music is in front or the screen is off. */
public class Keep extends Service{
 static final Set<String> why=new HashSet<>();static Runnable off;
 static void hold(Context c,String k,boolean on){boolean ch=on?why.add(k):why.remove(k);if(!ch)return;Intent i=new Intent(c,Keep.class);try{if(why.isEmpty())c.stopService(i);else c.startForegroundService(i);}catch(RuntimeException e){android.util.Log.w("FACE","keep",e);}}
 @Override public IBinder onBind(Intent i){return null;}
 @Override public int onStartCommand(Intent i,int f,int n){NotificationManager m=(NotificationManager)getSystemService(NOTIFICATION_SERVICE);m.createNotificationChannel(new NotificationChannel("keep","Car sound and sleep timer",NotificationManager.IMPORTANCE_LOW));
  boolean stop=i!=null&&"stop".equals(i.getAction());PendingIntent open=PendingIntent.getActivity(this,1,new Intent(this,Main.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),PendingIntent.FLAG_IMMUTABLE),end=PendingIntent.getService(this,2,new Intent(this,Keep.class).setAction("stop"),PendingIntent.FLAG_IMMUTABLE);
  String t=why.contains("call")?"Sound is going out as a phone call":why.contains("ai")&&why.size()==1?"Getting the AI for this phone":"Sleep timer is running";Notification x=new Notification.Builder(this,"keep").setSmallIcon(R.drawable.icon).setContentTitle(t).setContentIntent(open).setOngoing(true).addAction(new Notification.Action.Builder(null,"Turn off",end).build()).build();
  if(Build.VERSION.SDK_INT>=29)startForeground(1,x,ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);else startForeground(1,x);
  if(stop&&off!=null)off.run();if(stop||why.isEmpty()){why.clear();stopSelf();}return START_NOT_STICKY;}
}
