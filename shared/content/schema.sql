-- Shared read-only content schema. Existing prepared Armory tables are retained.
-- User inventory, notes, instances and projects NEVER live in this database.
PRAGMA foreign_keys=ON;
CREATE TABLE content_metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE content_documents(path TEXT PRIMARY KEY, payload TEXT NOT NULL, sha256 TEXT NOT NULL CHECK(length(sha256)=64));
CREATE TABLE content_assets(path TEXT PRIMARY KEY REFERENCES content_documents(path),media_type TEXT NOT NULL,sha256 TEXT NOT NULL);
CREATE TABLE content_sources(id TEXT PRIMARY KEY, definition_json TEXT NOT NULL);
CREATE TABLE content_entity_references(id TEXT PRIMARY KEY,definition_available INTEGER NOT NULL CHECK(definition_available IN (0,1)));
CREATE TABLE content_entities(id TEXT PRIMARY KEY REFERENCES content_entity_references(id), kind TEXT NOT NULL, label TEXT NOT NULL, definition_json TEXT NOT NULL);
CREATE TABLE content_entity_parents(child_id TEXT NOT NULL REFERENCES content_entity_references(id),parent_id TEXT NOT NULL REFERENCES content_entity_references(id),PRIMARY KEY(child_id,parent_id));
CREATE TABLE content_item_entities(item_id TEXT NOT NULL REFERENCES items(id),entity_id TEXT NOT NULL REFERENCES content_entity_references(id),role TEXT NOT NULL,PRIMARY KEY(item_id,entity_id,role));
CREATE INDEX content_item_entities_entity ON content_item_entities(entity_id,role,item_id);
CREATE TABLE content_source_references(item_id TEXT NOT NULL REFERENCES items(id),ordinal INTEGER NOT NULL CHECK(ordinal>=0),source_url TEXT NOT NULL,reference_json TEXT NOT NULL,PRIMARY KEY(item_id,ordinal));
CREATE TABLE content_item_values(item_id TEXT PRIMARY KEY REFERENCES items(id),ruleset TEXT NOT NULL,unit TEXT NOT NULL,quote_status TEXT NOT NULL CHECK(quote_status IN ('reference_value','requires_variant','dm_only')),effective_value_cp INTEGER CHECK(effective_value_cp>=0),min_value_cp INTEGER CHECK(min_value_cp>=0),max_value_cp INTEGER CHECK(max_value_cp>=min_value_cp),basis TEXT NOT NULL,source_price_json TEXT NOT NULL,magic_status TEXT NOT NULL,rarity_mode TEXT NOT NULL,CHECK(quote_status!='requires_variant' OR effective_value_cp IS NULL));
CREATE TABLE item_variants(id TEXT PRIMARY KEY,parent_item_id TEXT NOT NULL REFERENCES items(id),ruleset TEXT NOT NULL,rarity TEXT NOT NULL,profile_json TEXT NOT NULL,value_cp INTEGER CHECK(value_cp>=0),valuation_basis TEXT NOT NULL,source_refs_json TEXT NOT NULL,name TEXT NOT NULL);
CREATE INDEX item_variants_parent ON item_variants(parent_item_id,id);
CREATE TABLE content_crafting_items(id TEXT PRIMARY KEY,catalog_item_id TEXT UNIQUE REFERENCES items(id),name TEXT NOT NULL,ruleset TEXT NOT NULL,unit TEXT NOT NULL,source_url TEXT NOT NULL,source_value_cp INTEGER CHECK(source_value_cp>=0),appraisal_value_cp INTEGER NOT NULL CHECK(appraisal_value_cp>=0),effective_value_cp INTEGER NOT NULL CHECK(effective_value_cp>=0),price_basis TEXT NOT NULL,definition_json TEXT NOT NULL);
CREATE TABLE content_item_mappings(crafting_item_id TEXT PRIMARY KEY REFERENCES content_crafting_items(id),catalog_item_id TEXT UNIQUE NOT NULL REFERENCES items(id),ruleset TEXT NOT NULL,unit TEXT NOT NULL,unit_note TEXT NOT NULL DEFAULT '');
CREATE TABLE content_processes(id TEXT PRIMARY KEY,duration_hours REAL NOT NULL CHECK(duration_hours>=0),definition_json TEXT NOT NULL);
CREATE TABLE content_recipes(id TEXT PRIMARY KEY,name TEXT NOT NULL,ruleset TEXT NOT NULL,version INTEGER NOT NULL CHECK(version>=1),process_id TEXT NOT NULL REFERENCES content_processes(id),category TEXT NOT NULL,physical_materials_required INTEGER NOT NULL CHECK(physical_materials_required IN (0,1)),source_url TEXT NOT NULL,changes TEXT NOT NULL,definition_json TEXT NOT NULL);
CREATE TABLE content_recipe_components(recipe_id TEXT NOT NULL REFERENCES content_recipes(id),role TEXT NOT NULL CHECK(role IN ('input','output')),ordinal INTEGER NOT NULL CHECK(ordinal>=0),crafting_item_id TEXT REFERENCES content_crafting_items(id),tag TEXT,quantity INTEGER NOT NULL CHECK(quantity>0),ruleset TEXT NOT NULL,unit TEXT NOT NULL,source_url TEXT NOT NULL,PRIMARY KEY(recipe_id,role,ordinal),CHECK((crafting_item_id IS NOT NULL AND tag IS NULL) OR (crafting_item_id IS NULL AND tag IS NOT NULL)));
CREATE INDEX content_recipe_components_item ON content_recipe_components(crafting_item_id,recipe_id);
CREATE TABLE content_recipe_requirements(recipe_id TEXT NOT NULL REFERENCES content_recipes(id),ordinal INTEGER NOT NULL CHECK(ordinal>=0),requirement_kind TEXT NOT NULL,requirement_text TEXT NOT NULL,PRIMARY KEY(recipe_id,ordinal));
CREATE TABLE content_locations(id TEXT PRIMARY KEY,kind TEXT NOT NULL CHECK(kind IN ('setting','region','settlement')),parent_id TEXT REFERENCES content_locations(id),definition_json TEXT NOT NULL);
CREATE TABLE content_merchants(id TEXT PRIMARY KEY,setting_id TEXT REFERENCES content_locations(id),region_id TEXT REFERENCES content_locations(id),settlement_id TEXT REFERENCES content_locations(id),definition_json TEXT NOT NULL);
CREATE TABLE content_shops(id TEXT PRIMARY KEY,name TEXT NOT NULL,region_label TEXT NOT NULL,merchant_id TEXT REFERENCES content_merchants(id),definition_json TEXT NOT NULL);
CREATE TABLE content_modifications(id TEXT PRIMARY KEY,definition_json TEXT NOT NULL);
-- Extension registry describes seams without fabricating unimplemented game data.
CREATE TABLE content_domains(id TEXT PRIMARY KEY,status TEXT NOT NULL,description TEXT NOT NULL);

CREATE VIEW effective_tags AS SELECT t.item_id,t.tag FROM tags t WHERE NOT(t.tag='mundane' AND EXISTS(SELECT 1 FROM content_item_values v WHERE v.item_id=t.item_id AND v.magic_status='magical')) UNION SELECT item_id,'magic' FROM content_item_values WHERE magic_status='magical';
