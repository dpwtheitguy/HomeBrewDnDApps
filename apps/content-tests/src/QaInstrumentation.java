package org.kahns.content;
import android.app.Instrumentation;
import android.content.Context;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.os.Bundle;
import org.json.*;
import java.io.*;
import java.util.*;

/** Real Android repository tests; only installed on the dedicated QA emulator. */
public final class QaInstrumentation extends Instrumentation {
 private JSONArray checks=new JSONArray();private Context target;
 private void require(boolean ok,String text)throws Exception{if(!ok)throw new Exception(text);}
 private String text(InputStream in)throws Exception{try(InputStream stream=in;ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[]b=new byte[65536];int n;while((n=stream.read(b))!=-1)out.write(b,0,n);return out.toString("UTF-8");}}
 private String fileText(File f)throws Exception{return text(new FileInputStream(f));}
 private void pass(String name,JSONObject details)throws Exception{checks.put(new JSONObject().put("name",name).put("passed",true).put("details",details));Bundle progress=new Bundle();progress.putString("case",name);progress.putInt("passed",checks.length());sendStatus(0,progress);}
 private Map<String,Map<String,?>> personal(){Map<String,Map<String,?>>out=new HashMap<>();for(String name:new String[]{"workshop-v1","crafting-exchange-v1","custom-magic-items","item-notes","catalog-preferences","workshop-bag-v1"})out.put(name,new HashMap<String,Object>(target.getSharedPreferences(name,Context.MODE_PRIVATE).getAll()));return out;}
 private boolean install(ContentRepository repo,String file)throws Exception{try(InputStream in=getContext().getAssets().open("fixtures/"+new File(file).getName())){return repo.install(in,true);}}
 @Override public void onCreate(Bundle args){super.onCreate(args);start();}
 @Override public void onStart(){Bundle result=new Bundle();boolean failed=false;try{
  target=getTargetContext();ContentRepository repo=ContentRepository.get(target);String baseline=repo.fingerprint();Map<String,Map<String,?>>saved=personal();File pointer=new File(target.getNoBackupFilesDir(),"shared-content/active.json");
  JSONObject index=new JSONObject(text(getContext().getAssets().open("fixtures/fixture-index.json")));require(baseline.equals(index.getString("baseline_database_sha256")),"Fixture baseline differs from installed content");
  JSONArray fixtures=index.getJSONArray("records");
  for(int i=0;i<fixtures.length();i++){
   JSONObject fixture=fixtures.getJSONObject(i);String before=repo.fingerprint(),selector=fileText(pointer);boolean rejected=false;String error="";
   try{install(repo,fixture.getString("file"));}catch(Exception bad){rejected=true;error=bad.getMessage();}
   if("reject".equals(fixture.getString("expected"))){require(rejected,"Accepted invalid fixture "+fixture.getString("name"));require(before.equals(repo.fingerprint())&&selector.equals(fileText(pointer)),"Rejected update changed active pointer");}
   else{require(!rejected,"Valid fixture rejected: "+fixture.getString("name")+" "+error);require(!before.equals(repo.fingerprint()),"Valid fixture did not activate");require(!repo.compatiblePeer(ContentRepository.otherPackage(target)),"Different content incorrectly permits new transfers");repo.rollback();require(before.equals(repo.fingerprint()),"Rollback did not restore exact baseline");require(repo.compatiblePeer(ContentRepository.otherPackage(target)),"Matching rolled-back content not compatible");}
   require(saved.equals(personal()),"Import/rollback changed private player state");pass(fixture.getString("name"),new JSONObject().put("expected",fixture.getString("expected")).put("error",error).put("pointer_preserved_on_reject",true).put("personal_state_preserved",true));
  }
  String valid="valid-additive-document.zip";
  try(ContentRepository.ReadLease lease=repo.readLease()){
   SQLiteDatabase old=lease.database();install(repo,valid);try(Cursor c=old.rawQuery("SELECT COUNT(*) FROM items",null)){require(c.moveToFirst()&&c.getInt(0)==3352,"Update invalidated active query lease");}
  }
  repo.syncFromPeer();require(baseline.equals(repo.fingerprint())&&repo.compatiblePeer(ContentRepository.otherPackage(target)),"Signed companion synchronization failed");require(saved.equals(personal()),"Peer sync changed personal state");pass("read-lease-and-signed-peer-sync",new JSONObject().put("restored_baseline",true));
  // Isolated real-filesystem AtomicFile commit failure, not a product fail hook.
  File fault=new File(target.getNoBackupFilesDir(),"qa-atomic-failure");fault.mkdirs();File f=new File(fault,"selector.json");ContentPointer cp=new ContentPointer(f);require(cp.edit().putString("active","original").commit(),"Could not seed isolated pointer");ContentPointer.Editor edit=cp.edit().putString("active","replacement");
  require(f.setWritable(false,false)&&fault.setWritable(false,false),"Could not prepare isolated storage failure");boolean committed;
  try{committed=edit.commit();}finally{fault.setWritable(true,true);f.setWritable(true,true);}
  require(!committed&&"original".equals(cp.getString("active","")),"Atomic pointer storage failure lost prior selection");pass("atomic-pointer-write-failure",new JSONObject().put("original_retained",true));
  // Real damaged-active recovery to a compatible, retained prior generation.
  install(repo,valid);String damaged=repo.fingerprint();repo.database().close();File db=new File(target.getNoBackupFilesDir(),"shared-content/"+damaged+"/kahns-content.db");try(RandomAccessFile data=new RandomAccessFile(db,"rw")){data.seek(1024);data.write(0x71);}
  require(baseline.equals(repo.fingerprint()),"Damaged active database did not recover compatible previous content");require(saved.equals(personal()),"Recovery changed player state");pass("damaged-active-recovery",new JSONObject().put("baseline_restored",true).put("notice",repo.info().optString("recovery_notice")));
  JSONObject summary=new JSONObject().put("passed",checks.length()).put("failed",0).put("checks",checks).put("baseline",baseline).put("personal_state_preserved",true);result.putString("result",summary.toString());
 }catch(Throwable error){failed=true;try{result.putString("result",new JSONObject().put("passed",checks.length()).put("failed",1).put("checks",checks).put("error",error.toString()).toString());}catch(Exception ignored){}StringWriter stack=new StringWriter();error.printStackTrace(new PrintWriter(stack));result.putString("stack",stack.toString());}try{if(target!=null)try(FileOutputStream log=new FileOutputStream(new File(target.getFilesDir(),"shared-content-qa-results.json"))){log.write(result.getString("result").getBytes("UTF-8"));}}catch(Exception ignored){}finish(failed?1:-1,result);}
}
