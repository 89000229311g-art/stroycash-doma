"""Apply only the ten pinned public static files, preserving unrelated site changes."""
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

os.umask(0o077)
bundle=json.load(sys.stdin)
root=Path('/var/www/doma.stroycash.ru')
release=Path('/var/backups/sc-doma-archive-objects-20261221')
m=bundle['manifest']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,b,a):
    t=p.with_name('.'+p.name+'.case-pages-stage');assert not t.exists()
    with t.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
    os.chmod(t,a['mode']);os.chown(t,a['uid'],a['gid']);os.replace(t,p)
allowed=set(['images/sc-lesnaya-podkova-1.webp', 'images/sc-lesnaya-podkova-2.webp', 'images/sc-lesnaya-podkova-4.webp', 'case-lesnaya-podkova.html', 'images/sc-dvoryanskoe-ozero-1.webp', 'images/sc-dvoryanskoe-ozero-2.webp', 'images/sc-dvoryanskoe-ozero-3.webp', 'case-dvoryanskoe-ozero.html', 'index.html', 'sitemap.xml'])
assert set(m['before'])==set(m['after'])==set(bundle['files'])==allowed
with open('/run/lock/sc-doma-article-20261208.lock','a')as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert not release.exists()
    for n,h in m['before'].items():
        p=root/n;assert not p.is_symlink()
        assert (sha(p)if p.exists()else None)==h,n
        content=base64.b64decode(bundle['files'][n],validate=True)
        assert hashlib.sha256(content).hexdigest()==m['after'][n]
    release.mkdir(mode=0o700)
    attrs={}
    for n,h in m['before'].items():
        p=root/n;st=(p if p.exists()else root/'index.html').stat()
        attrs[n]={'mode':st.st_mode&0o777,'uid':st.st_uid,'gid':st.st_gid}
        if h:
            (release/(n+'.before')).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,release/(n+'.before'));os.chmod(release/(n+'.before'),0o600)
    (release/'manifest.json').write_text(json.dumps(m))
    (release/'attributes.json').write_text(json.dumps(attrs))
    (release/'rollback.py').write_bytes(base64.b64decode(bundle['rollback'],validate=True));os.chmod(release/'rollback.py',0o700)
    changed=[]
    try:
        order=sorted(allowed)
        for n in order:
            p=root/n;assert (sha(p)if p.exists()else None)==m['before'][n]
            put(p,base64.b64decode(bundle['files'][n],validate=True),attrs[n]);changed.append(n)
        assert all(sha(root/n)==h for n,h in m['after'].items())
    except Exception:
        for n in reversed(changed):
            p=root/n;assert sha(p)==m['after'][n]
            if m['before'][n]:put(p,(release/(n+'.before')).read_bytes(),attrs[n])
            else:p.unlink()
        raise
    result={'installed':True,'github':bundle['github'],'newPages':2,'existingFilesChanged':2,'newImages':6,'serviceRestarted':False,'after':m['after']}
    (release/'receipt.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
