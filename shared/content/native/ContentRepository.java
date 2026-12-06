package org.kahns.content;

import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.net.Uri;
import android.os.Bundle;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** Immutable content snapshots. Player preferences and inventory never live here. */
public final class ContentRepository {
    private static final Map<String,ContentRepository> INSTANCES = new HashMap<>();
    private static final long MAX_DB = 256L*1024*1024, MAX_PACK = 128L*1024*1024;
    private final Context context;
    private final ContentPointer prefs;
    private final File root;
    private SQLiteDatabase database;
    private String openHash;
    private JSONObject activeManifest;
    private String recovery = "";
    private final Map<SQLiteDatabase,Integer> leases=new IdentityHashMap<>();
    private final Set<SQLiteDatabase> retired=Collections.newSetFromMap(new IdentityHashMap<SQLiteDatabase,Boolean>());
    public static final class ReadLease implements AutoCloseable {
        private final ContentRepository owner;private final SQLiteDatabase database;private boolean closed;
        private ReadLease(ContentRepository owner,SQLiteDatabase database){this.owner=owner;this.database=database;}
        public SQLiteDatabase database(){return database;}
        @Override public void close(){synchronized(owner){if(!closed){closed=true;int remaining=owner.leases.get(database)-1;if(remaining==0){owner.leases.remove(database);if(owner.retired.remove(database))database.close();}else owner.leases.put(database,remaining);}}}
    }
    public synchronized ReadLease readLease()throws Exception {ensure();leases.put(database,leases.containsKey(database)?leases.get(database)+1:1);return new ReadLease(this,database);}
    private void retire(SQLiteDatabase prior){if(prior==null||!prior.isOpen())return;if(leases.containsKey(prior))retired.add(prior);else prior.close();}

    public static synchronized ContentRepository get(Context context) {
        Context app=context.getApplicationContext();
        String key=app.getPackageName();
        ContentRepository value=INSTANCES.get(key);
        if(value==null){value=new ContentRepository(app);INSTANCES.put(key,value);}
        return value;
    }
    private ContentRepository(Context context) {
        this.context=context;
        root=new File(context.getNoBackupFilesDir(),"shared-content");
        prefs=new ContentPointer(new File(root,"active.json"));
        File[] abandoned=root.listFiles();if(abandoned!=null)for(File file:abandoned)if(file.getName().matches("install-[0-9a-f-]{36}"))remove(file);
    }
    private static String read(InputStream in,long limit)throws IOException {
        ByteArrayOutputStream out=new ByteArrayOutputStream();copy(in,out,limit);return out.toString("UTF-8");
    }
    private static void copy(InputStream in,OutputStream out,long limit)throws IOException {
        byte[] b=new byte[65536];long total=0;int n;
        while((n=in.read(b))!=-1){total+=n;if(total>limit)throw new IOException("Content file exceeds its size limit.");out.write(b,0,n);}
    }
    private static void write(File file,String text)throws IOException {
        try(FileOutputStream out=new FileOutputStream(file)){out.write(text.getBytes("UTF-8"));out.getFD().sync();}
    }
    private static JSONObject json(File file)throws Exception {
        try(InputStream in=new FileInputStream(file)){return new JSONObject(read(in,4L*1024*1024));}
    }
    private static String hash(File file)throws Exception {
        MessageDigest digest=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new FileInputStream(file)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)digest.update(b,0,n);}
        StringBuilder out=new StringBuilder();for(byte v:digest.digest())out.append(String.format(Locale.ROOT,"%02x",v&255));return out.toString();
    }
    private static void remove(File file) {
        File[] children=file.listFiles();if(children!=null)for(File child:children)remove(child);file.delete();
    }
    private void trimSnapshots(){
        Set<String> leased=new HashSet<>();Set<String> keep=new HashSet<>();keep.add(prefs.getString("active",""));keep.add(prefs.getString("previous",""));
        for(SQLiteDatabase db:leases.keySet()){String id=new File(db.getPath()).getParentFile().getName();keep.add(id);leased.add(id);}
        File[] files=root.listFiles();if(files==null)return;
        for(File file:files){String name=file.getName();if(name.matches("[a-f0-9]{64}")&&!keep.contains(name))remove(file);
            else if(name.matches("invalid-[a-f0-9]{64}-[0-9a-f-]{36}")&&!leased.contains(name.substring(8,72)))remove(file);
        }
    }
    private static void manifestCheck(JSONObject manifest)throws Exception {
        if(!Boolean.FALSE.equals(manifest.get("user_state_included")))throw new IOException("Content packs must not include player state.");
        if(ContentValidator.integer(manifest.get("schema_version"),"schema_version",100)!=1||ContentValidator.integer(manifest.get("engine_contract"),"engine_contract",100)!=1)throw new IOException("This content needs a different app/database version.");
        if(!"kahns-content.db".equals(manifest.getString("database"))||!manifest.getString("database_sha256").matches("[a-f0-9]{64}"))throw new IOException("Invalid content identity.");
        long bytes=ContentValidator.integer(manifest.get("bytes"),"bytes",MAX_DB);if(bytes<1)throw new IOException("Invalid content size.");
        if(!(manifest.get("content_version") instanceof String)||!manifest.getString("content_version").matches("[A-Za-z0-9][A-Za-z0-9._-]{0,159}"))throw new IOException("Invalid content version.");
    }
    private File folder(String id)throws IOException {
        if(id==null||!id.matches("[a-f0-9]{64}"))throw new IOException("Invalid stored content identity.");
        return new File(root,id);
    }
    private static SQLiteDatabase checkedDatabase(File file,JSONObject manifest)throws Exception {
        manifestCheck(manifest);
        if(file.length()!=manifest.getLong("bytes")||!hash(file).equals(manifest.getString("database_sha256")))throw new IOException("Content checksum failed. The active data was not changed.");
        SQLiteDatabase db=SQLiteDatabase.openDatabase(file.getPath(),null,SQLiteDatabase.OPEN_READONLY);
        try {
            if(db.getVersion()!=1)throw new IOException("Unsupported database schema.");
            try(Cursor c=db.rawQuery("PRAGMA integrity_check",null)){if(!c.moveToFirst()||!"ok".equals(c.getString(0)))throw new IOException("Content database integrity check failed.");}
            try(Cursor c=db.rawQuery("PRAGMA foreign_key_check",null)){if(c.moveToFirst())throw new IOException("Content has broken item references.");}
            for(String table:new String[]{"items","item_cards","item_prices","content_documents","content_item_mappings","content_crafting_items","content_recipes","content_processes","content_shops","content_item_values"})
                try(Cursor c=db.rawQuery("SELECT 1 FROM "+table+" LIMIT 1",null)){if(!c.moveToFirst())throw new IOException("Content is missing required "+table+" records.");}
            for(String path:new String[]{"manifest.json","sources.json","entities.json","web/crafting.json","web/crafting-recipes.json","web/item-details.json","web/merchants.json"})
                if(document(db,path)==null)throw new IOException("Content is missing "+path);
            String first=document(db,"web/crafting.json"),second=document(db,"web/crafting-recipes.json");
            if(!first.equals(second))throw new IOException("The two app content views disagree.");
            ContentValidator.validate(db,manifest);
            return db;
        } catch(Exception error){db.close();throw error;}
    }
    static String document(SQLiteDatabase db,String path)throws Exception {
        long length;String expected;
        try(Cursor c=db.rawQuery("SELECT length(payload),sha256 FROM content_documents WHERE path=?",new String[]{path})){
            if(!c.moveToFirst())return null;length=c.getLong(0);expected=c.getString(1);
        }
        if(length<0||length>8L*1024*1024)throw new IOException("Content document is too large: "+path);
        StringBuilder text=new StringBuilder((int)Math.min(length,1024*1024));
        // SQLite substr offsets count codepoints, unlike Java's UTF-16 length.
        for(long offset=1;offset<=length;offset+=131072){
            try(Cursor c=db.rawQuery("SELECT substr(payload,?,131072) FROM content_documents WHERE path=?",new String[]{Long.toString(offset),path})){
                if(!c.moveToFirst())throw new IOException("Content document disappeared: "+path);text.append(c.getString(0));
            }
        }
        String value=text.toString();byte[] utf8=value.getBytes("UTF-8");if(utf8.length>16*1024*1024)throw new IOException("Content document exceeds its UTF-8 limit: "+path);
        MessageDigest digest=MessageDigest.getInstance("SHA-256");byte[] bytes=digest.digest(utf8);StringBuilder actual=new StringBuilder();for(byte v:bytes)actual.append(String.format(Locale.ROOT,"%02x",v&255));
        if(!actual.toString().equals(expected))throw new IOException("Content document checksum failed: "+path);return value;
    }
    private static JSONObject contract(SQLiteDatabase db)throws Exception {
        JSONObject out=new JSONObject();
        for(String table:new String[]{"items","content_crafting_items","content_recipes","content_processes","content_shops","content_modifications"}){
            JSONObject rows=new JSONObject();String columns="id";
            if(table.equals("items")||table.equals("content_recipes"))columns+=",ruleset";
            if(table.equals("content_crafting_items"))columns+=",ruleset,unit,catalog_item_id";
            try(Cursor c=db.rawQuery("SELECT "+columns+" FROM "+table,null)){
                while(c.moveToNext()){JSONArray values=new JSONArray();for(int i=1;i<c.getColumnCount();i++)values.put(c.isNull(i)?JSONObject.NULL:c.getString(i));
                    if(table.equals("content_crafting_items"))try(Cursor definition=db.rawQuery("SELECT definition_json FROM content_crafting_items WHERE id=?",new String[]{c.getString(0)})){if(!definition.moveToFirst())throw new IOException("Missing crafting compatibility definition.");values.put(CraftingAuthoringValidator.isArmor(new JSONObject(definition.getString(0))));}
                    rows.put(c.getString(0),values);}
            }
            out.put(table,rows);
        }
        return out;
    }
    private static void compatible(JSONObject oldContract,SQLiteDatabase candidate)throws Exception {
        JSONObject proposed=contract(candidate);
        for(Iterator<String> tables=oldContract.keys();tables.hasNext();){String table=tables.next();JSONObject prior=oldContract.getJSONObject(table),next=proposed.getJSONObject(table);
            for(Iterator<String> ids=prior.keys();ids.hasNext();){String id=ids.next();
                if(!next.has(id)||!prior.getJSONArray(id).toString().equals(next.getJSONArray(id).toString()))throw new IOException("Content would remove or change an existing identity, ruleset or unit: "+id+". Your content and saves were not changed.");
            }
        }
    }
    private synchronized void ensure()throws Exception {
        if(database!=null&&database.isOpen())return;
        if(!root.isDirectory()&&!root.mkdirs())throw new IOException("Content storage is unavailable.");
        String selected=prefs.getString("active","");
        if(!selected.isEmpty()){
            try{open(selected);adoptPackagedUpdate(selected);return;}catch(Exception broken){recovery="The selected content could not be verified. ";}
            String previous=prefs.getString("previous","");
            if(!previous.isEmpty()){
                SQLiteDatabase fallback=null;
                try{File dir=folder(previous);JSONObject manifest=json(new File(dir,"content-manifest.json"));if(!previous.equals(manifest.getString("database_sha256")))throw new IOException("Stored content directory and manifest disagree.");fallback=checkedDatabase(new File(dir,"kahns-content.db"),manifest);
                    File priorContract=new File(folder(selected),"compatibility.json");if(!priorContract.isFile())throw new IOException("Cannot safely recover without the prior identity contract.");compatible(json(priorContract),fallback);
                    if(!prefs.edit().putString("active",previous).putString("previous",selected).commit())throw new IOException("Could not restore previous content pointer.");database=fallback;openHash=previous;activeManifest=manifest;recovery+="The compatible previous content was restored.";return;
                }catch(Exception error){if(fallback!=null)fallback.close();}
            }
            throw new IOException(recovery+"Import the same or an additive verified content pack to repair it. Your player saves remain separate.");
        }
        JSONObject bundled=bundledManifest();
        try(InputStream in=context.getAssets().open("shared-content.zip")){install(in,false,bundled);}
    }
    private JSONObject bundledManifest()throws Exception {
        try(InputStream in=context.getAssets().open("shared-content-manifest.json")){JSONObject value=new JSONObject(read(in,1024*1024));manifestCheck(value);return value;}
    }
    private void adoptPackagedUpdate(String selected) {
        try{
            JSONObject bundled=bundledManifest();String next=bundled.getString("database_sha256"),prior=prefs.getString("bundled","");
            if(!next.equals(prior)&&selected.equals(prior))try(InputStream in=context.getAssets().open("shared-content.zip")){install(in,true,bundled);}
            if(!next.equals(prior)&&!prefs.edit().putString("bundled",next).commit())throw new IOException("Could not record bundled content version.");
        }catch(Exception error){recovery="The existing verified content was kept. The bundled update was not applied: "+error.getMessage();}
    }
    private void open(String id)throws Exception {
        File dir=folder(id);JSONObject manifest=json(new File(dir,"content-manifest.json"));if(!id.equals(manifest.getString("database_sha256")))throw new IOException("Stored content identity differs from its directory.");SQLiteDatabase next=checkedDatabase(new File(dir,"kahns-content.db"),manifest);
        retire(database);database=next;openHash=id;activeManifest=manifest;
    }
    public synchronized SQLiteDatabase database()throws Exception {ensure();return database;}
    public synchronized String readDocument(String path)throws Exception {ensure();return document(database,path);}
    public synchronized JSONObject manifest()throws Exception {ensure();return new JSONObject(activeManifest.toString());}
    public synchronized String fingerprint()throws Exception {ensure();return openHash;}
    public synchronized File activePack()throws Exception {ensure();return new File(folder(openHash),"kahns-content.zip");}
    public synchronized JSONObject info()throws Exception {
        JSONObject out=manifest();out.put("bundled_content_hash",bundledManifest().getString("database_sha256"));out.put("using_bundled",openHash.equals(bundledManifest().getString("database_sha256")));out.put("previous_available",!prefs.getString("previous","").isEmpty());out.put("recovery_notice",recovery);return out;
    }
    /** The caller explicitly chose this local or same-signed companion pack. */
    public synchronized boolean install(InputStream source,boolean checkCurrent)throws Exception {return install(source,checkCurrent,null);}
    private synchronized boolean install(InputStream source,boolean checkCurrent,JSONObject expected)throws Exception {
        if(!root.isDirectory()&&!root.mkdirs())throw new IOException("Content storage is unavailable.");
        File stage=new File(root,"install-"+UUID.randomUUID().toString());if(!stage.mkdir())throw new IOException("Content staging is unavailable.");
        SQLiteDatabase candidate=null;boolean retained=false,repaired=false;
        try {
            File pack=new File(stage,"kahns-content.zip");try(FileOutputStream out=new FileOutputStream(pack)){copy(source,out,MAX_PACK);out.getFD().sync();}
            Set<String> seen=new HashSet<>();
            try(ZipInputStream zip=new ZipInputStream(new FileInputStream(pack))){ZipEntry entry;while((entry=zip.getNextEntry())!=null){String name=entry.getName();
                if(entry.isDirectory()||!(name.equals("kahns-content.db")||name.equals("content-manifest.json"))||!seen.add(name))throw new IOException("Content archive contains unexpected or duplicate files.");
                try(FileOutputStream out=new FileOutputStream(new File(stage,name))){copy(zip,out,name.endsWith(".db")?MAX_DB:1024*1024);out.getFD().sync();}
            }}
            if(seen.size()!=2)throw new IOException("Content archive is incomplete.");
            JSONObject manifest=json(new File(stage,"content-manifest.json"));if(expected!=null&&!ContentValidator.same(expected,manifest))throw new IOException("The bundled content manifest and pack differ.");candidate=checkedDatabase(new File(stage,"kahns-content.db"),manifest);String next=manifest.getString("database_sha256");
            String active=prefs.getString("active","");
            if(checkCurrent&&!active.isEmpty()&&!active.equals(next)){
                JSONObject currentContract;
                try{currentContract=contract(database());}catch(Exception broken){File saved=new File(folder(active),"compatibility.json");if(!saved.isFile())throw broken;currentContract=json(saved);}
                compatible(currentContract,candidate);
            }
            write(new File(stage,"compatibility.json"),contract(candidate).toString());candidate.close();candidate=null;
            File target=folder(next);
            if(target.exists()){
                SQLiteDatabase existing=null;
                try{JSONObject saved=json(new File(target,"content-manifest.json"));if(!next.equals(saved.getString("database_sha256")))throw new IOException("Stored content identity differs from its directory.");existing=checkedDatabase(new File(target,"kahns-content.db"),saved);existing.close();remove(stage);stage=null;}
                catch(Exception corrupt){repaired=true;if(existing!=null&&existing.isOpen())existing.close();File quarantine=new File(root,"invalid-"+next+"-"+UUID.randomUUID());if(!target.renameTo(quarantine))throw new IOException("Could not isolate damaged content.");if(!stage.renameTo(target)){quarantine.renameTo(target);throw new IOException("Could not finalize repaired content.");}retained=true;}
            }else{if(next.equals(active))repaired=true;if(!stage.renameTo(target))throw new IOException("Could not finalize content.");retained=true;}
            ContentPointer.Editor edit=prefs.edit().putString("active",next);
            if(expected!=null)edit.putString("bundled",next);
            if(!active.isEmpty()&&!active.equals(next))edit.putString("previous",active);
            if(!edit.commit())throw new IOException("Could not activate content. The prior content remains selected.");
            retire(database);database=null;open(next);recovery="";trimSnapshots();return !next.equals(active)||repaired;
        } finally {if(candidate!=null&&candidate.isOpen())candidate.close();if(stage!=null&&stage.exists()&&!retained)remove(stage);}
    }
    public synchronized boolean installBundled()throws Exception {
        JSONObject bundled=bundledManifest();try(InputStream in=context.getAssets().open("shared-content.zip")){return install(in,true,bundled);}
    }
    public synchronized boolean rollback()throws Exception {
        ensure();String previous=prefs.getString("previous","");if(previous.isEmpty())throw new IOException("No previous verified content is available.");
        File dir=folder(previous);JSONObject manifest=json(new File(dir,"content-manifest.json"));if(!previous.equals(manifest.getString("database_sha256")))throw new IOException("Stored previous content identity differs from its directory.");SQLiteDatabase candidate=checkedDatabase(new File(dir,"kahns-content.db"),manifest);
        try{compatible(contract(database),candidate);}finally{candidate.close();}
        String current=openHash;if(!prefs.edit().putString("active",previous).putString("previous",current).commit())throw new IOException("Could not select previous content.");
        retire(database);database=null;open(previous);trimSnapshots();return true;
    }
    public static String otherPackage(Context c){return c.getPackageName().equals("org.completeguide.armory")?"org.kahns.crafttable":"org.completeguide.armory";}
    public JSONObject peerManifest(String packageName)throws Exception {
        android.content.pm.ProviderInfo owner=context.getPackageManager().resolveContentProvider(packageName+".content",0);
        if(owner==null||!packageName.equals(owner.packageName)||context.getPackageManager().checkSignatures(context.getPackageName(),owner.packageName)!=android.content.pm.PackageManager.SIGNATURE_MATCH)throw new IOException("Install the same-signed shared-content companion update first.");
        Bundle result=context.getContentResolver().call(Uri.parse("content://"+packageName+".content"),"manifest",null,null);
        if(result==null||!result.containsKey("manifest"))throw new IOException("The companion needs the shared-data update.");return new JSONObject(result.getString("manifest"));
    }
    public boolean compatiblePeer(String packageName) {
        try{return fingerprint().equals(peerManifest(packageName).getString("database_sha256"));}catch(Exception error){return false;}
    }
    public JSONObject infoWithPeer()throws Exception {
        JSONObject out=info();JSONObject peer=new JSONObject();
        try{JSONObject manifest=peerManifest(otherPackage(context));peer.put("manifest",manifest);peer.put("compatible",fingerprint().equals(manifest.getString("database_sha256")));}
        catch(Exception error){peer.put("compatible",false);peer.put("error","Install the shared-data companion update to synchronize content.");}
        out.put("companion",peer);return out;
    }
    public boolean syncFromPeer()throws Exception {
        String peer=otherPackage(context);peerManifest(peer);
        try(InputStream in=context.getContentResolver().openInputStream(Uri.parse("content://"+peer+".content/pack"))){if(in==null)throw new IOException("Companion content is unavailable.");return install(in,true);}
    }
    public synchronized JSONObject item(String id)throws Exception {
        ensure();try(Cursor row=database.rawQuery("SELECT i.data_json,p.price_json FROM items i JOIN item_prices p ON p.item_id=i.id WHERE i.id=?",new String[]{id})){
            if(!row.moveToFirst())return new JSONObject();return decorateItem(new JSONObject(row.getString(0)),new JSONObject(row.getString(1)));
        }
    }
    /** Merge derived contracts without rewriting frozen source JSON. */
    public synchronized JSONObject decorateItem(JSONObject item,JSONObject price)throws Exception {
        ensure();String id=item.getString("id");JSONObject value=new JSONObject();
        try(Cursor c=database.rawQuery("SELECT ruleset,unit,quote_status,effective_value_cp,min_value_cp,max_value_cp,basis,magic_status,rarity_mode FROM content_item_values WHERE item_id=?",new String[]{id})){
            if(c.moveToFirst()){
                String[] names={"ruleset","unit","quote_status","effective_value_cp","min_value_cp","max_value_cp","basis","magic_status","rarity_mode"};
                for(int n=0;n<names.length;n++)value.put(names[n],c.isNull(n)?JSONObject.NULL:(n>=3&&n<=5?c.getLong(n):c.getString(n)));
                price.put("quote_status",value.getString("quote_status"));price.put("standard_base_value_cp",value.get("effective_value_cp"));price.put("standard_value_cp",value.get("effective_value_cp"));
                if("requires_variant".equals(value.getString("quote_status"))){
                    item.put("magic","magical".equals(value.optString("magic_status")));item.put("rarity","Varies");
                    JSONArray tags=new JSONArray();try(Cursor t=database.rawQuery("SELECT tag FROM effective_tags WHERE item_id=? ORDER BY tag",new String[]{id})){while(t.moveToNext())tags.put(t.getString(0));}item.put("tags",tags);
                    JSONArray variants=new JSONArray();
                    try(Cursor v=database.rawQuery("SELECT id,name,rarity,profile_json,value_cp,valuation_basis,source_refs_json FROM item_variants WHERE parent_item_id=? ORDER BY value_cp,id",new String[]{id})){
                        while(v.moveToNext())variants.put(new JSONObject().put("id",v.getString(0)).put("name",v.getString(1)).put("rarity",v.getString(2)).put("profile",new JSONObject(v.getString(3))).put("value_cp",v.isNull(4)?JSONObject.NULL:v.getLong(4)).put("valuation_basis",v.getString(5)).put("source_refs",new JSONArray(v.getString(6))));
                    }
                    price.put("variants",variants);price.put("min_value_cp",value.get("min_value_cp"));price.put("max_value_cp",value.get("max_value_cp"));
                }
            }
        }
        item.put("market_price",price);item.put("content_value",value);return item;
    }
    public synchronized JSONObject mappedItem(String canonical)throws Exception {
        ensure();try(Cursor c=database.rawQuery("SELECT definition_json FROM content_crafting_items WHERE catalog_item_id=?",new String[]{canonical})){
            if(c.moveToFirst())return new JSONObject(c.getString(0));
        }
        throw new IOException("This item is not supported by the installed crafting pack.");
    }
    public synchronized boolean supportsLegacyTransfer(String canonical,String ruleset) {
        try{return ruleset.equals(mappedItem(canonical).getString("ruleset"));}catch(Exception error){return false;}
    }
}
