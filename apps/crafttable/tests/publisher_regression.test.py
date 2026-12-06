"""Execute exact publisher source in disposable roots; no real approval/publication.
Only the approval checker is a labeled fixture stub. File copying, hashing,
archive, per-APK metadata and early-rejection behavior execute real publisher code.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import contextlib,hashlib,io,json,runpy,sys,tempfile,types
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'outputs/publisher-regression';OUT.mkdir(parents=True,exist_ok=True);sourcepath=ROOT/'scripts/publish_crafttable_reviewed.py';source=sourcepath.read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest();checks=[]
ARTIFACTS=[('outputs/kahns-crafttable-debug.apk','builds/kahns-crafttable-latest-debug.apk'),('outputs/arms-and-equipment-guide-debug.apk','builds/crafttable-companion-arms-and-equipment-debug.apk'),('outputs/shared-content/kahns-content.zip','builds/kahns-content-latest.zip'),('outputs/shared-content/content-manifest.json','builds/kahns-content-latest.manifest.json')]
def fixture(root):
 for folder in ['outputs/shared-content','builds','reviews']: (root/folder).mkdir(parents=True,exist_ok=True)
 manifest={'content_version':'1.qa-only','database_sha256':'a'*64};pack=b'QA ONLY not a real content release';raw=json.dumps(manifest).encode();(root/ARTIFACTS[2][0]).write_bytes(pack);(root/ARTIFACTS[3][0]).write_bytes(raw)
 for src,dst in ARTIFACTS[:2]:
  with ZipFile(root/src,'w',ZIP_DEFLATED)as z:z.writestr('assets/shared-content.zip',pack);z.writestr('assets/shared-content-manifest.json',raw)
 for _,dst in ARTIFACTS:(root/dst).write_bytes(b'old QA artifact '+dst.encode())
 oldmeta={}
 for _,dst in ARTIFACTS[:2]:
  target=root/dst;old=target.read_bytes();cert=Path(str(target)+'.review.json');record={'apk_sha256':sha(old),'report':'reviews/old-qa.json','verdict':'old QA fixture'};cert.write_text(json.dumps(record));oldmeta[dst]=(sha(old),cert.read_bytes())
 (root/'builds/SHA256SUMS').write_text('f'*64+'  arms-and-equipment-guide-latest-debug.apk\n');report=root/'reviews/current-qa.json';report.write_text(json.dumps({'limitations':['QA-only fixture, not real reviewer approval.']}));return report,oldmeta

def run(root,report,reject=False):
 module=types.ModuleType('check_crafttable_personalities');module.ROOT=root
 def stub(_):
  if reject:raise ValueError('Deliberate QA gate rejection')
  return {'personalities':16,'features':15,'dispositions':240,'verdict':'approved'}
 module.check=stub;oldmod=sys.modules.get(module.__name__);oldargv=sys.argv[:];capture=io.StringIO();error=None
 try:
  sys.modules[module.__name__]=module;sys.argv=[str(sourcepath),str(report)]
  with contextlib.redirect_stdout(capture):exec(compile(source,str(sourcepath),'exec'),{'__name__':'__main__','__file__':str(sourcepath)})
 except Exception as e:error=type(e).__name__+': '+str(e)
 finally:
  sys.argv=oldargv
  if oldmod is None:sys.modules.pop(module.__name__,None)
  else:sys.modules[module.__name__]=oldmod
 return error,capture.getvalue()

def snap(root):return {str(p.relative_to(root)):p.read_bytes()for p in(root/'builds').rglob('*')if p.is_file()}
with tempfile.TemporaryDirectory(prefix='kahns-dec5-publisher-')as t:
 root=Path(t);report,oldmeta=fixture(root);error,_=run(root,report);assert error is None,error
 for src,dst in ARTIFACTS:
  assert (root/src).read_bytes()==(root/dst).read_bytes();assert Path(str(root/dst)+'.sha256').read_text().startswith(sha((root/dst).read_bytes()))
 for _,dst in ARTIFACTS[:2]:
  cert=Path(str(root/dst)+'.review.json');j=json.loads(cert.read_text());assert j['apk_sha256']==sha((root/dst).read_bytes())and j['report_sha256']==sha(report.read_bytes())and j['content_version']=='1.qa-only'and j['database_sha256']=='a'*64
  oldhash,oldbytes=oldmeta[dst];assert(root/'builds/releases'/('archived-apk-'+oldhash[:16])/cert.name).read_bytes()==oldbytes
 assert 'f'*64+'  arms-and-equipment-guide-latest-debug.apk'in(root/'builds/SHA256SUMS').read_text()
 checks.append({'id':'DBA-DEC05-PUB01','passed':True,'method':'Exact publisher code, isolated filesystem, approval gate stub explicitly QA-only','control':'Both actual copied APK hashes, library versions, report digest, old sidecar archives, checksum files and unrelated frozen-beta checksum preserved.'})
 report.write_text(json.dumps({'limitations':['QA-only second review fixture.']}));error,_=run(root,report);assert error is None
 assert all(json.loads(Path(str(root/dst)+'.review.json').read_text())['report_sha256']==sha(report.read_bytes())for _,dst in ARTIFACTS[:2]);checks.append({'id':'DBA-DEC05-PUB02','passed':True,'control':'Same APK republished under another report updates both report bindings rather than retaining stale certification.'})
with tempfile.TemporaryDirectory(prefix='kahns-dec5-wrong-pack-')as t:
 root=Path(t);report,_=fixture(root);apk=root/ARTIFACTS[1][0]
 with ZipFile(apk,'w')as z:z.writestr('assets/shared-content.zip',b'wrong QA library');z.writestr('assets/shared-content-manifest.json',(root/ARTIFACTS[3][0]).read_bytes())
 before=snap(root);error,_=run(root,report);assert error and 'shared library differs'in error and snap(root)==before;checks.append({'id':'DBA-DEC05-PUB03','passed':True,'control':'Mismatched source library rejects before changing any published file, metadata or checksum.','error':error})
with tempfile.TemporaryDirectory(prefix='kahns-dec5-rejected-gate-')as t:
 root=Path(t);report,_=fixture(root);before=snap(root);error,_=run(root,report,True);assert error and snap(root)==before;checks.append({'id':'DBA-DEC05-PUB04','passed':True,'control':'Approval rejection prevents all publication mutations.','error':error})
findings=[]
for n,broken in enumerate(['{malformed QA old sidecar','[]','null','{"apk_sha256":null}','{"apk_sha256":123}'],5):
 with tempfile.TemporaryDirectory(prefix='kahns-dec5-broken-cert-')as t:
  root=Path(t);report,_=fixture(root);cert=Path(str(root/ARTIFACTS[0][1])+'.review.json');cert.write_text(broken);before=snap(root);error,_=run(root,report);after=snap(root)
  assert error and after==before,(broken,error,[p for p in after if before.get(p)!=after[p]])
  checks.append({'id':'DBA-DEC05-PUB%02d'%n,'passed':True,'control':'Malformed or structurally invalid historical certificate rejects before any published bytes change.','input':broken,'error':error,'publication_preserved':True})
report={'source':str(sourcepath.relative_to(ROOT)),'source_sha256':sha(source),'method':'Fresh isolated execution of exact publisher; fake approval checker used only inside temporary QA roots. No approval gate bypass or real release writes occurred.','checks':checks,'findings':findings};(OUT/'publisher-probe-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
