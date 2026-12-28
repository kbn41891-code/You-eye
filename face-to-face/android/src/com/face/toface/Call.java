package com.face.toface;
import android.content.Context;import android.media.*;import android.os.*;import android.util.Log;import org.json.*;
/** Plays the phone's sound through a car or headset that only takes phone calls. The phone opens the line a call uses, tells the car a call is on, and Android then sends music down that line too. */
class Call{
 interface Out{void state(String s);}
 final Main a;final AudioManager am;final Out out;final Handler h=new Handler(Looper.getMainLooper());boolean on,live;AudioTrack hush;int tries,waited,quietFor;Talk talk;boolean other,wasPlaying;
 Call(Main x,AudioManager m,Out o){a=x;am=m;out=o;}
 static boolean bt(AudioDeviceInfo d){int t=d==null?0:d.getType();return t==AudioDeviceInfo.TYPE_BLUETOOTH_SCO||t==26/*BLE headset*/||t==23/*hearing aid*/;}
 AudioDeviceInfo find(){if(Build.VERSION.SDK_INT>=31){for(AudioDeviceInfo d:am.getAvailableCommunicationDevices())if(bt(d))return d;return null;}for(AudioDeviceInfo d:am.getDevices(AudioManager.GET_DEVICES_OUTPUTS))if(bt(d))return d;return null;}
 static String name(AudioDeviceInfo d){return d==null||d.getProductName()==null?"":d.getProductName().toString();}
 /** The ordinary way tells the car a call is running. The other way opens the car's voice-command line instead. */
 String start(boolean second){if(on)return"on";AudioDeviceInfo f=find();if(f==null)return"none";if(Build.VERSION.SDK_INT<31&&!am.isBluetoothScoAvailableOffCall())return"refused";
  other=second;wasPlaying=am.isMusicActive();on=true;live=false;tries=waited=quietFor=0;try{keep();if(!open(f)){stop();return"refused";}}catch(RuntimeException e){Log.w("FACE","call",e);stop();return"refused";}
  Keep.hold(a,"call",true);h.postDelayed(watch,1000);return"on";}
 boolean open(AudioDeviceInfo f){am.setMode(AudioManager.MODE_IN_COMMUNICATION);if(other){if(talk==null)talk=new Talk(a);talk.start();}if(Build.VERSION.SDK_INT>=31)return am.setCommunicationDevice(f);am.startBluetoothSco();am.setBluetoothScoOn(true);return true;}
 /** Asks Android where the call sound is really going, and mends the line if it drops. */
 final Runnable watch=new Runnable(){public void run(){if(!on)return;h.postDelayed(this,1000);
  if(am.getMode()==AudioManager.MODE_IN_CALL||am.getMode()==AudioManager.MODE_RINGTONE){if(live){live=false;out.state("call");}waited=0;return;}
  boolean ok=hush!=null&&bt(hush.getRoutedDevice())&&(Build.VERSION.SDK_INT>=31||am.isBluetoothScoOn());
  if(ok&&!live){live=true;waited=0;tries=0;loud();out.state("live");if(wasPlaying)h.postDelayed(()->{if(on&&!am.isMusicActive())a.key(android.view.KeyEvent.KEYCODE_MEDIA_PLAY);},900);return;}
  if(ok)return;if(live){live=false;wasPlaying=true;out.state("lost");}
  if(++waited%5==0){AudioDeviceInfo f=find();if(f==null){stop();out.state("gone");}else if(++tries>3){stop();out.state("refused");}else try{open(f);}catch(RuntimeException e){}}}};
 /** Cars add their own volume, so the phone's side starts high. */
 void loud(){for(int s:new int[]{AudioManager.STREAM_VOICE_CALL,AudioManager.STREAM_MUSIC})try{int w=Math.round(am.getStreamMaxVolume(s)*.85f);if(am.getStreamVolume(s)<w)am.setStreamVolume(s,w,0);}catch(RuntimeException e){}}
 static AudioTrack track(int use,short[] x,boolean loop){AudioTrack t=new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(use).setContentType(use==AudioAttributes.USAGE_MEDIA?AudioAttributes.CONTENT_TYPE_MUSIC:AudioAttributes.CONTENT_TYPE_SPEECH).build()).setAudioFormat(new AudioFormat.Builder().setSampleRate(16000).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build()).setBufferSizeInBytes(x.length*2).setTransferMode(AudioTrack.MODE_STATIC).build();t.write(x,0,x.length);if(loop)t.setLoopPoints(0,x.length,-1);t.play();return t;}
 // Android closes a call line that carries no call sound, so silence is played on it.
 void keep(){hush=track(AudioAttributes.USAGE_VOICE_COMMUNICATION,new short[16000],true);}
 /** Three notes sent exactly the way music is sent, and where Android says they went. */
 void test(){short[] x=new short[28800];for(int i=0;i<x.length;i++){double f=i<9600?523.25:i<19200?659.25:783.99;int k=i%9600;double e=Math.min(1,k/400.)*Math.max(0,1-k/9600.);x[i]=(short)(12000*e*Math.sin(2*Math.PI*f*i/16000));}
  final AudioTrack t=track(AudioAttributes.USAGE_MEDIA,x,false);h.postDelayed(()->{JSONObject o=new JSONObject();try{AudioDeviceInfo d=t.getRoutedDevice(),c=hush==null?null:hush.getRoutedDevice();o.put("music",bt(d)?"car":d==null?"unknown":"phone").put("musicTo",name(d)).put("call",on?bt(c)?"car":"phone":"off").put("name",name(find())).put("found",find()!=null);}catch(JSONException e){}a.js("window.TRUCK&&TRUCK("+o+")");},1100);h.postDelayed(t::release,2600);}
 String stop(){boolean was=on;on=live=false;h.removeCallbacks(watch);if(talk!=null)talk.stop();if(hush!=null){try{hush.stop();}catch(RuntimeException e){}hush.release();hush=null;}try{if(Build.VERSION.SDK_INT>=31)am.clearCommunicationDevice();else if(was){am.setBluetoothScoOn(false);am.stopBluetoothSco();}am.setMode(AudioManager.MODE_NORMAL);}catch(RuntimeException e){}Keep.hold(a,"call",false);return"off";}
}
