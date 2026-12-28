package com.face.toface;
import java.io.*;import java.net.*;import java.nio.charset.StandardCharsets;import java.util.concurrent.*;
/** Talks to whichever AI the owner chose. The key is added here and never reaches the page, other people, or the shared server. */
class Mind{
 interface Back{void done(String id,int status,String body);}
 final Vault v;final Back back;final ExecutorService run=Executors.newFixedThreadPool(2);
 Mind(Vault a,Back b){v=a;back=b;}
 static String base(String who,String own){switch(who){case"claude":return"https://api.anthropic.com";case"openai":return"https://api.openai.com";case"gemini":return"https://generativelanguage.googleapis.com";case"other":return own;default:return null;}}
 /** An address the owner typed: https anywhere, plain http only inside the home network. */
 static boolean fine(String u){try{URI x=new URI(u);String h=x.getHost();if(h==null||x.getUserInfo()!=null)return false;if("https".equals(x.getScheme()))return true;return"http".equals(x.getScheme())&&(h.equals("localhost")||h.matches("(127|10)(\\.\\d{1,3}){3}|192\\.168(\\.\\d{1,3}){2}|172\\.(1[6-9]|2\\d|3[01])(\\.\\d{1,3}){2}")||h.endsWith(".local"));}catch(Exception e){return false;}}
 void ask(String id,String who,String path,String body){run.execute(()->{int code=0;String out="";HttpURLConnection c=null;try{
   String b=base(who,v.get("base.other"));if(b==null||!fine(b)){back.done(id,0,"address");return;}if(!path.matches("/[A-Za-z0-9/_.:?=&-]{1,200}")||path.contains("..")){back.done(id,0,"path");return;}
   String k=v.get("key."+who);if(k.isEmpty()&&!who.equals("other")){back.done(id,401,"no key");return;}
   c=(HttpURLConnection)new URL(b.replaceAll("/+$","")+path).openConnection();c.setInstanceFollowRedirects(false);c.setConnectTimeout(12000);c.setReadTimeout(id.startsWith("s")?300000:60000);c.setRequestProperty("content-type","application/json");
   if(who.equals("claude")){c.setRequestProperty("x-api-key",k);c.setRequestProperty("anthropic-version","2026-10-21");if(body!=null&&body.contains("\"fallbacks\""))c.setRequestProperty("anthropic-beta","server-side-fallback-2026-07-01");}
   else if(who.equals("gemini"))c.setRequestProperty("x-goog-api-key",k);else if(!k.isEmpty())c.setRequestProperty("authorization","Bearer "+k);
   if(body!=null&&!body.isEmpty()){c.setRequestMethod("POST");c.setDoOutput(true);try(OutputStream o=c.getOutputStream()){o.write(body.getBytes(StandardCharsets.UTF_8));}}
   code=c.getResponseCode();InputStream i=code<400?c.getInputStream():c.getErrorStream();if(i!=null)try(InputStream in=i){ByteArrayOutputStream o=new ByteArrayOutputStream();byte[] x=new byte[8192];int n;while((n=in.read(x))>0&&o.size()<4000000)o.write(x,0,n);out=new String(o.toByteArray(),StandardCharsets.UTF_8);}
  }catch(Exception e){code=0;out=e instanceof SocketTimeoutException?"timeout":"network";}finally{if(c!=null)c.disconnect();}back.done(id,code,out);});}
}
