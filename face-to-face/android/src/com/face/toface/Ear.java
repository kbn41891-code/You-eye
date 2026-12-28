package com.face.toface;
import android.content.Context;import android.media.*;import android.media.audiofx.*;import android.util.Log;import java.io.*;import org.json.JSONObject;import org.vosk.*;
/** Turns speech into words on the phone itself. It records without taking the sound away from other apps, so music keeps playing. */
class Ear{
 interface Out{void tell(String kind,String text);}
 final Context c;final Out out;static Model model;volatile Thread t;volatile int turn;Ear(Context x,Out o){c=x;out=o;}
 synchronized void start(boolean call){if(t!=null)return;final int me=++turn;t=new Thread(()->run(me,call),"ear");t.start();}
 synchronized void stop(){turn++;t=null;}
 /** Gets the ear ready ahead of time, so the first tap on Talk doesn't wait. */
 void warm(){new Thread(()->{try{model(c);Log.i("FACE","ear ready");}catch(Throwable e){Log.e("FACE","ear",e);}},"warm").start();}
 static void copy(Context c,String from,File to)throws IOException{String[] l=c.getAssets().list(from);if(l!=null&&l.length>0){to.mkdirs();for(String n:l)copy(c,from+"/"+n,new File(to,n));return;}try(InputStream i=c.getAssets().open(from);OutputStream o=new FileOutputStream(to)){byte[] b=new byte[65536];int n;while((n=i.read(b))>0)o.write(b,0,n);}}
 static synchronized Model model(Context c)throws IOException{if(model!=null)return model;LibVosk.setLogLevel(LogLevel.WARNINGS);File d=new File(c.getFilesDir(),"ear1"),ok=new File(d,"ready");if(!ok.exists()){copy(c,"ear",d);ok.createNewFile();}return model=new Model(d.getPath());}
 void run(int me,boolean call){AudioRecord r=null;Recognizer k=null;try{
   k=new Recognizer(model(c),16000f);if(me!=turn)return;int n=Math.max(AudioRecord.getMinBufferSize(16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT),16000);
   r=new AudioRecord(call?MediaRecorder.AudioSource.VOICE_COMMUNICATION:MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT,n);
   if(r.getState()!=AudioRecord.STATE_INITIALIZED){out.tell("err","audio-capture");return;}
   try{if(AcousticEchoCanceler.isAvailable()){AcousticEchoCanceler e=AcousticEchoCanceler.create(r.getAudioSessionId());if(e!=null)e.setEnabled(true);}}catch(RuntimeException e){}
   r.startRecording();Log.i("FACE","ear listening");out.tell("ready","");short[] b=new short[1600];String last="";
   while(me==turn){int g=r.read(b,0,b.length);if(g<0){out.tell("err","audio-capture");return;}if(g==0)continue;
    if(k.acceptWaveForm(b,g)){String x=new JSONObject(k.getResult()).optString("text");if(me==turn&&(!x.isEmpty()||!last.isEmpty()))out.tell("final",x);last="";}
    else{String x=new JSONObject(k.getPartialResult()).optString("partial");if(me==turn&&!x.isEmpty()&&!x.equals(last)){last=x;out.tell("partial",x);}}}
  }catch(Throwable e){Log.e("FACE","ear",e);if(me==turn)out.tell("err","service-not-allowed");}
  finally{if(r!=null){try{r.stop();}catch(RuntimeException e){}r.release();}if(k!=null)k.close();synchronized(this){if(me==turn)t=null;}}}
}
