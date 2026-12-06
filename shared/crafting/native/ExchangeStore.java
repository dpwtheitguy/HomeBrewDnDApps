package org.kahns.crafting;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import org.kahns.content.ContentRepository;
import org.kahns.content.ContentValidator;
import org.json.JSONArray;
import org.json.JSONObject;

/** Durable transport inbox. Inventory accounting remains in the owning app. */
public final class ExchangeStore {
    private final Activity activity;
    private final String self;
    private final SharedPreferences prefs;
    public ExchangeStore(Activity activity, String self) {
        this.activity = activity;
        this.self = self;
        prefs = activity.getSharedPreferences("crafting-exchange-v1", 0);
    }
    public static String packageName(String app) {
        return "armory".equals(app) ? "org.completeguide.armory" : "org.kahns.crafttable";
    }
    public boolean installed(String app) {
        try {
            String target=packageName(app);
            int code=activity.getPackageManager().getPackageInfo(target,0).versionCode;
            return code >= ("armory".equals(app)?392:8)&&activity.getPackageManager().checkSignatures(activity.getPackageName(),target)==android.content.pm.PackageManager.SIGNATURE_MATCH;
        }catch(Exception error){return false;}
    }
    public boolean available(String app) {
        return installed(app)&&ContentRepository.get(activity).compatiblePeer(packageName(app));
    }
    public JSONObject validate(String text, boolean incoming) throws Exception {
        if (text == null || text.length() > 4096) throw new Exception("Invalid transfer size.");
        JSONObject row = new JSONObject(text);
        if (!"kahns-item-transfer".equals(row.getString("type")) || !(row.get("version") instanceof Number) || row.getDouble("version") != 1d) throw new Exception("Unsupported transfer.");
        String source = row.getString("source"), destination = row.getString("destination");
        if (!("armory".equals(source) || "crafttable".equals(source)) || !("armory".equals(destination) || "crafttable".equals(destination)) || source.equals(destination)) throw new Exception("Invalid transfer route.");
        if (!self.equals(row.getString(incoming ? "destination" : "source"))) throw new Exception("This transfer belongs to another app.");
        if(!(row.get("id") instanceof String)||!(row.get("catalog_item_id") instanceof String))throw new Exception("Invalid transfer identity type.");
        String id = row.getString("id"), item = row.getString("catalog_item_id");
        if (!id.matches("[A-Za-z0-9:._-]{8,160}") || item.length() < 2 || item.length() > 250) throw new Exception("Invalid transfer identity.");
        Object quantity = row.get("quantity");
        if (!(quantity instanceof Number) || row.getDouble("quantity") != row.getInt("quantity") || row.getInt("quantity") < 1 || row.getInt("quantity") > 1000000) throw new Exception("Invalid transfer quantity.");
        if (!("bg3".equals(row.getString("ruleset")) || "dnd-2024".equals(row.getString("ruleset")))) throw new Exception("Unsupported ruleset.");
        ContentRepository repository=ContentRepository.get(activity);
        if(!repository.supportsLegacyTransfer(item,row.getString("ruleset")))throw new Exception("This item or ruleset is not supported by the installed shared content.");
        // Historical v1 receipts remain usable. Their canonical mapping/unit is
        // protected by additive updates; the native sender stamps a COPY on resend.
        if(row.has("content_hash")) {
            Object fingerprint=row.get("content_hash");
            if(!(fingerprint instanceof String)||!((String)fingerprint).matches("[a-f0-9]{64}"))throw new Exception("Invalid content identity in this receipt.");
            if(!repository.fingerprint().equals(fingerprint)&&(incoming||!knownSentReceipt(row)))throw new Exception("Shared content versions differ. Synchronize both apps before accepting or resending this receipt.");
        }
        return row;
    }
    private static boolean sameReceipt(JSONObject first,JSONObject second)throws Exception {
        JSONObject a=new JSONObject(first.toString()),b=new JSONObject(second.toString());
        a.remove("content_hash");b.remove("content_hash");return ContentValidator.same(a,b);
    }
    private boolean knownSentReceipt(JSONObject row) {
        try {
            JSONObject saved=null;
            if("armory".equals(self)) {
                JSONObject bag=new JSONObject(activity.getSharedPreferences("workshop-bag-v1",0).getString("state","{}"));
                JSONObject sent=bag.optJSONObject("sent");if(sent!=null)saved=sent.optJSONObject(row.getString("id"));
            } else {
                JSONObject state=new JSONObject(activity.getSharedPreferences("workshop-v1",0).getString("state","{}"));
                JSONArray transfers=state.optJSONArray("transfers");
                if(transfers!=null)for(int i=0;i<transfers.length();i++){JSONObject receipt=transfers.getJSONObject(i);if("sent".equals(receipt.optString("direction"))&&row.getString("id").equals(receipt.optString("id")))saved=receipt.getJSONObject("envelope");}
            }
            if(saved==null)return false;
            return sameReceipt(row,saved);
        }catch(Exception error){return false;}
    }
    public synchronized String queue(String text) {
        try {
            JSONObject row = validate(text, true);
            String id = row.getString("id");
            if (prefs.contains("accepted:" + id)) return "This receipt was already accepted.";
            if (prefs.contains("pending:" + id)) {
                JSONObject original=new JSONObject(prefs.getString("pending:"+id,"{}"));
                if(!sameReceipt(original,row))return "Receipt identity conflict.";
                return ""; // Keep original pending bytes, including historical metadata.
            }
            if (!prefs.edit().putString("pending:" + id, row.toString()).commit()) return "Unable to save incoming transfer.";
            return "";
        } catch (Exception error) { return error.getMessage(); }
    }
    public synchronized String pending() {
        JSONArray list = new JSONArray();
        for (String key : prefs.getAll().keySet()) {
            if (key.startsWith("pending:")) {
                try { list.put(new JSONObject(prefs.getString(key, "{}"))); } catch (Exception ignored) {}
            }
        }
        return list.toString();
    }
    public synchronized String ack(String id) {
        if (!prefs.contains("pending:" + id) && !prefs.contains("accepted:" + id)) return "Transfer is not in the inbox.";
        return prefs.edit().putBoolean("accepted:" + id, true).remove("pending:" + id).commit() ? "" : "Unable to save receipt.";
    }
    public String dispatch(String text) {
        try {
            JSONObject row = validate(text, false);
            String app = row.getString("destination");
            if (!available(app)) return "Update both apps or synchronize their shared content before transferring. The existing receipt remains available to resend.";
            // Missing hashes belong to older durable journals. Enrich only this
            // transport copy; never replace an existing receipt identity.
            row.put("content_hash",ContentRepository.get(activity).fingerprint());
            Intent intent = new Intent("org.kahns.ITEM_TRANSFER");
            intent.setClassName(packageName(app), packageName(app) + ".MainActivity");
            intent.putExtra("kahns_transfer", row.toString());
            intent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            activity.startActivity(intent);
            return "";
        } catch (Exception error) { return "Transfer remains available to resend. " + error.getMessage(); }
    }
}
