# SPDX-License-Identifier: GPL-3.0-or-later
"""Private offline catalogue. Only the explicitly selected catalogue root is writable."""
from pathlib import Path
import hashlib,json,re,sqlite3,struct,unicodedata
LICENSES={'CC0-1.0','OWN','OpenRAIL++-M','Apache-2.0','MIT','BSD-3-Clause','GPL-3.0-or-later'}
FILES=('BaseColor.png','Normal_GL.png','Normal_DX.png','ORM.png','Height.png')
def digest(p):
    with Path(p).open("rb") as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
        return h.hexdigest()
def safe_label(s):
    return isinstance(s,str) and 0<len(s)<=96 and bool(re.fullmatch(r"[\w .()+,-]+",s)) and not re.search(
        r'(?i)(?:\.{2}|\.blend\b|[a-z]:|sk-|ghp_|github_pat_|prompt|authorization|password|secret|token)',s)
def verify_sources(records):
    """Manual rights decision plus immutable source identity. Never infer rights from a filename."""
    if not isinstance(records,(tuple,list)) or not records:return False
    for r in records:
        if not isinstance(r,dict) or set(r)!=set(('asset','license','sha256','commercial','reviewed','purpose')):return False
        if not (safe_label(r['asset']) and isinstance(r['license'],str) and r['license'] in LICENSES and
                r['commercial'] is True and r['reviewed'] is True and isinstance(r['sha256'],str) and
                r['purpose'] in ('source','model','generated','procedure') and re.fullmatch('[a-f0-9]{64}',r['sha256'])):return False
        if r['purpose']=='model' and r['license'] not in ('OpenRAIL++-M','CC0-1.0','Apache-2.0'):return False
    return True
def image_clean(file):
    """Allow generated, metadata-free PNG chunks only. Reject trailing payloads."""
    import zlib
    with Path(file).open('rb') as f:
        if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
        types=[]
        while True:
            header=f.read(8)
            if len(header)!=8:return False
            n,tag=struct.unpack('>I4s',header)
            if tag not in (b'IHDR',b'IDAT',b'IEND',b'sRGB',b'gAMA',b'cHRM',b'pHYs') or n>128*1024*1024:return False
            data=f.read(n)
            if len(data)!=n or f.read(4)!=struct.pack('>I',zlib.crc32(tag+data)):return False
            types.append(tag)
            if tag==b'IEND':return not n and not f.read(1) and types[0]==b'IHDR' and b'IDAT' in types
def directory_clean(folder):
    d=Path(folder)
    return (not d.is_symlink() and d.resolve()==d.absolute() and set(p.name for p in d.iterdir())==set(FILES)
            and all((d/n).is_file() and not (d/n).is_symlink() and image_clean(d/n) for n in FILES))
def classify(path):
    s=unicodedata.normalize('NFKC',Path(path).name).casefold()
    for family,words in (('stone','granite|basalt|marble|stone|花崗|石材|岩'),('timber','wood|oak|cedar|timber|木'),
                         ('metal','metal|brass|aluminum|steel|銅|鋼|鐵'),('brick','brick|磚'),('tile','tile|タイル'),
                         ('plaster','cement|concrete|plaster|水泥'),('cloth','fabric|cloth|布料')):
        if re.search(words,s):return family
    return 'uncategorized'
def find_sets(root):
    """Inspect only an explicitly selected local directory. Do not follow links or change files."""
    import os
    root=Path(root)
    if root.resolve()!=root.absolute():raise ValueError("Linked root")
    for folder,dirs,names in os.walk(root,followlinks=False):
        path=Path(folder)
        dirs[:]=[d for d in dirs if not d.startswith('.') and (path/d).resolve()==path/d]
        if set(FILES).issubset(names):yield path
def records_key(path):
    return hashlib.sha256(''.join(digest(Path(path)/n) for n in FILES).encode()).hexdigest()
class Library:
    def __init__(self,folder):
        d=Path(folder)
        if d.resolve()!=d.absolute() or d.is_relative_to(Path(__file__).resolve().parents[1]):raise ValueError('Private catalogue outside skill required')
        d.mkdir(parents=True,exist_ok=True)
        db=d/'materials.sqlite3'
        if db.is_symlink():raise ValueError('Linked catalogue')
        self.db=sqlite3.connect(db)
        self.db.execute('CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY, family TEXT, tags TEXT, m REAL, signature TEXT UNIQUE, preview BLOB, dh TEXT, evidence TEXT, qa TEXT, local TEXT)')
    def add(self,folder,ident,tags,width_m,sources,qa='UNVERIFIED'):
        from PIL import Image
        import io
        d=Path(folder)
        if not re.fullmatch('[A-Za-z0-9_-]{1,64}',ident) or not all(safe_label(k) for k in tags) or not 0<width_m<1e6:
            raise ValueError("Label or width")
        if qa not in ('UNVERIFIED','REVIEW','PASS'):raise ValueError("Invalid or failing quality status")
        if not directory_clean(d) or not verify_sources(sources):raise PermissionError('Quarantine: privacy or rights')
        sig=records_key(d)
        old=self.db.execute('SELECT id FROM items WHERE signature=?',(sig,)).fetchone()
        if old:return dict(duplicate=old[0],added=False)
        with Image.open(d/FILES[0]) as im:
            q=im.convert('RGB')
            q.thumbnail((256,256))
            q.info.clear()
            buf=io.BytesIO();q.save(buf,format='PNG')
            px=list(q.convert('L').resize((9,8)).getdata())
        dh=sum(int(px[j]>px[j+1]) << i for i,j in enumerate(v for v in range(72) if v%9!=8))
        similar=[k for k,h in self.db.execute('SELECT id,dh FROM items') if (int(h,16)^dh).bit_count()<=7]
        with self.db:
            self.db.execute('INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?,?)',(ident,classify(d),' '.join(tags),width_m,sig,buf.getvalue(),format(dh,'016x'),json.dumps(sources),qa,str(d.resolve())))
        return dict(added=True,similar=similar,sha256=sig)
    def search(self,keyword=''):
        s=keyword.casefold()
        return [dict(id=i,family=f,tags=t,metres=m,state=q) for i,f,t,m,q in self.db.execute(
            'SELECT id,family,tags,m,qa FROM items ORDER BY id') if s in (i+' '+f+' '+t).casefold()]
    def close(self):self.db.close()

