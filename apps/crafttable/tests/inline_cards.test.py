#!/usr/bin/env python3
"""Local definitions have complete offline cards without canonical-ID aliases."""
from copy import deepcopy
import importlib.util,json,sqlite3,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[3]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
v=load('inline_validation','scripts/validate_crafting.py');details=load('inline_details','scripts/build_crafting_details.py')
class InlineCards(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.pack=json.loads((ROOT/'catalog/crafting/crafting.json').read_text())
  with ZipFile(ROOT/'builds/shared-item-catalog-latest.zip') as z,tempfile.TemporaryDirectory() as td:
   manifest=json.loads(z.read('manifest.json'))
   with sqlite3.connect(z.extract(manifest['database'],td)) as db:cls.ids={r[0] for r in db.execute('select id from items')}
   cls.icons={Path(n).stem for n in z.namelist() if n.startswith('catalog/images/types/') and n.endswith('.svg')}
 def fixture(self):
  pack=deepcopy(self.pack);item=deepcopy(next(i for i in pack['items'] if i['id']=='srd:longsword'))
  item.update(id='test:local-cultural-sword',name='Fixture Cultural Sword',catalog_item_id=None,source_value_cp=None,price_basis='campaign-estimated-appraisal',offline_card={'sections':[{'title':'Weapon profile','text':'1d8 slashing; Versatile (1d10). Uses Longsword proficiency and Sap mastery.'}],'source_urls':['https://www.dndbeyond.com/sources/dnd/br-2024/equipment'],'provenance':{'kind':'tabletop-reskin','base_catalog_id':'open5e-srd-2024:srd-2024_longsword','changes':'Cultural appearance and name; ordinary Longsword mechanics are unchanged.'}})
  pack['items'].append(item);return pack,item
 def validate(self,pack):return v.validate_data(pack,self.ids,self.icons)
 def build(self,pack):
  with tempfile.TemporaryDirectory() as td:return details.build(ROOT/'builds/shared-item-catalog-latest.zip',pack,Path(td)/'cards.json')
 def test_local_card_retains_complete_rules_provenance_and_no_fake_mapping(self):
  pack,item=self.fixture();self.validate(pack);payload=self.build(pack);card=payload['items'][item['id']]
  text='\n'.join(s['text'] for s in card['sections']);self.assertIn('1d8 slashing',text);self.assertIn('Tabletop cultural reskin',text);self.assertIn('guide estimate, not a published price',text);self.assertIn('cannot be transferred',text);self.assertIsNone(item['catalog_item_id'])
  self.assertEqual(card['provenance']['base_catalog_id'],'open5e-srd-2024:srd-2024_longsword')
 def test_unmapped_generic_supplies_keep_their_existing_fallback(self):
  payload=self.build(self.pack)
  for item in self.pack['items']:
   if item['catalog_item_id'] is None and 'offline_card' not in item:self.assertNotIn(item['id'],payload['items'])
 def test_inline_does_not_override_canonical_source_card(self):
  pack,item=self.fixture();before=self.build(self.pack)['items'];after=self.build(pack)['items']
  for key,card in before.items():self.assertEqual(after[key],card)
 def test_empty_and_malformed_cards_are_rejected_by_validator_and_builder(self):
  cases=[lambda i:i.update(offline_card=None),lambda i:i['offline_card'].update(sections=[]),lambda i:i['offline_card']['sections'][0].update(text='  '),lambda i:i['offline_card']['sections'][0].update(title='Provenance'),lambda i:i['offline_card'].update(source_urls=[]),lambda i:i['offline_card'].update(source_urls=['http://example.com']),lambda i:i['offline_card'].update(source_urls=['https://']),lambda i:i['offline_card']['provenance'].update(kind='unverified'),lambda i:i['offline_card']['provenance'].update(base_catalog_id='missing:item'),lambda i:i['offline_card']['provenance'].update(base_catalog_id=None),lambda i:i['offline_card']['provenance'].update(changes='')]
  for n,mutate in enumerate(cases):
   pack,item=self.fixture();mutate(item)
   with self.subTest(case=n):
    with self.assertRaisesRegex(ValueError,'offline_card'):self.validate(pack)
    with self.assertRaisesRegex(ValueError,'offline_card'):self.build(pack)
 def test_mapped_and_inline_cards_cannot_be_combined(self):
  pack,item=self.fixture();item['catalog_item_id']='open5e-srd-2024:srd-2024_longsword'
  with self.assertRaisesRegex(ValueError,'cannot override'):self.validate(pack)
  with self.assertRaisesRegex(ValueError,'cannot override'):self.build(pack)
 def test_local_card_identity_cannot_be_a_canonical_alias(self):
  pack,item=self.fixture();item['id']='open5e-srd-2024:srd-2024_longsword'
  with self.assertRaisesRegex(ValueError,'collides'):self.validate(pack)
  with self.assertRaisesRegex(ValueError,'collides'):self.build(pack)
 def test_optional_json_schema_rejects_inline_and_canonical_combination(self):
  try:from jsonschema import Draft202012Validator
  except ImportError:self.skipTest('Optional jsonschema not installed; built-in validation tested separately')
  schema=json.loads((ROOT/'catalog/crafting/recipe.schema.json').read_text());pack,item=self.fixture();validator=Draft202012Validator(schema);validator.validate(pack)
  item['catalog_item_id']='open5e-srd-2024:srd-2024_longsword';self.assertTrue(list(validator.iter_errors(pack)))
if __name__=='__main__':unittest.main()
