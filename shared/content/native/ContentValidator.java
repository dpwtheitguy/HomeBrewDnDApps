package org.kahns.content;

import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.IOException;
import java.math.BigDecimal;
import java.util.*;

/** Cross-check the exact JSON views the apps consume against normalized rows. */
public final class ContentValidator {
    static long integer(Object value,String label,long max)throws Exception {
        if(!(value instanceof Number)||value instanceof Double||value instanceof Float)throw new IOException("Invalid integer "+label);
        BigDecimal number=new BigDecimal(value.toString());long result=number.longValueExact();
        if(result<0||result>max)throw new IOException("Invalid "+label);return result;
    }
    public static boolean same(Object a,Object b)throws Exception {
        if(a==JSONObject.NULL)a=null;if(b==JSONObject.NULL)b=null;
        if(a==null||b==null)return a==b;
        if(a instanceof JSONObject&&b instanceof JSONObject){JSONObject x=(JSONObject)a,y=(JSONObject)b;if(x.length()!=y.length())return false;for(Iterator<String> it=x.keys();it.hasNext();){String k=it.next();if(!y.has(k)||!same(x.get(k),y.get(k)))return false;}return true;}
        if(a instanceof JSONArray&&b instanceof JSONArray){JSONArray x=(JSONArray)a,y=(JSONArray)b;if(x.length()!=y.length())return false;for(int n=0;n<x.length();n++)if(!same(x.get(n),y.get(n)))return false;return true;}
        if(a instanceof Number&&b instanceof Number)return new BigDecimal(a.toString()).compareTo(new BigDecimal(b.toString()))==0;
        return a.equals(b);
    }
    private static void require(boolean yes,String text)throws IOException {if(!yes)throw new IOException("Content projections disagree: "+text);}
    private static Map<String,JSONObject> index(JSONArray rows)throws Exception {
        Map<String,JSONObject> out=new HashMap<>();for(int i=0;i<rows.length();i++){JSONObject row=rows.getJSONObject(i);String id=row.getString("id");require(!out.containsKey(id),"duplicate "+id);out.put(id,row);}return out;
    }
    private static long count(SQLiteDatabase db,String table){try(Cursor c=db.rawQuery("SELECT count(*) FROM "+table,null)){c.moveToFirst();return c.getLong(0);}}
    private static long countWhere(SQLiteDatabase db,String table,String where){try(Cursor c=db.rawQuery("SELECT count(*) FROM "+table+" WHERE "+where,null)){c.moveToFirst();return c.getLong(0);}}
    private static void count(JSONObject counts,String key,long actual)throws Exception {require(integer(counts.get(key),key,10000000)==actual,"manifest count "+key);}
    static void validate(SQLiteDatabase db,JSONObject manifest)throws Exception {
        long canonicalCount=count(db,"items");
        for(String[] projection:new String[][]{{"item_prices","item_id"},{"item_cards","id"},{"item_search","id"},{"content_item_values","item_id"}}){
            String table=projection[0],id=projection[1];require(count(db,table)==canonicalCount,"canonical projection count "+table);
            try(Cursor c=db.rawQuery("SELECT count(DISTINCT "+id+") FROM "+table,null)){c.moveToFirst();require(c.getLong(0)==canonicalCount,"duplicate/missing projection identities "+table);}
            try(Cursor c=db.rawQuery("SELECT "+id+" FROM "+table+" WHERE "+id+" IS NULL OR "+id+" NOT IN (SELECT id FROM items) LIMIT 1",null)){require(!c.moveToFirst(),"orphan projection identity "+table);}
        }
        for(String table:new String[]{"tags","associations","item_proficiencies"})try(Cursor c=db.rawQuery("SELECT item_id FROM "+table+" WHERE item_id IS NULL OR item_id NOT IN (SELECT id FROM items) LIMIT 1",null)){require(!c.moveToFirst(),"orphan "+table);}
        try(Cursor c=db.rawQuery("SELECT c.id FROM item_cards c JOIN items i ON c.id=i.id JOIN content_item_values v ON v.item_id=i.id WHERE c.name IS NOT i.name OR c.name_key IS NOT i.name_key OR c.source_id IS NOT i.source_id OR c.ruleset IS NOT i.ruleset OR c.type IS NOT i.type OR c.rarity IS NOT (CASE WHEN v.rarity_mode='varies' THEN 'Varies' ELSE i.rarity END) OR c.rarity_key IS NOT (CASE WHEN v.rarity_mode='varies' THEN 'varies' ELSE lower(replace(trim(i.rarity),' ','-')) END) OR c.image_path IS NOT i.image_path LIMIT 1",null)){require(!c.moveToFirst(),"prepared card metadata");}
        JSONObject declared=manifest.getJSONObject("documents");Set<String> actual=new HashSet<>();
        try(Cursor c=db.rawQuery("SELECT path,sha256 FROM content_documents",null)){
            while(c.moveToNext()){
                String path=c.getString(0);require(path.matches("[A-Za-z0-9_/.-]+")&&!path.contains("..")&&!path.startsWith("/")&&(path.endsWith(".json")||path.endsWith(".svg")||path.endsWith(".txt")||path.endsWith(".md")),"invalid document path "+path);
                require(actual.add(path)&&declared.has(path)&&c.getString(1).equals(declared.getString(path)),"manifest document index "+path);
                ContentRepository.document(db,path); // Verifies every UTF-8 payload, not only startup JSON.
            }
        }
        require(actual.size()==declared.length(),"manifest has missing/extra documents");
        try(Cursor images=db.rawQuery("SELECT DISTINCT image_path FROM items",null)){while(images.moveToNext())require(actual.contains("web/"+images.getString(0)),"missing canonical item artwork "+images.getString(0));}
        require(manifest.getJSONArray("unresolved_entity_refs").length()==0,"unresolved entity declaration");
        JSONObject counts=manifest.getJSONObject("counts");count(counts,"documents",actual.size());count(counts,"items",count(db,"items"));count(counts,"crafting_items",count(db,"content_crafting_items"));count(counts,"mappings",count(db,"content_item_mappings"));count(counts,"recipes",count(db,"content_recipes"));count(counts,"processes",count(db,"content_processes"));count(counts,"shops",count(db,"content_shops"));count(counts,"merchants",count(db,"content_merchants"));count(counts,"variants",count(db,"item_variants"));count(counts,"unresolved_entity_refs",countWhere(db,"content_entity_references","definition_available=0"));require(countWhere(db,"content_entity_references","definition_available=0")==0,"unresolved taxonomy definitions");
        JSONObject cards=new JSONObject(ContentRepository.document(db,"web/item-details.json"));count(counts,"offline_cards",cards.getJSONObject("items").length());
        JSONObject pack=new JSONObject(ContentRepository.document(db,"web/crafting.json"));
        CraftingAuthoringValidator.validate(pack,db);
        JSONObject datasets=manifest.getJSONObject("datasets");
        require(pack.getString("content_version").equals(datasets.getString("crafting_version")),"crafting dataset version");
        require(new JSONObject(ContentRepository.document(db,"manifest.json")).getString("content_version").equals(datasets.getString("catalog_version")),"catalog dataset version");
        require(integer(new JSONObject(ContentRepository.document(db,"web/merchants.json")).get("schema_version"),"merchant schema",100)==integer(datasets.get("merchant_schema_version"),"merchant dataset schema",100),"merchant dataset version");
        require(integer(new JSONObject(ContentRepository.document(db,"web/item-clarifications.json")).get("schema_version"),"clarification schema",100)==integer(datasets.get("clarification_schema_version"),"clarification dataset schema",100),"clarification dataset version");
        for(String key:new String[]{"content_version","schema_version","engine_contract"})try(Cursor c=db.rawQuery("SELECT value FROM content_metadata WHERE key=?",new String[]{key})){
            require(c.moveToFirst()&&same(new JSONArray("["+c.getString(0)+"]").get(0),manifest.get(key)),"database/manifest metadata "+key);
        }
        Map<String,JSONObject> items=index(pack.getJSONArray("items"));
        Map<String,JSONObject> recipes=index(pack.getJSONArray("recipes")),processes=index(pack.getJSONArray("processes")),shops=index(pack.getJSONArray("shops")),mods=index(pack.optJSONArray("modifications")==null?new JSONArray():pack.getJSONArray("modifications"));
        require(items.size()==count(db,"content_crafting_items"),"crafting item count");int mappings=0;
        try(Cursor c=db.rawQuery("SELECT id,catalog_item_id,ruleset,unit,source_value_cp,appraisal_value_cp,effective_value_cp,definition_json FROM content_crafting_items",null)){
            while(c.moveToNext()){
                JSONObject row=items.get(c.getString(0));require(row!=null&&same(row,new JSONObject(c.getString(7))),"crafting definition "+c.getString(0));
                require(row.get("ruleset") instanceof String&&("bg3".equals(row.getString("ruleset"))||"dnd-2024".equals(row.getString("ruleset")))&&row.get("unit") instanceof String&&!row.getString("unit").trim().isEmpty()&&c.getString(2).equals(row.getString("ruleset"))&&c.getString(3).equals(row.getString("unit")),"crafting unit/ruleset "+c.getString(0));
                String catalog=row.isNull("catalog_item_id")?null:row.getString("catalog_item_id");require(c.isNull(1)?catalog==null:c.getString(1).equals(catalog),"crafting mapping "+c.getString(0));
                require(actual.contains("web/images/types/"+row.getString("icon")+".svg"),"missing crafting artwork "+c.getString(0));
                long appraisal=integer(row.get("price_cp"),"price_cp",100000000000L),effective=row.isNull("source_value_cp")?appraisal:integer(row.get("source_value_cp"),"source_value_cp",100000000000L);
                require(c.getType(5)==Cursor.FIELD_TYPE_INTEGER&&c.getType(6)==Cursor.FIELD_TYPE_INTEGER&&c.getLong(5)==appraisal&&c.getLong(6)==effective&&(row.isNull("source_value_cp")?c.isNull(4):!c.isNull(4)&&c.getType(4)==Cursor.FIELD_TYPE_INTEGER&&c.getLong(4)==effective),"effective price "+c.getString(0));
                if(catalog!=null){mappings++;try(Cursor m=db.rawQuery("SELECT catalog_item_id,ruleset,unit FROM content_item_mappings WHERE crafting_item_id=?",new String[]{c.getString(0)})){require(m.moveToFirst()&&catalog.equals(m.getString(0))&&row.getString("ruleset").equals(m.getString(1))&&row.getString("unit").equals(m.getString(2)),"normalized mapping "+c.getString(0));}
                    try(Cursor m=db.rawQuery("SELECT ruleset FROM items WHERE id=?",new String[]{catalog})){require(m.moveToFirst()&&row.getString("ruleset").equals(m.getString(0)),"canonical ruleset "+catalog);}
                    try(Cursor m=db.rawQuery("SELECT effective_value_cp,quote_status FROM content_item_values WHERE item_id=?",new String[]{catalog})){require(m.moveToFirst()&&!m.isNull(0)&&m.getLong(0)==effective&&"reference_value".equals(m.getString(1)),"canonical effective value "+catalog);}
                }
            }
        }
        require(mappings==count(db,"content_item_mappings"),"mapping coverage");
        definitions(db,"content_recipes",recipes);definitions(db,"content_processes",processes);definitions(db,"content_shops",shops);definitions(db,"content_modifications",mods);
        try(Cursor c=db.rawQuery("SELECT id,name,ruleset,version,process_id,category,physical_materials_required FROM content_recipes",null)){
            while(c.moveToNext()){JSONObject row=recipes.get(c.getString(0));require(row.getString("name").equals(c.getString(1))&&row.getString("ruleset").equals(c.getString(2))&&integer(row.get("version"),"recipe version",1000000000)==c.getLong(3)&&row.getString("process_id").equals(c.getString(4))&&row.getString("category").equals(c.getString(5))&&row.get("physical_materials_required") instanceof Boolean&&row.getBoolean("physical_materials_required")== (c.getInt(6)==1),"recipe scalar fields "+c.getString(0));}
        }
        try(Cursor c=db.rawQuery("SELECT id,duration_hours FROM content_processes",null)){while(c.moveToNext())require(Double.compare(processes.get(c.getString(0)).getDouble("duration_hours"),c.getDouble(1))==0,"process duration "+c.getString(0));}
        int componentCount=0;
        for(JSONObject recipe:recipes.values())for(String role:new String[]{"input","output"}){
            JSONArray components=recipe.getJSONArray(role.equals("input")?"inputs":"outputs");componentCount+=components.length();
            for(int n=0;n<components.length();n++){JSONObject row=components.getJSONObject(n);try(Cursor c=db.rawQuery("SELECT crafting_item_id,tag,quantity,ruleset,unit,source_url FROM content_recipe_components WHERE recipe_id=? AND role=? AND ordinal=?",new String[]{recipe.getString("id"),role,Integer.toString(n)})){
                require(c.moveToFirst(),"missing recipe component");String item=row.optString("item_id",null),tag=row.optString("tag",null);
                require((item==null?c.isNull(0):item.equals(c.getString(0)))&&(tag==null?c.isNull(1):tag.equals(c.getString(1)))&&c.getType(2)==Cursor.FIELD_TYPE_INTEGER&&integer(row.get("quantity"),"component quantity",1000000)==c.getLong(2)&&recipe.getString("ruleset").equals(c.getString(3))&&recipe.getString("source_url").equals(c.getString(5)),"recipe component "+recipe.getString("id"));
                if(item!=null)require(items.containsKey(item)&&items.get(item).getString("ruleset").equals(recipe.getString("ruleset"))&&items.get(item).getString("unit").equals(c.getString(4)),"component unit "+recipe.getString("id"));
                else {int choices=0;for(JSONObject choice:items.values()){JSONArray tags=choice.getJSONArray("tags");boolean matches=false;for(int t=0;t<tags.length();t++)if(tags.getString(t).equals(tag))matches=true;if(matches&&choice.getString("ruleset").equals(recipe.getString("ruleset"))){choices++;require(choice.getString("unit").equals(c.getString(4)),"wildcard unit "+recipe.getString("id"));}}require(choices>0,"empty wildcard "+recipe.getString("id"));}
            }}
        }
        require(componentCount==count(db,"content_recipe_components"),"recipe component coverage");
        int requirementCount=0;for(JSONObject recipe:recipes.values()){JSONArray requirements=recipe.getJSONArray("requirements");requirementCount+=requirements.length();for(int n=0;n<requirements.length();n++)try(Cursor c=db.rawQuery("SELECT requirement_kind,requirement_text FROM content_recipe_requirements WHERE recipe_id=? AND ordinal=?",new String[]{recipe.getString("id"),Integer.toString(n)})){require(c.moveToFirst()&&"declared-recipe-requirement".equals(c.getString(0))&&requirements.getString(n).equals(c.getString(1)),"recipe requirements "+recipe.getString("id"));}}require(requirementCount==count(db,"content_recipe_requirements"),"recipe requirement coverage");
        JSONObject variantsDoc=new JSONObject(ContentRepository.document(db,"web/item-variants.json"));
        require(integer(variantsDoc.get("schema_version"),"variant schema",100)==1&&"cp".equals(variantsDoc.getString("currency")),"variant document contract");
        JSONObject families=variantsDoc.getJSONObject("families");Set<String> variantIDs=new HashSet<>();
        for(Iterator<String> it=families.keys();it.hasNext();){String parent=it.next();JSONObject family=families.getJSONObject(parent);
            require("requires_variant".equals(family.getString("quote_status"))&&family.isNull("effective_scalar_value_cp")&&"magical".equals(family.getString("magic_status"))&&"varies".equals(family.getString("rarity_mode")),"family contract "+parent);
            try(Cursor c=db.rawQuery("SELECT ruleset FROM items WHERE id=?",new String[]{parent})){require(c.moveToFirst()&&family.getString("ruleset").equals(c.getString(0)),"variant parent ruleset "+parent);}
            JSONArray variants=family.getJSONArray("variants");require(variants.length()>0,"empty variant family");long low=Long.MAX_VALUE,high=0;
            for(int n=0;n<variants.length();n++){JSONObject variant=variants.getJSONObject(n);String id=variant.getString("id");require(variantIDs.add(id)&&parent.equals(variant.getString("parent_item_id"))&&family.getString("ruleset").equals(variant.getString("ruleset")),"variant identity/ruleset "+id);
                long cp=integer(variant.get("guide_value_cp"),"variant guide value",100000000000L);low=Math.min(low,cp);high=Math.max(high,cp);
                try(Cursor c=db.rawQuery("SELECT parent_item_id,ruleset,rarity,profile_json,value_cp,valuation_basis,source_refs_json,name FROM item_variants WHERE id=?",new String[]{id})){
                    require(c.moveToFirst()&&parent.equals(c.getString(0))&&variant.getString("ruleset").equals(c.getString(1))&&variant.getString("rarity").equals(c.getString(2))&&same(variant.getJSONObject("profile"),new JSONObject(c.getString(3)))&&c.getType(4)==Cursor.FIELD_TYPE_INTEGER&&cp==c.getLong(4)&&variant.getString("valuation_basis").equals(c.getString(5))&&same(variant.getJSONArray("source_refs"),new JSONArray(c.getString(6)))&&variant.getString("name").equals(c.getString(7)),"variant projection "+id);
                }
            }
            require(low==integer(family.get("guide_value_min_cp"),"family minimum",100000000000L)&&high==integer(family.get("guide_value_max_cp"),"family maximum",100000000000L),"family value range "+parent);
            try(Cursor c=db.rawQuery("SELECT quote_status,effective_value_cp,min_value_cp,max_value_cp,magic_status,rarity_mode FROM content_item_values WHERE item_id=?",new String[]{parent})){
                require(c.moveToFirst()&&"requires_variant".equals(c.getString(0))&&c.isNull(1)&&c.getType(2)==Cursor.FIELD_TYPE_INTEGER&&c.getType(3)==Cursor.FIELD_TYPE_INTEGER&&c.getLong(2)==low&&c.getLong(3)==high&&"magical".equals(c.getString(4))&&"varies".equals(c.getString(5)),"family value projection "+parent);
            }
        }
        require(variantIDs.size()==count(db,"item_variants"),"variant coverage");
        require(count(db,"content_item_values")==count(db,"items"),"canonical value coverage");
        Map<String,Set<String>> effectiveTags=new HashMap<>();try(Cursor tags=db.rawQuery("SELECT item_id,tag FROM effective_tags",null)){while(tags.moveToNext()){String id=tags.getString(0);if(!effectiveTags.containsKey(id))effectiveTags.put(id,new HashSet<>());effectiveTags.get(id).add(tags.getString(1));}}
        Set<String> valuedIDs=new HashSet<>();
        try(Cursor c=db.rawQuery("SELECT v.item_id,v.quote_status,v.effective_value_cp,v.min_value_cp,v.max_value_cp,v.magic_status,v.rarity_mode,v.unit,p.price_json,i.data_json,i.ruleset,c.price_copper,c.buy_copper FROM content_item_values v JOIN items i ON i.id=v.item_id JOIN item_prices p ON p.item_id=i.id JOIN item_cards c ON c.id=i.id",null)){
            while(c.moveToNext()){String id=c.getString(0);require(valuedIDs.add(id),"duplicate joined value "+id);JSONObject source=new JSONObject(c.getString(9)),price=new JSONObject(c.getString(8));Set<String> expectedTags=new HashSet<>();JSONArray rawTags=source.getJSONArray("tags");for(int n=0;n<rawTags.length();n++)expectedTags.add(rawTags.getString(n));
                if(families.has(id)){require(c.isNull(11)&&c.isNull(12),"unselected family price index "+id);expectedTags.remove("mundane");expectedTags.add("magic");}
                else{
                    long effective;JSONObject craft=null;for(JSONObject candidate:items.values())if(id.equals(candidate.optString("catalog_item_id"))){craft=candidate;break;}
                    if(craft!=null)effective=integer(craft.isNull("source_value_cp")?craft.get("price_cp"):craft.get("source_value_cp"),"guide reference value",100000000000L);
                    else effective=new BigDecimal(price.getString("base_cost_gp")).multiply(new BigDecimal("100")).longValueExact();
                    require("reference_value".equals(c.getString(1))&&!c.isNull(2)&&c.getType(2)==Cursor.FIELD_TYPE_INTEGER&&c.getLong(2)==effective&&c.getType(3)==Cursor.FIELD_TYPE_INTEGER&&c.getType(4)==Cursor.FIELD_TYPE_INTEGER&&c.getLong(3)==effective&&c.getLong(4)==effective&&c.getType(11)==Cursor.FIELD_TYPE_INTEGER&&c.getType(12)==Cursor.FIELD_TYPE_INTEGER&&c.getLong(11)==effective&&c.getLong(12)==effective&&!c.isNull(11)&&!c.isNull(12),"canonical value/index "+id);
                    String sourceRarity=source.isNull("rarity")?"":source.getString("rarity");
                    String expectedRarityMode=sourceRarity.isEmpty()?"unspecified":sourceRarity.trim().equalsIgnoreCase("varies")?"varies":"single";
                    require((expectedTags.contains("magic")?"magical":expectedTags.contains("mundane")?"mundane":"unspecified").equals(c.getString(5))&&expectedRarityMode.equals(c.getString(6)),"classification provenance "+id);
                }
                Set<String> actualTags=effectiveTags.containsKey(id)?effectiveTags.get(id):Collections.emptySet();require(expectedTags.equals(actualTags),"effective tags "+id);
            }
        }
        require(valuedIDs.size()==canonicalCount,"canonical value join coverage");
        JSONObject directory=new JSONObject(ContentRepository.document(db,"web/merchants.json"));definitions(db,"content_merchants",index(directory.getJSONArray("merchants")));
        Map<String,JSONObject> locations=new HashMap<>();for(String kind:new String[]{"settings","regions","settlements"})locations.putAll(index(directory.getJSONArray(kind)));definitions(db,"content_locations",locations);
        JSONObject taxonomy=new JSONObject(ContentRepository.document(db,"entities.json"));Map<String,JSONObject> entities=index(taxonomy.getJSONArray("entities"));definitions(db,"content_entities",entities);
        try(Cursor c=db.rawQuery("SELECT id,definition_available FROM content_entity_references",null)){while(c.moveToNext())require((c.getInt(1)==1)==entities.containsKey(c.getString(0)),"taxonomy availability "+c.getString(0));}
        try(Cursor c=db.rawQuery("SELECT value FROM content_metadata WHERE key='inputs'",null)){require(c.moveToFirst()&&same(new JSONObject(c.getString(0)),manifest.getJSONObject("inputs")),"input fingerprint declarations");}
        try(Cursor c=db.rawQuery("SELECT value FROM content_metadata WHERE key='input_fingerprint'",null)){require(c.moveToFirst(),"input fingerprint");String fingerprint=new JSONArray("["+c.getString(0)+"]").getString(0);require(fingerprint.matches("[a-f0-9]{64}")&&manifest.getString("content_version").equals("1."+fingerprint.substring(0,24)),"input/version fingerprint");}
    }
    private static void definitions(SQLiteDatabase db,String table,Map<String,JSONObject> rows)throws Exception {
        require(rows.size()==count(db,table),table+" count");try(Cursor c=db.rawQuery("SELECT id,definition_json FROM "+table,null)){while(c.moveToNext())require(rows.containsKey(c.getString(0))&&same(rows.get(c.getString(0)),new JSONObject(c.getString(1))),table+" definition "+c.getString(0));}
    }
}
