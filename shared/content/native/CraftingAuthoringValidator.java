package org.kahns.content;

import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.net.Uri;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.IOException;
import java.util.*;

/** Current CraftEngine authoring contract, checked before an update is activated. */
final class CraftingAuthoringValidator {
    private static void require(boolean value,String message)throws IOException {if(!value)throw new IOException("Invalid crafting content: "+message);}
    private static String text(JSONObject row,String key,int max,boolean empty)throws Exception {
        Object value=row.get(key);require(value instanceof String&&((String)value).length()<=max&&(empty||!((String)value).replaceAll("[\\s\\p{Z}\\uFEFF]", "").isEmpty()),key);return (String)value;
    }
    private static String id(JSONObject row)throws Exception {String value=text(row,"id",240,false);require(!Arrays.asList("__proto__","constructor","prototype").contains(value),"reserved identity");return value;}
    private static long integer(JSONObject row,String key,long minimum,long maximum)throws Exception {long value=ContentValidator.integer(row.get(key),key,maximum);require(value>=minimum,key);return value;}
    private static JSONArray array(JSONObject row,String key,boolean nonempty)throws Exception {Object value=row.get(key);require(value instanceof JSONArray,key+" must be an array");JSONArray result=(JSONArray)value;require(!nonempty||result.length()>0,"empty "+key);return result;}
    private static Set<String> strings(JSONObject row,String key,boolean nonempty,int limit)throws Exception {
        JSONArray array=array(row,key,nonempty);require(array.length()<=limit,key+" too long");Set<String> set=new HashSet<>();for(int n=0;n<array.length();n++){Object value=array.get(n);require(value instanceof String&&!((String)value).replaceAll("[\\s\\p{Z}\\uFEFF]", "").isEmpty()&&set.add((String)value),key+" must contain unique nonempty strings");}return set;
    }
    private static Map<String,JSONObject> index(JSONObject pack,String key,boolean nonempty)throws Exception {JSONArray array=array(pack,key,nonempty);Map<String,JSONObject> rows=new HashMap<>();for(int n=0;n<array.length();n++){JSONObject row=array.getJSONObject(n);String id=id(row);require(!rows.containsKey(id),"duplicate "+key+" "+id);rows.put(id,row);}return rows;}
    private static String source(JSONObject row)throws Exception {String value=text(row,"source_url",12000,false);require(value.startsWith("https://"),"source URL");return value;}
    private static void steps(JSONObject row,String key,int max)throws Exception {
        JSONArray rows=array(row,key,true);require(rows.length()<=max,"too many "+key);for(int n=0;n<rows.length();n++){JSONObject step=rows.getJSONObject(n);require(integer(step,"order",1,max)==n+1,"ordered "+key);text(step,"text",12000,false);}
    }
    static boolean isArmor(JSONObject item) {
        if(item==null||!"dnd-2024".equals(item.optString("ruleset")))return false;
        JSONObject profile=item.optJSONObject("equipment_profile");
        if(profile!=null&&"armor".equals(profile.optString("kind"))&&!"shield".equals(profile.optString("category")))return true;
        return item.optString("catalog_item_id","").matches(".*_(padded-armor|leather-armor|studded-leather-armor|hide-armor|chain-shirt|scale-mail|breastplate|half-plate-armor|ring-mail|chain-mail|splint-armor|plate-armor)(-plus-[123])?$");
    }
    static void validate(JSONObject pack,SQLiteDatabase db)throws Exception {
        require(integer(pack,"schema_version",1,100)==1,"schema version");text(pack,"content_version",160,false);text(pack,"source_catalog_version",160,false);text(pack,"pricing_note",12000,false);require("gp".equals(pack.get("currency")),"currency");
        Map<String,JSONObject> items=index(pack,"items",true),recipes=index(pack,"recipes",true),processes=index(pack,"processes",true),shops=index(pack,"shops",true);
        Map<String,JSONObject> modifications=pack.has("modifications")?index(pack,"modifications",false):new HashMap<>();
        Set<String> catalog=new HashSet<>();try(Cursor c=db.rawQuery("SELECT id FROM items",null)){while(c.moveToNext())catalog.add(c.getString(0));}
        Set<String> offlineKeys=new HashSet<>();Map<String,Set<String>> tags=new HashMap<>();
        for(JSONObject item:items.values()){
            String id=id(item);text(item,"name",12000,false);text(item,"summary",12000,false);text(item,"icon",240,false);text(item,"unit",240,false);tags.put(id,strings(item,"tags",false,1000));source(item);
            require(Arrays.asList("bg3","dnd-2024").contains(item.get("ruleset")),"item ruleset");require(item.has("catalog_item_id")&&(item.isNull("catalog_item_id")||item.get("catalog_item_id") instanceof String&&catalog.contains(item.getString("catalog_item_id"))),"catalog mapping");
            integer(item,"price_cp",0,100000000000L);require(item.has("source_value_cp"),"source value declaration");if(!item.isNull("source_value_cp"))integer(item,"source_value_cp",0,100000000000L);
            require(Arrays.asList("source-list-value","campaign-estimated-appraisal").contains(item.get("price_basis")),"price basis");if(item.has("unit_note"))text(item,"unit_note",12000,false);
            if(item.has("offline_card"))inlineCard(item,catalog);
            if(!item.isNull("catalog_item_id")||item.has("offline_card"))require(offlineKeys.add(item.isNull("catalog_item_id")?id:item.getString("catalog_item_id")),"duplicate offline card identity");
        }
        for(JSONObject process:processes.values()){
            integer(process,"duration_hours",0,1000000000L);text(process,"completion",12000,false);require(process.has("check")&&(process.isNull("check")||process.get("check") instanceof JSONObject),"process check");steps(process,"steps",10000);
        }
        for(JSONObject modification:modifications.values()){
            text(modification,"name",160,false);text(modification,"changes",12000,false);integer(modification,"version",1,1000000000);integer(modification,"duration_hours",1,1000000);integer(modification,"price_delta_cp",0,100000000000L);
            Object weight=modification.get("weight_delta_lb");require(weight instanceof Number&&!Double.isNaN(((Number)weight).doubleValue())&&!Double.isInfinite(((Number)weight).doubleValue())&&((Number)weight).doubleValue()>=0&&((Number)weight).doubleValue()<=10000,"modification weight");
            Set<String> compatible=strings(modification,"compatible_item_ids",true,items.size());for(String target:compatible)require(isArmor(items.get(target)),"modification requires compatible armor "+target);
            strings(modification,"requirements",false,1000);String primary=source(modification);Set<String> sources=strings(modification,"source_urls",true,20);require(sources.contains(primary),"primary modification source");for(String url:sources)require(url.startsWith("https://"),"modification source URL");
            JSONArray inputs=array(modification,"inputs",true);Set<String> used=new HashSet<>();for(int n=0;n<inputs.length();n++){JSONObject input=inputs.getJSONObject(n);String target=text(input,"item_id",240,false);require(items.containsKey(target)&&"dnd-2024".equals(items.get(target).getString("ruleset"))&&used.add(target),"modification inputs");integer(input,"quantity",1,1000000);}
            steps(modification,"steps",30);JSONArray rules=array(modification,"rules",true);require(rules.length()<=30,"modification rule count");for(int n=0;n<rules.length();n++){JSONObject rule=rules.getJSONObject(n);text(rule,"title",160,false);text(rule,"text",12000,false);}
        }
        Map<String,Set<String>> dependencies=new HashMap<>();for(String item:items.keySet())dependencies.put(item,new HashSet<>());
        for(JSONObject recipe:recipes.values()){
            String ruleset=text(recipe,"ruleset",160,false);require(Arrays.asList("bg3","dnd-2024").contains(ruleset),"recipe ruleset");text(recipe,"name",12000,false);text(recipe,"category",12000,false);String process=text(recipe,"process_id",240,false);require(processes.containsKey(process),"missing recipe process");source(recipe);strings(recipe,"requirements",false,1000);integer(recipe,"version",1,1000000000);text(recipe,"changes",12000,true);require(recipe.get("physical_materials_required") instanceof Boolean,"physical material policy");
            JSONArray inputs=array(recipe,"inputs",false),outputs=array(recipe,"outputs",true);Set<String> needed=new HashSet<>(),produced=new HashSet<>();
            for(String role:new String[]{"inputs","outputs"}){
                JSONArray rows=recipe.getJSONArray(role);for(int n=0;n<rows.length();n++){JSONObject row=rows.getJSONObject(n);integer(row,"quantity",1,1000000);require(row.has("item_id")!=row.has("tag"),"ambiguous component");
                    if(row.has("item_id")){String target=text(row,"item_id",240,false);require(items.containsKey(target)&&ruleset.equals(items.get(target).getString("ruleset")),"cross-ruleset/missing component");if(role.equals("inputs"))needed.add(target);else require(produced.add(target),"duplicate output");}
                    else{require(role.equals("inputs"),"wildcard output");String tag=text(row,"tag",240,false);int choices=0;for(JSONObject candidate:items.values())if(ruleset.equals(candidate.getString("ruleset"))&&tags.get(candidate.getString("id")).contains(tag)){needed.add(candidate.getString("id"));choices++;}require(choices>0,"empty wildcard");}
                }
            }
            if(ruleset.equals("dnd-2024")&&inputs.length()==0)require(recipe.getBoolean("physical_materials_required"),"zero-expense recipe requires physical material approval");
            for(String output:produced)dependencies.get(output).addAll(needed);
        }
        Set<String> visited=new HashSet<>(),active=new HashSet<>();for(String item:items.keySet())visit(item,dependencies,visited,active);
        for(JSONObject shop:shops.values()){
            text(shop,"name",12000,false);text(shop,"region",12000,false);text(shop,"description",12000,false);strings(shop,"tags",true,1000);integer(shop,"core_quantity",1,1000000);
            if(shop.has("price_multiplier")){Object multiplier=shop.get("price_multiplier");require(multiplier instanceof Number&&!Double.isNaN(((Number)multiplier).doubleValue())&&!Double.isInfinite(((Number)multiplier).doubleValue())&&((Number)multiplier).doubleValue()>0,"shop multiplier");}
        }
    }
    private static final class Frame {final String id;final Iterator<String> children;Frame(String id,Set<String> children){this.id=id;this.children=children.iterator();}}
    private static void visit(String id,Map<String,Set<String>> dependency,Set<String> visited,Set<String> active)throws Exception {
        if(visited.contains(id))return;ArrayDeque<Frame> stack=new ArrayDeque<>();active.add(id);stack.push(new Frame(id,dependency.get(id)));
        while(!stack.isEmpty()){Frame frame=stack.peek();if(frame.children.hasNext()){String child=frame.children.next();require(!active.contains(child),"recursive crafting cycle "+child);if(!visited.contains(child)){active.add(child);stack.push(new Frame(child,dependency.get(child)));}}
            else{stack.pop();active.remove(frame.id);visited.add(frame.id);}
        }
    }
    private static Set<String> keys(JSONObject row){Set<String> result=new HashSet<>();Iterator<String> keys=row.keys();while(keys.hasNext())result.add(keys.next());return result;}
    private static void inlineCard(JSONObject item,Set<String> catalog)throws Exception {
        require(item.isNull("catalog_item_id")&&!catalog.contains(item.getString("id")),"local offline card identity");JSONObject card=item.getJSONObject("offline_card");require(keys(card).equals(new HashSet<>(Arrays.asList("sections","source_urls","provenance"))),"inline card fields");
        JSONArray sections=array(card,"sections",true);Set<String> titles=new HashSet<>();for(int n=0;n<sections.length();n++){JSONObject section=sections.getJSONObject(n);require(keys(section).equals(new HashSet<>(Arrays.asList("title","text"))),"inline section fields");String title=text(section,"title",12000,false).trim();text(section,"text",12000,false);require(titles.add(title)&&!Arrays.asList("Provenance","Standard guide price","Crafttable availability").contains(title),"inline section title");}
        for(String value:strings(card,"source_urls",true,1000)){Uri uri=Uri.parse(value);require("https".equals(uri.getScheme())&&uri.getHost()!=null&&uri.getUserInfo()==null&&!value.matches(".*\\s.*"),"inline source URL");}
        JSONObject provenance=card.getJSONObject("provenance");require(keys(provenance).equals(new HashSet<>(Arrays.asList("kind","base_catalog_id","changes"))),"inline provenance fields");String kind=text(provenance,"kind",160,false);require(Arrays.asList("tabletop-reskin","homebrew-design","published-equipment").contains(kind),"inline provenance kind");
        require(provenance.has("base_catalog_id")&&(provenance.isNull("base_catalog_id")||provenance.get("base_catalog_id") instanceof String&&catalog.contains(provenance.getString("base_catalog_id"))),"inline base identity");require(!kind.equals("tabletop-reskin")||!provenance.isNull("base_catalog_id"),"reskin requires source identity");text(provenance,"changes",12000,false);
    }
}
