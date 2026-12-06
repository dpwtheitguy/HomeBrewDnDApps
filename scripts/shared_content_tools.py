"""Read the authoritative content in new shared-DB APKs or historical APKs.

Tests and audit tooling must not assume virtual WebView JSON is a loose asset.
The current database is verified against its outer manifest before inspection.
"""
import hashlib,io,json,sqlite3,tempfile
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZipFile

def database_bytes(apk):
 with ZipFile(apk)as z:
  if 'assets/shared-content.zip'in z.namelist():
   with ZipFile(io.BytesIO(z.read('assets/shared-content.zip')))as pack:
    manifest=json.loads(pack.read('content-manifest.json'));payload=pack.read('kahns-content.db')
    if manifest['schema_version']!=1 or manifest['engine_contract']!=1:raise ValueError('Unsupported shared content contract')
    if len(payload)!=manifest['bytes']or hashlib.sha256(payload).hexdigest()!=manifest['database_sha256']:raise ValueError('Invalid packaged shared database')
    if z.read('assets/shared-content-manifest.json')!=pack.read('content-manifest.json'):raise ValueError('Bootstrap manifest differs from shared pack')
    return payload,manifest
  with ZipFile(io.BytesIO(z.read('assets/database.zip')))as db:
   member=next(n for n in db.namelist()if n.endswith(('.sqlite3','.db')))
   return db.read(member),None

@contextmanager
def open_database(apk):
 payload,manifest=database_bytes(apk)
 with tempfile.TemporaryDirectory()as td:
  p=Path(td)/'content.db';p.write_bytes(payload)
  db=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True)
  try:
   db.row_factory=sqlite3.Row
   yield db,manifest
  finally:
   db.close()

def read_document(apk,path):
 path=path.removeprefix('assets/')
 with ZipFile(apk)as z:
  shared='assets/shared-content.zip'in z.namelist()
  if not shared:return z.read('assets/'+path)
 with open_database(apk)as(db,manifest):
  row=db.execute('SELECT payload,sha256 FROM content_documents WHERE path=?',(path,)).fetchone()
  if row is None:raise KeyError(path)
  payload=row['payload'].encode('utf-8')if isinstance(row['payload'],str)else row['payload']
  if hashlib.sha256(payload).hexdigest()!=row['sha256']:raise ValueError('Shared document checksum mismatch: '+path)
  return payload
