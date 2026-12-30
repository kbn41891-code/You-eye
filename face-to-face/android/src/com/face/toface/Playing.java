package com.face.toface;
import android.content.*;import android.media.MediaMetadata;import android.media.Rating;import android.media.session.*;import android.os.*;import android.provider.Settings;import android.service.notification.NotificationListenerService;import java.util.*;import org.json.*;
/** Reads which song is playing, through the access Android itself offers. The owner turns it on; without it the buttons still work. */
public class Playing extends NotificationListenerService{
 interface Out{void song(String json);}
 /** Follows the player's own changes, so nothing has to be asked again and again. */
 static class Watch extends MediaController.Callback implements MediaSessionManager.OnActiveSessionsChangedListener{
  final Context c;final Out out;final Handler h=new Handler(Looper.getMainLooper());final MediaSessionManager m;final ComponentName me;MediaController now;boolean on;volatile String want="";String last="";
  Watch(Context x,Out o){c=x;out=o;m=(MediaSessionManager)x.getSystemService(MEDIA_SESSION_SERVICE);me=new ComponentName(x,Playing.class);}
  boolean allowed(){String s=Settings.Secure.getString(c.getContentResolver(),"enabled_notification_listeners");return s!=null&&s.contains(me.flattenToString());}
  boolean start(){if(on)return true;if(!allowed())return false;try{m.addOnActiveSessionsChangedListener(this,me,h);on=true;onActiveSessionsChanged(m.getActiveSessions(me));}catch(SecurityException e){on=false;}return on;}
  void stop(){if(on)m.removeOnActiveSessionsChangedListener(this);on=false;take(null);}
  @Override public void onActiveSessionsChanged(List<MediaController> l){MediaController best=null;if(l!=null)for(MediaController x:l){if(x.getPackageName().equals(c.getPackageName())||!want.isEmpty()&&!x.getPackageName().equals(want))continue;if(best==null||rank(x)>rank(best))best=x;}take(best);say();}
  /** Whatever is playing comes first, then YouTube Music, then YouTube, then any other player. */
  int rank(MediaController x){PlaybackState s=x.getPlaybackState();String p=x.getPackageName();return(p.equals(want)?8:0)+(s!=null&&s.getState()==PlaybackState.STATE_PLAYING?4:0)+(p.equals(Main.YTM)?2:p.equals(Main.YT)?1:0);}
  /** While the TV is on, only the app that is on the TV is listened to and run. */
  void only(String p){want=p;if(!on)return;try{onActiveSessionsChanged(m.getActiveSessions(me));}catch(SecurityException e){}}
  void take(MediaController x){if(now!=null)now.unregisterCallback(this);now=x;if(x!=null)x.registerCallback(this,h);}
  @Override public void onQueueChanged(List<MediaSession.QueueItem> q){say();}
  @Override public void onMetadataChanged(MediaMetadata d){say();}@Override public void onPlaybackStateChanged(PlaybackState s){say();}@Override public void onSessionDestroyed(){take(null);say();}
  String text(MediaMetadata d,String k){CharSequence s=d.getText(k);return s==null?"":s.toString();}
  void say(){String j="null";try{MediaMetadata d=now==null?null:now.getMetadata();if(d!=null){PlaybackState s=now.getPlaybackState();JSONObject o=new JSONObject();o.put("title",text(d,MediaMetadata.METADATA_KEY_TITLE));o.put("artist",text(d,MediaMetadata.METADATA_KEY_ARTIST));o.put("album",text(d,MediaMetadata.METADATA_KEY_ALBUM));o.put("app",now.getPackageName().equals(Main.YTM)?"YouTube Music":now.getPackageName().equals(Main.YT)?"YouTube":"");o.put("playing",s!=null&&(s.getState()==PlaybackState.STATE_PLAYING||s.getState()==PlaybackState.STATE_BUFFERING));o.put("length",d.getLong(MediaMetadata.METADATA_KEY_DURATION));if(!o.getString("title").isEmpty())j=o.toString();}}catch(JSONException e){}if(!j.equals(last)){last=j;out.song(j);}}
  /** Tells a page that has just opened about a song that was already on. */
  void again(){last="";say();}
  long at(){PlaybackState s=now==null?null:now.getPlaybackState();if(s==null)return -1;return s.getPosition()+(s.getState()==PlaybackState.STATE_PLAYING?(long)((SystemClock.elapsedRealtime()-s.getLastPositionUpdateTime())*s.getPlaybackSpeed()):0);}
  /** Lines playback up with the room, where the player allows moving within a song. */
  boolean seek(long ms){PlaybackState s=now==null?null:now.getPlaybackState();if(s==null||(s.getActions()&PlaybackState.ACTION_SEEK_TO)==0)return false;now.getTransportControls().seekTo(Math.max(0,ms));return true;}
  static boolean can(PlaybackState s,long a){return s!=null&&(s.getActions()&a)!=0;}
  /** Everything the player offers right now, for the music sheet. */
  String more(){JSONObject o=new JSONObject();try{o.put("access",allowed());if(now==null)return o.toString();PlaybackState s=now.getPlaybackState();o.put("at",at());o.put("seek",can(s,PlaybackState.ACTION_SEEK_TO));o.put("search",can(s,PlaybackState.ACTION_PLAY_FROM_SEARCH));o.put("speed",s==null?1:s.getPlaybackSpeed());
    JSONArray x=new JSONArray();if(s!=null)for(PlaybackState.CustomAction a:s.getCustomActions())x.put(new JSONObject().put("id",a.getAction()).put("name",String.valueOf(a.getName())));o.put("extra",x);JSONObject cn=new JSONObject();for(String k:new String[]{"like","dislike","shuffle","repeat"})cn.put(k,own(null,s,k));o.put("can",cn);o.put("fast",Build.VERSION.SDK_INT>=29&&can(s,1L<<22));
    JSONArray q=new JSONArray();long on=s==null?-1:s.getActiveQueueItemId();List<MediaSession.QueueItem> l=now.getQueue();if(l!=null){int from=0;for(int i=0;i<l.size();i++)if(l.get(i).getQueueId()==on)from=i;for(int i=from;i<l.size()&&i<from+30;i++){MediaSession.QueueItem y=l.get(i);q.put(new JSONObject().put("id",String.valueOf(y.getQueueId())).put("title",String.valueOf(y.getDescription().getTitle())).put("artist",y.getDescription().getSubtitle()==null?"":y.getDescription().getSubtitle().toString()).put("now",y.getQueueId()==on));}}o.put("queue",q);}catch(JSONException e){}return o.toString();}
  /** One command to the player itself. Answers ok, no (this player doesn't offer it), none (no player open) or access (the owner hasn't turned it on). */
  String ctl(String k,String v){if(!allowed())return"access";start();if(now==null)return"none";MediaController.TransportControls t=now.getTransportControls();PlaybackState s=now.getPlaybackState();
   try{switch(k){
    case"play":t.play();return"ok";case"pause":t.pause();return"ok";case"next":t.skipToNext();return"ok";case"back":t.skipToPrevious();return"ok";
    case"by":return seek(at()+Math.round(Double.parseDouble(v)*1000))?"ok":"no";case"to":return seek(Math.round(Double.parseDouble(v)*1000))?"ok":"no";
    case"queue":t.skipToQueueItem(Long.parseLong(v));return"ok";
    case"speed":if(Build.VERSION.SDK_INT<29||!can(s,1L<<22))return"no";t.setPlaybackSpeed(Math.max(.25f,Math.min(3f,Float.parseFloat(v))));return"ok";
    case"extra":for(PlaybackState.CustomAction a:s==null?new ArrayList<PlaybackState.CustomAction>():s.getCustomActions())if(a.getAction().equals(v)){t.sendCustomAction(a,a.getExtras());return"ok";}return"no";
    case"like":case"dislike":case"shuffle":case"repeat":return own(t,s,k)?"ok":"no";
    default:return"no";}}catch(RuntimeException e){return"no";}}
  /** Like, shuffle and the rest are the player's own extra buttons, found by name. With no controls given it only says whether the player has one. */
  boolean own(MediaController.TransportControls t,PlaybackState s,String k){if(s!=null)for(PlaybackState.CustomAction a:s.getCustomActions()){String n=(a.getAction()+" "+a.getName()).toLowerCase(Locale.ROOT).replace('_',' ');boolean down=n.contains("dislike")||n.contains("thumbs down")||n.contains("thumb down");boolean hit=k.equals("dislike")?down:k.equals("like")?!down&&(n.contains("like")||n.contains("thumb")||n.contains("favorite")||n.contains("heart")):k.equals("repeat")?n.contains("repeat")||n.contains("loop"):n.contains(k);if(hit){if(t!=null)t.sendCustomAction(a,a.getExtras());return true;}}
   if((k.equals("like")||k.equals("dislike"))&&can(s,PlaybackState.ACTION_SET_RATING)){int r=now.getRatingType();if(r==Rating.RATING_THUMB_UP_DOWN){if(t!=null)t.setRating(Rating.newThumbRating(k.equals("like")));return true;}if(r==Rating.RATING_HEART){if(t!=null)t.setRating(Rating.newHeartRating(k.equals("like")));return true;}}return false;}
  String title(){MediaMetadata d=now==null?null:now.getMetadata();return d==null?"":text(d,MediaMetadata.METADATA_KEY_TITLE);}
  /** Starts a search inside the player without leaving this app, if the player allows it. */
  boolean search(String q,Bundle b){if(!on||now==null||!now.getPackageName().equals(Main.YTM)||!can(now.getPlaybackState(),PlaybackState.ACTION_PLAY_FROM_SEARCH))return false;now.getTransportControls().playFromSearch(q,b);return true;}
 }
}
