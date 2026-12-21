"""Restore only this exact static release, without touching unrelated data or config."""
import fcntl
import hashlib
import json
import os
from pathlib import Path

root=Path('/var/www/doma.stroycash.ru')
release=Path('/var/backups/sc-doma-article-objects-20261221')
m=json.loads((release/'manifest.json').read_text());attrs=json.loads((release/'attributes.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with open('/run/lock/sc-doma-article-20261208.lock','a')as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert (release/'receipt.json').is_file()
    assert all(sha(root/n)==h for n,h in m['after'].items())
    for n,h in m['before'].items():
        if h:assert sha(release/(n+'.before'))==h
    for n,h in m['before'].items():
        p=root/n
        if h:
            t=p.with_name('.'+p.name+'.case-pages-rollback');assert not t.exists();a=attrs[n]
            with t.open('xb')as f:f.write((release/(n+'.before')).read_bytes());f.flush();os.fsync(f.fileno())
            os.chmod(t,a['mode']);os.chown(t,a['uid'],a['gid']);os.replace(t,p)
        else:p.unlink()
    assert all((sha(root/n)if(root/n).exists()else None)==h for n,h in m['before'].items())
    print(json.dumps({'rollback':True,'exactOriginals':True,'unrelatedDataUntouched':True}))
