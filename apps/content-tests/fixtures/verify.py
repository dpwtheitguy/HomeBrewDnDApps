#!/usr/bin/env python3
"""Verify portable fixture coverage, content hashes and valid positive controls.
This is evidence preparation, not a replacement for real Android execution.
"""
import argparse,hashlib,importlib.util,json,re,sqlite3,sys,tempfile
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[3]
SCENARIOS=('schema2', 'engine2', 'schema-fractional', 'schema-string', 'empty-version', 'checksum-wrong', 'size-wrong', 'database-truncated', 'path-traversal', 'duplicate-db', 'missing-manifest', 'outer-document-index-wrong', 'outer-counts-wrong', 'runtime-unit-drift', 'runtime-ruleset-drift', 'runtime-mapping-drift', 'runtime-component-drift', 'normalized-unit-drift', 'normalized-ruleset-drift', 'identity-removal', 'nonrequired-document-digest', 'missing-required-table', 'normalized-requirement-removal', 'normalized-component-unit-drift', 'metadata-engine-drift', 'undeclared-unresolved-reference', 'runtime-merchant-drift', 'variant-ruleset-drift', 'variant-profile-drift', 'variant-value-drift', 'variant-parent-drift', 'family-classification-drift', 'family-scalar-quote-drift', 'coherent-existing-unit-change', 'prepared-price-missing', 'prepared-price-orphan', 'prepared-price-duplicate', 'prepared-card-missing', 'prepared-card-orphan', 'prepared-card-duplicate', 'prepared-search-missing', 'prepared-search-orphan', 'prepared-search-duplicate', 'valid-additive-document', 'valid-unmapped-price-override', 'typed-prepared-price-index', 'fractional-process', 'empty-recipe-output', 'empty-modification-rules', 'owned-armor-kind-change', 'owned-armor-category-change')
POSITIVES={'valid-additive-document','valid-unmapped-price-override'}
SCENARIO_FILES={name:name+'.zip'for name in SCENARIOS}
SCENARIO_FILES['typed-prepared-price-index']='native-text-price-index.zip'
for name in ['fractional-process','empty-recipe-output','empty-modification-rules']:SCENARIO_FILES[name]='native-'+name+'.zip'
def sha(value):return hashlib.sha256(value).hexdigest()
def require(value,message):
 if not value:raise ValueError(message)
def verify(folder,base=None,apk=None,semantic=True):
 folder=Path(folder).resolve();index=json.loads((folder/'fixture-index.json').read_text());records=index['records']
 require(index.get('fixture_only')is True,'Not an explicitly disposable QA fixture index')
 require(len(records)==len(SCENARIOS)and {r['name']for r in records}==set(SCENARIOS),'Regenerate all51 agreed fixture scenarios; missing, duplicate or unexpected scenario')
 baseline=index['baseline_database_sha256'];require(isinstance(baseline,str)and re.fullmatch('[a-f0-9]{64}',baseline),'Invalid baseline fingerprint')
 if base:
  with ZipFile(base)as z:
   manifest=json.loads(z.read('content-manifest.json'));payload=z.read('kahns-content.db')
  require(sha(payload)==baseline==manifest['database_sha256']and len(payload)==manifest['bytes'],'Fixture baseline differs from released content ZIP')
 if apk:
  sys.path.insert(0,str(ROOT/'scripts'));from shared_content_tools import database_bytes
  packaged,packaged_manifest=database_bytes(Path(apk));require(sha(packaged)==baseline,'Fixture baseline differs from released Crafttable APK')
  if base:require(packaged==payload and packaged_manifest==manifest,'Released ZIP and APK manifest/data differ')
 positives=[];files=[]
 for record in records:
  name=record['name'];expected='accept'if name in POSITIVES else'reject';require(record['expected']==expected,'Changed expected disposition for '+name)
  filename=record['file'];require(isinstance(filename,str)and filename==Path(filename).name and filename.endswith('.zip'),'Fixture files must be portable flat ZIP basenames; regenerate this older index')
  require(filename==SCENARIO_FILES[name],'Fixture filename does not match authored scenario '+name)
  file=folder/filename;require(file.is_file(),'Missing fixture '+filename+'; regenerate with apps/content-tests/fixtures/generate.py')
  require(sha(file.read_bytes())==record['sha256'],'Fixture hash changed: '+filename);require(record['baseline_database_sha256']==baseline,'Mixed fixture baseline: '+name);files.append(file)
  if name in POSITIVES:positives.append((record,file))
 checks=[]
 if semantic:
  spec=importlib.util.spec_from_file_location('portable_fixture_semantic_builder',ROOT/'scripts/build_shared_content.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
  for record,file in positives:
   with ZipFile(file)as z,tempfile.TemporaryDirectory(prefix='verify-positive-content-')as td:
    manifest=json.loads(z.read('content-manifest.json'));data=z.read('kahns-content.db');require(sha(data)==manifest['database_sha256']and len(data)==manifest['bytes'],'Positive fixture checksum/size mismatch')
    path=Path(td)/'content.db';path.write_bytes(data);counts=builder.validate_database(path);require(counts==manifest['counts'],'Positive fixture full semantic counts differ')
    with sqlite3.connect(path)as db:
     docs=dict(db.execute('SELECT path,sha256 FROM content_documents'));require(docs==manifest['documents'],'Positive manifest document index mismatch')
     metadata={k:json.loads(v)for k,v in db.execute('SELECT key,value FROM content_metadata')};require(metadata['content_version']==manifest['content_version']and metadata['inputs']==manifest['inputs'],'Positive metadata disagrees with manifest')
     require('1.'+sha(json.dumps(manifest['inputs'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())[:24]==manifest['content_version'],'Positive fixture fingerprint mismatch')
    checks.append({'name':record['name'],'full_canonical_semantics':'passed','candidate_database_sha256':manifest['database_sha256']})
 return {'fixtures':len(records),'reject':len(records)-len(POSITIVES),'accept':len(POSITIVES),'baseline_database_sha256':baseline,'positive_controls':checks,'method':'All51 exact authored scenario names/dispositions and file hashes; full canonical positive checks when requested. Native guards are exercised separately.'}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--base',type=Path);p.add_argument('--apk',type=Path);p.add_argument('--quick',action='store_true');p.add_argument('--report',type=Path);a=p.parse_args()
 try:r=verify(a.fixtures,a.base,a.apk,not a.quick)
 except (ValueError,KeyError,OSError)as error:p.exit(1,str(error)+'\n')
 if a.report:a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps(r,indent=2))
