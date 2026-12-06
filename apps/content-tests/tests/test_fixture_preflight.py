"""Adversarial QA-tool checks; synthetic quick fixtures never claim native validity."""
import copy,hashlib,importlib.util,json,os,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('qa_fixture_verify',ROOT/'apps/content-tests/fixtures/verify.py');verify=importlib.util.module_from_spec(spec);spec.loader.exec_module(verify)
class FixturePreflight(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name);rows=[]
  for name in verify.SCENARIOS:
   payload=('Synthetic quick-preflight file for '+name).encode();file=self.folder/verify.SCENARIO_FILES[name];file.write_bytes(payload)
   rows.append({'name':name,'file':file.name,'sha256':hashlib.sha256(payload).hexdigest(),'baseline_database_sha256':'a'*64,'expected':'accept'if name in verify.POSITIVES else'reject'})
  self.index={'fixture_only':True,'baseline_database_sha256':'a'*64,'records':rows};self.write()
 def tearDown(self):self.temp.cleanup()
 def write(self): (self.folder/'fixture-index.json').write_text(json.dumps(self.index))
 def rejected(self,pattern):
  self.write()
  with self.assertRaisesRegex(ValueError,pattern):verify.verify(self.folder,semantic=False)
 def test_complete_synthetic_quick_contract(self):
  result=verify.verify(self.folder,semantic=False);self.assertEqual((result['fixtures'],result['reject'],result['accept']),(51,49,2));self.assertEqual(result['positive_controls'],[])
 def test_partial_generation_is_rejected(self):self.index['records'].pop();self.rejected('all51')
 def test_duplicate_or_unknown_scenario_is_rejected(self):
  self.index['records'][1]=copy.deepcopy(self.index['records'][0]);self.rejected('all51')
 def test_swapping_acceptance_flags_does_not_hide_a_guard(self):
  negative=next(r for r in self.index['records']if r['expected']=='reject');positive=next(r for r in self.index['records']if r['expected']=='accept');negative['expected']='accept';positive['expected']='reject';self.rejected('Changed expected')
 def test_swapped_payload_names_cannot_skip_an_authored_scenario(self):
  first,second=self.index['records'][:2];first['file'],second['file']=second['file'],first['file'];first['sha256'],second['sha256']=second['sha256'],first['sha256'];self.rejected('authored scenario')
 def test_hash_mutation_is_rejected(self):
  (self.folder/self.index['records'][0]['file']).write_bytes(b'altered');self.rejected('hash changed')
 def test_missing_archive_is_rejected(self):
  (self.folder/self.index['records'][0]['file']).unlink();self.rejected('Missing fixture')
 def test_parent_path_is_rejected_before_open(self):self.index['records'][0]['file']='../escape.zip';self.rejected('portable flat')
 def test_mixed_baselines_are_rejected(self):self.index['records'][0]['baseline_database_sha256']='b'*64;self.rejected('Mixed fixture baseline')
 def test_non_fixture_index_is_rejected(self):self.index['fixture_only']=False;self.rejected('disposable QA')
 def test_build_missing_cache_emits_generation_command(self):
  missing=self.folder/'not-generated';env=dict(os.environ,KAHNS_QA_FIXTURE_DIR=str(missing));result=subprocess.run(['bash',str(ROOT/'apps/content-tests/build.sh')],env=env,capture_output=True,text=True)
  self.assertEqual(result.returncode,2);self.assertIn('fixtures/generate.py',result.stderr);self.assertIn('--output',result.stderr);self.assertIn(str(missing),result.stderr)
if __name__=='__main__':unittest.main()
