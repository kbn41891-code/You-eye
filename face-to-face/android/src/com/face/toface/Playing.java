package com.face.toface;
import android.content.*;import android.media.MediaMetadata;import android.media.session.*;import android.os.*;import android.provider.Settings;import android.service.notification.NotificationListenerService;import java.util.*;import org.json.*;
/** Reads which song is playing, through the access Android itself offers. The owner turns it on; without it the buttons still work. */
public class Playing extends NotificationListenerService{
 interface Out{void song(String json);}
 /** Follows the player's own changes, so nothing has to be asked again and again. */
 static class Watch extends MediaController.Callback implements MediaSessionManager.OnActiveSessionsChangedListener{
  final Context c;final Out out;final Handler h=new Handler(Looper.getMainLooper());final MediaSessionManager m;final ComponentName me;MediaController now;boolean on;String last="";
  Watch(Context x,Out o){c=x;out=o;m=(MediaSessionManager)x.getSystemService(MEDIA_SESSION_SERVICE);me=new ComponentName(x,Playing.class);}
  boolean allowed(){String s=Settings.Secure.getString(c.getContentResolver(),"enabled_notification_listeners");return s!=null&&s.contains(me.flattenToString());}
  boolean start(){if(on)return true;if(!allowed())return false;try{m.addOnActiveSessionsChangedListener(this,me,h);on=true;onActiveSessionsChanged(m.getActiveSessions(me));}catch(SecurityException e){on=false;}return on;}
  void stop(){if(on)m.removeOnActiveSessionsChangedListener(this);on=false;take(null);}
  @Override public void onActiveSessionsChanged(List<MediaController> l){MediaController best=null;if(l!=null)for(MediaController x:l){if(x.getPackageName().equals(c.getPackageName()))continue;boolean yt=x.getPackageName().equals(Main.YTM);if(best==null||yt)best=x;if(yt)break;}take(best);say();}
  void take(MediaController x){if(now!=null)now.unregisterCallback(this);now=x;if(x!=null)x.registerCallback(this,h);}
  @Override public void onMetadataChanged(MediaMetadata d){say();}@Override public void onPlaybackStateChanged(PlaybackState s){say();}@Override public void onSessionDestroyed(){take(null);say();}
  String text(MediaMetadata d,String k){CharSequence s=d.getText(k);return s==null?"":s.toString();}
  void say(){String j="null";try{MediaMetadata d=now==null?null:now.getMetadata();if(d!=null){PlaybackState s=now.getPlaybackState();JSONObject o=new JSONObject();o.put("title",text(d,MediaMetadata.METADATA_KEY_TITLE));o.put("artist",text(d,MediaMetadata.METADATA_KEY_ARTIST));o.put("album",text(d,MediaMetadata.METADATA_KEY_ALBUM));o.put("playing",s!=null&&(s.getState()==PlaybackState.STATE_PLAYING||s.getState()==PlaybackState.STATE_BUFFERING));o.put("length",d.getLong(MediaMetadata.METADATA_KEY_DURATION));if(!o.getString("title").isEmpty())j=o.toString();}}catch(JSONException e){}if(!j.equals(last)){last=j;out.song(j);}}
  long at(){PlaybackState s=now==null?null:now.getPlaybackState();if(s==null)return -1;return s.getPosition()+(s.getState()==PlaybackState.STATE_PLAYING?(long)((SystemClock.elapsedRealtime()-s.getLastPositionUpdateTime())*s.getPlaybackSpeed()):0);}
  /** Lines playback up with the room, where the player allows moving within a song. */
  boolean seek(long ms){PlaybackState s=now==null?null:now.getPlaybackState();if(s==null||(s.getActions()&PlaybackState.ACTION_SEEK_TO)==0)return false;now.getTransportControls().seekTo(Math.max(0,ms));return true;}
 }
}
