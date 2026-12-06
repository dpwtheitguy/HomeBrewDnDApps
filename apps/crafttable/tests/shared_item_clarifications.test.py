#!/usr/bin/env python3
"""One reviewed overlay feeds both readers without changing approved source data."""
import sys
import importlib.util,json,hashlib,re,shutil,subprocess,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts'))
from shared_content_tools import read_document
spec=importlib.util.spec_from_file_location('shared_clarification_builder',ROOT/'scripts/build_crafting_details.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
class SharedClarifications(unittest.TestCase):
 def test_refactored_builder_preserves_approved_offline_cards(self):
  pack=json.loads((ROOT/'catalog/crafting/crafting.json').read_text())
  with tempfile.TemporaryDirectory()as td:actual=builder.build(ROOT/'builds/shared-item-catalog-latest.zip',pack,Path(td)/'cards.json')
  published=json.loads(read_document(ROOT/'builds/kahns-crafttable-latest-debug.apk','web/item-details.json'))
  self.assertEqual(actual,published)
 def test_both_consumers_use_full_shared_notes_and_pins(self):
  overlay=json.loads((ROOT/'shared/crafting/item-clarifications.json').read_text())
  cards=json.loads(read_document(ROOT/'builds/kahns-crafttable-latest-debug.apk','web/item-details.json'))['items']
  for id,row in overlay['records'].items():
   card=cards[id]
   for note in row['notes']:
    self.assertTrue(any(section['text']==note['text']for section in card['sections']))
    self.assertIn(note['source_url'],card['source_urls'])
    revision=re.search(r'oldid=(\d+)',note['source_url']).group(1);cached=json.loads((ROOT/'.cache/bg3-revisions'/f'{revision}.json').read_text());text=cached['revisions'][0]['slots']['main']['content']
    self.assertEqual(hashlib.sha256(text.encode()).hexdigest(),cached['sha256'])
  node=shutil.which('node')or'/home/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
  subprocess.run([node,str(ROOT/'apps/crafttable/tests/shared_item_clarifications.test.js')],check=True)
if __name__=='__main__':unittest.main()
