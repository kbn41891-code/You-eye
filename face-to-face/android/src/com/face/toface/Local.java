package com.face.toface;
import android.app.ActivityManager;import android.content.Context;import android.os.*;import java.io.*;import java.net.*;import java.security.*;import java.util.*;import org.json.*;
/** An AI that lives in the phone. Its file is fetched once from Hugging Face and checked; the engine (llama.cpp) runs only while it is needed, answers only this app, and sends nothing anywhere. */
class Local{
 static class One{final String id,name,note,url,sha;final long size;final double ram;volatile boolean coming,halt;volatile String err="";One(String i,String n,String t,String u,String s,long z,double r){id=i;name=n;note=t;url=u;sha=s;size=z;ram=r;}}
 static final One[] ALL={
  new One("hermes-3-3b","Hermes 3","Swears, trash-talks and stays in character.","https://huggingface.co/bartowski/Hermes-3-Llama-3.2-3B-GGUF/resolve/aa0b91e1dd59f2fb0d9bf8cda7e167b86b8655a2/Hermes-3-Llama-3.2-3B-Q4_0.gguf","d66ec3570e14ca312795979c6361a409f40470695374c0923eab0f314b07db2c",1921905760L,5.2),
  new One("dolphin-3-1b","Dolphin 3 small","Smaller and quicker, but much less clever.","https://huggingface.co/bartowski/Dolphin3.0-Llama3.2-1B-GGUF/resolve/617f94be9dfb802a3fa0ec64b12d7d085482a308/Dolphin3.0-Llama3.2-1B-Q4_0.gguf","a4548befa7ea666fedabc7fa5f6ff66ddd6071f26c7fb1e086a5a35aeab9bc5e",773028896L,2.6)};
 interface Tell{void say(String id,String what);}
 final Context c;final Tell tell;final File dir,bin;final double ram;final Handler h=new Handler(Looper.getMainLooper());private java.lang.Process p;private String on="",pass="";private int port;private int busy;private final Runnable rest=this::stop;
 Local(Context x,Tell t){c=x.getApplicationContext();tell=t;dir=new File(c.getFilesDir(),"ai");bin=new File(c.getApplicationInfo().nativeLibraryDir,"libllama-server.so");ActivityManager.MemoryInfo m=new ActivityManager.MemoryInfo();((ActivityManager)c.getSystemService(Context.ACTIVITY_SERVICE)).getMemoryInfo(m);ram=m.totalMem/1e9;}
 static One one(String id){for(One o:ALL)if(o.id.equals(id))return o;return null;}
 File file(One o){return new File(dir,o.id+".gguf");}File part(One o){return new File(dir,o.id+".part");}
 String why(){return Build.VERSION.SDK_INT<28||!bin.exists()?"This phone is too old to run an AI by itself.":ram<ALL[1].ram?"This phone doesn’t have enough memory to run an AI by itself.":"";}
 String state(){try{JSONArray a=new JSONArray();String w=why();if(w.isEmpty())for(One o:ALL){boolean have=file(o).exists();if(ram<o.ram&&!have)continue;a.put(new JSONObject().put("id",o.id).put("name",o.name).put("note",o.note).put("size",o.size).put("have",have).put("coming",o.coming).put("got",part(o).length()).put("err",o.err));}return new JSONObject().put("ok",w.isEmpty()).put("why",w).put("models",a).toString();}catch(JSONException e){return"{\"ok\":false,\"models\":[]}";}}
 String act(String k,String id){if(k.equals("state"))return state();One o=one(id);if(o==null)return"";switch(k){case"get":get(o);break;case"stop":o.halt=true;break;case"drop":if(on.equals(id))stop();o.halt=true;file(o).delete();part(o).delete();break;}return"ok";}
 /** Fetches the file, going on from where it stopped last time, and keeps it only if it is exactly the right one. */
 private synchronized void get(One o){if(o.coming||file(o).exists()||!why().isEmpty())return;o.coming=true;o.halt=false;o.err="";dir.mkdirs();Keep.hold(c,"ai",true);new Thread(()->{File f=part(o);int bad=0;PowerManager.WakeLock l=((PowerManager)c.getSystemService(Context.POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"toface:ai");try{l.acquire(4*3600000L);}catch(RuntimeException e){}
  try{if(dir.getUsableSpace()<o.size-f.length()+300000000L)throw new IOException("There isn’t enough free space on the phone.");
   while(f.length()<o.size&&!o.halt){long at=f.length();HttpURLConnection u=null;try{u=(HttpURLConnection)new URL(o.url).openConnection();u.setConnectTimeout(15000);u.setReadTimeout(30000);if(at>0)u.setRequestProperty("Range","bytes="+at+"-");int s=u.getResponseCode();if(s!=200&&s!=206)throw new IOException("status "+s);try(InputStream i=u.getInputStream();FileOutputStream w=new FileOutputStream(f,s==206)){byte[] b=new byte[1<<17];int n;while(!o.halt&&(n=i.read(b))>0){w.write(b,0,n);bad=0;}}}
    catch(IOException e){if(++bad>6)throw new IOException("The connection dropped. Tap to go on from here.");for(int i=0;i<bad*6&&!o.halt;i++)SystemClock.sleep(500);}finally{if(u!=null)u.disconnect();}}
   if(!o.halt){MessageDigest d=MessageDigest.getInstance("SHA-256");try(InputStream i=new FileInputStream(f)){byte[] b=new byte[1<<18];int n;while((n=i.read(b))>0)d.update(b,0,n);}StringBuilder x=new StringBuilder();for(byte q:d.digest())x.append(String.format("%02x",q));if(!x.toString().equals(o.sha)){f.delete();throw new IOException("It didn’t come in whole. Get it again.");}if(!o.halt&&!f.renameTo(file(o)))throw new IOException("The phone couldn’t keep it.");}
  }catch(Exception e){o.err=String.valueOf(e.getMessage());}finally{o.coming=false;Keep.hold(c,"ai",false);if(l.isHeld())l.release();tell.say(o.id,file(o).exists()?"ready":"stopped");}}).start();}
 /** The address of the running engine, started if it isn't. Null when it can't run. */
 synchronized String up(String id){One o=one(id);if(o==null||!file(o).exists())return null;h.removeCallbacks(rest);if(p!=null&&p.isAlive()&&on.equals(id)){return"http://127.0.0.1:"+port;}stop();
  try{try(ServerSocket s=new ServerSocket(0,1,InetAddress.getByName("127.0.0.1"))){port=s.getLocalPort();}byte[] r=new byte[24];new SecureRandom().nextBytes(r);StringBuilder k=new StringBuilder();for(byte b:r)k.append(String.format("%02x",b));pass=k.toString();int t=Math.max(2,Math.min(4,Runtime.getRuntime().availableProcessors()/2));
   ProcessBuilder b=new ProcessBuilder(bin.getPath(),"-m",file(o).getPath(),"--host","127.0.0.1","--port",""+port,"-c","4096","-np","1","-t",""+t,"-ngl","0","--jinja");b.environment().put("LD_LIBRARY_PATH",bin.getParent());b.environment().put("LLAMA_API_KEY",pass);b.environment().put("HOME",dir.getPath());b.environment().put("TMPDIR",c.getCacheDir().getPath());b.directory(bin.getParentFile());b.redirectErrorStream(true);b.redirectOutput(new File(c.getCacheDir(),"ai.log"));p=b.start();on=id;
   for(int i=0;i<600&&p.isAlive();i++){HttpURLConnection u=null;try{u=(HttpURLConnection)new URL("http://127.0.0.1:"+port+"/health").openConnection();u.setConnectTimeout(1000);u.setReadTimeout(2000);if(u.getResponseCode()==200)return"http://127.0.0.1:"+port;}catch(IOException e){}finally{if(u!=null)u.disconnect();}Thread.sleep(200);}
  }catch(Exception e){android.util.Log.w("FACE","ai",e);}stop();return null;}
 synchronized String pass(){return pass;}
 void begin(){synchronized(rest){busy++;}h.removeCallbacks(rest);}
 /** Out of the phone's memory again after a few quiet minutes. */
 void done(){synchronized(rest){if(--busy>0)return;}h.removeCallbacks(rest);h.postDelayed(rest,240000);}
 synchronized void stop(){if(p!=null){p.destroy();p=null;}on="";}
}
