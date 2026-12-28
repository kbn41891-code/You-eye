package com.face.toface;
import android.content.*;import android.security.keystore.*;import android.util.Base64;import java.nio.charset.StandardCharsets;import java.security.KeyStore;import javax.crypto.*;import javax.crypto.spec.GCMParameterSpec;
/** Keeps secrets (AI keys, the account secret) encrypted with a key that never leaves the phone's secure storage. */
class Vault{
 final SharedPreferences p;Vault(Context c){p=c.getSharedPreferences("vault",0);}
 private SecretKey key()throws Exception{KeyStore s=KeyStore.getInstance("AndroidKeyStore");s.load(null);if(s.containsAlias("f2f"))return(SecretKey)s.getKey("f2f",null);KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");g.init(new KeyGenParameterSpec.Builder("f2f",KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT).setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());return g.generateKey();}
 synchronized boolean put(String name,String v){if(v==null||v.isEmpty()){p.edit().remove(name).commit();return true;}try{Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.ENCRYPT_MODE,key());byte[] iv=c.getIV(),e=c.doFinal(v.getBytes(StandardCharsets.UTF_8)),o=new byte[1+iv.length+e.length];o[0]=(byte)iv.length;System.arraycopy(iv,0,o,1,iv.length);System.arraycopy(e,0,o,1+iv.length,e.length);return p.edit().putString(name,Base64.encodeToString(o,Base64.NO_WRAP)).commit();}catch(Exception e){return false;}}
 synchronized String get(String name){String s=p.getString(name,null);if(s==null)return"";try{byte[] o=Base64.decode(s,0);Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,o,1,o[0]));return new String(c.doFinal(o,1+o[0],o.length-1-o[0]),StandardCharsets.UTF_8);}catch(Exception e){return"";}}
 boolean has(String name){return p.contains(name);}
}
