package org.kahns.crafttable;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Bundle;
import android.os.Build;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebChromeClient;
import org.kahns.crafting.ExchangeStore;
import org.kahns.content.ContentRepository;
import org.kahns.content.ContentController;
import java.io.ByteArrayInputStream;
import android.widget.Toast;
import org.json.JSONObject;
import java.io.FileNotFoundException;
import java.util.Locale;

public final class MainActivity extends Activity {
    private WebView web;
    private ExchangeStore exchange;
    private ContentRepository content;
    private ContentController contentController;
    private static final String ORIGIN = "https://crafttable.local";
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        content=ContentRepository.get(this);
        exchange = new ExchangeStore(this, "crafttable");
        queueIncoming(getIntent());
        web = new WebView(this);
        contentController=new ContentController(this,web);
        web.setWebChromeClient(new WebChromeClient());
        web.setBackgroundColor(0xff191713);
        WebView.setWebContentsDebuggingEnabled((getApplicationInfo().flags & 2) != 0);
        if (Build.PRODUCT.startsWith("sdk") || Build.HARDWARE.equals("ranchu")) web.setLayerType(android.view.View.LAYER_TYPE_SOFTWARE, null);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.getSettings().setBlockNetworkLoads(true);
        web.addJavascriptInterface(new Bridge(), "Workshop");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, String url) { return true; }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String path = uri.getPath();
                if (!ORIGIN.equals(uri.getScheme() + "://" + uri.getAuthority()) || path == null || path.contains("..") || !path.matches("/[a-zA-Z0-9_/.-]+")) return new WebResourceResponse("text/plain", "UTF-8", null);
                String mime = path.endsWith(".html") ? "text/html" : path.endsWith(".css") ? "text/css" : path.endsWith(".js") ? "application/javascript" : path.endsWith(".json") ? "application/json" : path.endsWith(".svg") ? "image/svg+xml" : "image/png";
                try {
                    if(path.endsWith(".json")||path.endsWith(".svg")||path.endsWith(".txt")||path.endsWith(".md")){
                        String document=content.readDocument("web"+path);return new WebResourceResponse(mime,"UTF-8",document==null?null:new ByteArrayInputStream(document.getBytes("UTF-8")));
                    }
                    return new WebResourceResponse(mime,"UTF-8",getAssets().open("web"+path));
                }
                catch (Exception error) { return new WebResourceResponse("text/plain", "UTF-8", null); }
            }
        });
        setContentView(web);
        web.loadUrl(ORIGIN + "/index.html" + recipeFragment(getIntent()));
    }
    private void queueIncoming(Intent intent) {
        String transfer = intent.getStringExtra("kahns_transfer");
        if (transfer != null) {
            String error = exchange.queue(transfer);
            if (!error.isEmpty()) Toast.makeText(this, error, Toast.LENGTH_LONG).show();
        }
    }
    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent); setIntent(intent); queueIncoming(intent);
        web.evaluateJavascript("window.dispatchEvent(new Event('workshop-transfer'))", null);
        String fragment = recipeFragment(intent);
        if (!fragment.isEmpty()) {
            String id = intent.getData().getLastPathSegment();
            web.evaluateJavascript("(function(){var id=" + JSONObject.quote(id) + ";if(window.openRecipe && typeof engine!=='undefined' && engine){openRecipe(id);}else{location.hash=encodeURIComponent(id);}})()", null);
        }
    }
    private String recipeFragment(Intent intent) {
        Uri uri = intent.getData();
        if (uri != null && "crafttable".equals(uri.getScheme()) && "recipe".equals(uri.getHost())) return "#" + Uri.encode(uri.getLastPathSegment() == null ? "" : uri.getLastPathSegment());
        return "";
    }
    public final class Bridge {
        @JavascriptInterface public String contentInfo(){return contentController.info();}
        @JavascriptInterface public String contentFingerprint(){try{return content.fingerprint();}catch(Exception error){return "";}}
        @JavascriptInterface public void chooseContentPack(){contentController.choose();}
        @JavascriptInterface public void syncContentFromCompanion(){contentController.sync();}
        @JavascriptInterface public void rollbackContent(){contentController.rollback();}
        @JavascriptInterface public void useBundledContent(){contentController.bundled();}

        private final SharedPreferences prefs = getSharedPreferences("workshop-v1", MODE_PRIVATE);
        @JavascriptInterface public String load() { return prefs.getString("state", ""); }
        @JavascriptInterface public synchronized String save(String json, int expectedRevision) {
            try {
                JSONObject incoming = new JSONObject(json);
                if (!(incoming.opt("inventory") instanceof JSONObject) || !(incoming.opt("purchases") instanceof JSONObject) || !(incoming.opt("projects") instanceof org.json.JSONArray)) return "Invalid save collections.";
                if (incoming.optInt("schema_version") == 3 && (!(incoming.opt("equipment_instances") instanceof org.json.JSONArray) || !(incoming.opt("equipment_projects") instanceof org.json.JSONArray))) return "Invalid owned equipment collections.";
                JSONObject current = new JSONObject(prefs.getString("state", "{\"revision\":0}"));
                if (current.optInt("revision") != expectedRevision || incoming.getInt("revision") != expectedRevision + 1) return "The save changed. Reopen Crafttable before continuing.";
                if (json.length() > 2000000) return "This save is too large.";
                return prefs.edit().putString("state", json).commit() ? "" : "Storage is full. Your change was not saved.";
            } catch (Exception error) { return "Unable to save this change."; }
        }
        @JavascriptInterface public String shopDefaults() { return prefs.getString("shop-defaults", "{}"); }
        @JavascriptInterface public synchronized String saveShopDefaults(String json) {
            try {
                if (json.length() > 2048) return "Location defaults are too large.";
                JSONObject value = new JSONObject(json), clean = new JSONObject();
                for (String key : new String[]{"setting_id", "region_id", "settlement_id"}) {
                    Object field=value.opt(key);
                    if (!(field instanceof String) || !((String)field).matches("[A-Za-z0-9:._-]{0,160}")) return "Invalid location defaults.";
                    clean.put(key,field);
                }
                return prefs.edit().putString("shop-defaults", clean.toString()).commit() ? "" : "Unable to save location defaults.";
            } catch(Exception error) { return "Unable to read location defaults."; }
        }
        @JavascriptInterface public boolean canSendToArmory() { return exchange.available("armory"); }
        @JavascriptInterface public String pendingTransfers() { return exchange.pending(); }
        @JavascriptInterface public String ackTransfer(String id) { return exchange.ack(id); }
        @JavascriptInterface public String sendItem(String envelope) { return exchange.dispatch(envelope); }
        @JavascriptInterface public String inspectItem(String id) {
            if (!exchange.installed("armory")) return "Install the updated Arms and Equipment companion to open this item there. Full details remain available here.";
            try {
                Intent intent = new Intent("org.kahns.INSPECT_ITEM");
                intent.setClassName("org.completeguide.armory", "org.completeguide.armory.MainActivity");
                intent.putExtra("kahns_item_id", id);
                intent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
                startActivity(intent); return "";
            } catch (Exception error) { return "Unable to open the companion app."; }
        }
        @JavascriptInterface public String today() { return new java.text.SimpleDateFormat("yyyy-MM-dd", Locale.ROOT).format(new java.util.Date()); }
        @JavascriptInterface public void openSource(String url) {
            Uri uri = Uri.parse(url);
            if (!"https".equals(uri.getScheme()) || uri.getHost() == null || uri.getUserInfo() != null) return;
            runOnUiThread(() -> {
                try { startActivity(new Intent(Intent.ACTION_VIEW, uri)); }
                catch (android.content.ActivityNotFoundException error) { Toast.makeText(MainActivity.this, "A browser is needed to open this source.", Toast.LENGTH_SHORT).show(); }
            });
        }
        @JavascriptInterface public void share(String text) {
            runOnUiThread(() -> {
                Intent send = new Intent(Intent.ACTION_SEND);
                send.setType("text/plain"); send.putExtra(Intent.EXTRA_TEXT, text);
                startActivity(Intent.createChooser(send, "Share Crafttable save"));
            });
        }
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);contentController.result(request,result,data);
    }

    @Override public void onBackPressed() {
        web.evaluateJavascript("window.closeDetail ? closeDetail() : false", result -> {
            if (!"true".equals(result)) finish();
        });
    }
    @Override protected void onDestroy() { contentController.close(); web.destroy(); super.onDestroy(); }
}
