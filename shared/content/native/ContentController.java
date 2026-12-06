package org.kahns.content;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.IntentFilter;
import android.os.Build;
import android.net.Uri;
import android.webkit.WebView;
import android.widget.Toast;
import org.json.JSONObject;
import java.io.InputStream;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Shared UI adapter for explicit offline imports, companion copies and rollback. */
public final class ContentController {
    public static final int PICK_PACK=7311;
    private final Activity activity;
    private final WebView web;
    private final ContentRepository repository;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private boolean busy,reloadScheduled;
    private final String changeAction;
    private final BroadcastReceiver changed=new BroadcastReceiver(){@Override public void onReceive(Context context,Intent intent){requestReload();}};
    public ContentController(Activity activity,WebView web){
        this.activity=activity;this.web=web;repository=ContentRepository.get(activity);changeAction=activity.getPackageName()+".CONTENT_CHANGED";
        IntentFilter filter=new IntentFilter(changeAction);
        if(Build.VERSION.SDK_INT>=33)activity.registerReceiver(changed,filter,"org.kahns.permission.SHARED_CONTENT",null,Context.RECEIVER_NOT_EXPORTED);
        else activity.registerReceiver(changed,filter,"org.kahns.permission.SHARED_CONTENT",null);
    }
    private void requestReload(){if(reloadScheduled||activity.isFinishing()||activity.isDestroyed())return;reloadScheduled=true;web.postDelayed(()->{if(!activity.isFinishing()&&!activity.isDestroyed())activity.recreate();},300);}
    public String info(){try{return repository.infoWithPeer().toString();}catch(Exception error){return "{\"error\":"+JSONObject.quote(error.getMessage())+"}";}}
    private void confirm(String title,String message,Runnable action){activity.runOnUiThread(()->{
        if(activity.isFinishing()||activity.isDestroyed())return;
        new AlertDialog.Builder(activity).setTitle(title).setMessage(message+" Save any unfinished screen edits first. Your inventory, notes and projects are stored separately.").setNegativeButton("Cancel",null).setPositiveButton("Continue",(dialog,which)->action.run()).show();
    });}
    public void choose(){confirm("Import shared content","Choose a content ZIP you trust. Checksums detect damage; they do not establish who authored a downloaded file.",()->{
        Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT);pick.setType("*/*");pick.addCategory(Intent.CATEGORY_OPENABLE);pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try{activity.startActivityForResult(pick,PICK_PACK);}catch(Exception error){status(false,"A document picker is needed to import content.",false);}
    });}
    public void sync(){confirm("Copy companion content","Use the other Kahn's app's verified content version on this device.",()->execute(()->repository.syncFromPeer(),"Companion content is ready."));}
    public void rollback(){confirm("Restore previous content","Restore the previous verified content version if all existing identities remain compatible.",()->execute(()->repository.rollback(),"Previous compatible content restored."));}
    public void bundled(){confirm("Use bundled content","Use this app's bundled content if it preserves all existing identities and units.",()->execute(()->repository.installBundled(),"Bundled content is ready."));}
    public boolean result(int request,int result,Intent data){
        if(request!=PICK_PACK)return false;
        if(result!=Activity.RESULT_OK||data==null||data.getData()==null){status(false,"Content import cancelled. Nothing was changed.",false);return true;}
        Uri uri=data.getData();execute(()->{try(InputStream in=activity.getContentResolver().openInputStream(uri)){if(in==null)throw new java.io.IOException("The selected document could not be opened.");return repository.install(in,true);}},"Shared content imported.");return true;
    }
    private interface Operation{boolean run()throws Exception;}
    private synchronized void execute(Operation operation,String success){
        if(busy){status(false,"A content update is already running.",false);return;}busy=true;
        worker.execute(()->{
            try{boolean changed=operation.run();if(changed)activity.getApplicationContext().sendBroadcast(new Intent(changeAction).setPackage(activity.getPackageName()),"org.kahns.permission.SHARED_CONTENT");status(true,changed?success:"This content is already installed.",changed);}
            catch(Exception error){status(false,error.getMessage()==null?"Content was not changed.":error.getMessage(),false);}
            finally{synchronized(ContentController.this){busy=false;}}
        });
    }
    private void status(boolean ok,String message,boolean reload){activity.runOnUiThread(()->{
        if(activity.isFinishing()||activity.isDestroyed())return;
        try{JSONObject result=new JSONObject().put("ok",ok).put("message",message).put("reload",reload);
            web.evaluateJavascript("window.dispatchEvent(new CustomEvent('shared-content-status',{detail:"+result.toString()+"}))",null);
        }catch(Exception ignored){}
        Toast.makeText(activity,message,Toast.LENGTH_LONG).show();
        if(reload)requestReload();
    });}
    public void close(){try{activity.unregisterReceiver(changed);}catch(IllegalArgumentException ignored){}worker.shutdown();}
}
