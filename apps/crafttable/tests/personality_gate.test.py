#!/usr/bin/env python3
"""Evidence gate fixtures stay independent of changing real APK versions."""
import importlib.util,json,unittest,hashlib,tempfile
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('gate',ROOT/'scripts/check_crafttable_personalities.py');gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
class ReviewGate(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  # Synthetic files live only in a temporary fixture root, never real reviews.
  cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name);contract=json.loads((ROOT/'apps/crafttable/tests/feature-review-contract.json').read_text())
  dest=cls.root/'apps/crafttable/tests/feature-review-contract.json';dest.parent.mkdir(parents=True);dest.write_text(json.dumps(contract))
  def fixture(path,content):
   p=cls.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content);return {'path':path,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
  cls.report={'schema_version':1,'verdict':'approved','artifacts':[fixture(p,'Synthetic gate test artifact') for p in ['outputs/kahns-crafttable-debug.apk','outputs/arms-and-equipment-guide-debug.apk','catalog/crafting/crafting.json']],'reviews':[],'findings':[],'lessons':{'fixture':'Gate validation only; these are not actual personality approvals.'}}
  for n,who in enumerate(contract['personalities']):
   ref=fixture('reviews/personality-'+str(n)+'.json',json.dumps({'personality':who,'verdict':'passed_with_limits','apk_sha256':cls.report['artifacts'][0]['sha256']}))
   cls.report['reviews'].append({'personality':who,'verdict':'passed_with_limits','reports':[ref],'acceptance':dict(ref,pointer='/verdict',value='passed_with_limits'),'features':{f:{'status':'reviewed','reason':'Synthetic evidence fixture'} for f in contract['features']},'limitations':['Synthetic fixture']})
  cls.report['findings']=[{'id':'TEST-ONLY','status':'verified_fixed','resolution':'Synthetic closure','recheck':cls.report['reviews'][0]['reports'][0]}]
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def check(self,r):return gate.check(r,self.root)
 def test_complete_evidence_fixture_is_accepted(self):self.assertEqual(self.check(self.report)['personalities'],16)
 def test_required_conversion_review_cannot_be_omitted(self):
  r=deepcopy(self.report);r['legacy_conversion_required']=True
  with self.assertRaisesRegex(ValueError,'Missing required Legacy Converter'):self.check(r)
 def test_missing_personality_fails(self):
  r=deepcopy(self.report);r['reviews'].pop()
  with self.assertRaisesRegex(ValueError,'Missing or unknown personalities'):self.check(r)
 def test_each_builder_is_mandatory(self):
  for who in ['Builder_Custom','Builder_minmax']:
   r=deepcopy(self.report);r['reviews']=[row for row in r['reviews'] if row['personality']!=who]
   with self.subTest(personality=who),self.assertRaisesRegex(ValueError,who):self.check(r)
 def test_missing_feature_fails(self):
  r=deepcopy(self.report);r['reviews'][0]['features'].pop('basket-pricing')
  with self.assertRaisesRegex(ValueError,'incomplete feature'):self.check(r)
 def test_open_findings_fail(self):
  r=deepcopy(self.report);r['findings'][0]['status']='open'
  with self.assertRaisesRegex(ValueError,'unresolved finding'):self.check(r)
 def test_stale_apk_fails(self):
  r=deepcopy(self.report);r['artifacts'][0]['sha256']='0'*64
  with self.assertRaisesRegex(ValueError,'changed evidence'):self.check(r)
 def test_old_reviewer_approval_cannot_be_rebound_to_new_build(self):
  r=deepcopy(self.report);p=self.root/'reviews/stale-approval.json';p.write_text(json.dumps({'personality':r['reviews'][0]['personality'],'verdict':'passed_with_limits','apk_sha256':'0'*64}))
  r['reviews'][0]['acceptance']={'path':str(p.relative_to(self.root)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pointer':'/verdict','value':'passed_with_limits'}
  with self.assertRaisesRegex(ValueError,'approved a different APK'):self.check(r)
 def test_profile_or_report_name_does_not_substitute_for_evidence(self):
  r=deepcopy(self.report);r['reviews'][0]['reports'][0]['path']='missing-personality-report.json'
  with self.assertRaisesRegex(ValueError,'missing evidence'):self.check(r)
 def test_clean_checkout_can_verify_exact_published_artifact(self):
  local=self.root/'outputs/kahns-crafttable-debug.apk';published=self.root/'builds/kahns-crafttable-latest-debug.apk';published.parent.mkdir(exist_ok=True)
  original=local.read_bytes();local.rename(published)
  try:self.assertEqual(self.check(self.report)['personalities'],16)
  finally:published.rename(local)
 def test_changed_published_bytes_reject_when_cache_absent(self):
  local=self.root/'outputs/kahns-crafttable-debug.apk';published=self.root/'builds/kahns-crafttable-latest-debug.apk';published.parent.mkdir(exist_ok=True);original=local.read_bytes();local.rename(published);published.write_bytes(b'Unreviewed release')
  try:
   with self.assertRaisesRegex(ValueError,'changed evidence'):self.check(self.report)
  finally:local.write_bytes(original);published.unlink()
 def test_existing_unreviewed_cache_is_not_hidden_by_published_fallback(self):
  local=self.root/'outputs/kahns-crafttable-debug.apk';published=self.root/'builds/kahns-crafttable-latest-debug.apk';published.parent.mkdir(exist_ok=True);original=local.read_bytes();published.write_bytes(original);local.write_bytes(b'Unreviewed local build')
  try:
   with self.assertRaisesRegex(ValueError,'changed evidence'):self.check(self.report)
  finally:local.write_bytes(original);published.unlink()
if __name__=='__main__':unittest.main()
