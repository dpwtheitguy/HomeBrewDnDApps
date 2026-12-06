"""Source-backed family classification must reach search, not just item details."""
import importlib.util,sqlite3,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('search_content_builder',ROOT/'scripts/build_shared_content.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
FAMILY='open5e-srd-2024:srd-2024_potion-of-giant-strength'
class SharedSearchContract(unittest.TestCase):
 def test_family_rarity_and_magic_are_queryable_with_no_generic_quote(self):
  with sqlite3.connect(ROOT/'outputs/shared-content/kahns-content.db')as db:
   row=db.execute('SELECT rarity,rarity_key,price_copper,buy_copper FROM item_cards WHERE id=?',(FAMILY,)).fetchone();self.assertEqual(row,('Varies','varies',None,None))
   self.assertEqual(db.execute("SELECT COUNT(*) FROM item_cards c JOIN effective_tags t ON t.item_id=c.id WHERE c.id=? AND t.tag='magic' AND c.rarity_key='varies'",(FAMILY,)).fetchone()[0],1)
   self.assertIsNone(db.execute('SELECT rarity FROM items WHERE id=?',(FAMILY,)).fetchone()[0],'raw source remains unchanged')
 def test_missing_effective_rarity_projection_rejects(self):
  payload=(ROOT/'outputs/shared-content/kahns-content.db').read_bytes()
  for column in ['rarity','rarity_key']:
   with self.subTest(column=column),tempfile.TemporaryDirectory()as td:
    path=Path(td)/'bad.db';path.write_bytes(payload)
    with sqlite3.connect(path)as db:db.execute('UPDATE item_cards SET '+column+'=NULL WHERE id=?',(FAMILY,))
    with self.assertRaisesRegex(ValueError,'rarity'):builder.validate_database(path)
if __name__=='__main__':unittest.main()
