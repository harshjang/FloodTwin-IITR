"""Recover the published replay assets from pinned, hashed static files."""
import gzip,hashlib,json,sys,shutil
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

root=Path(__file__).resolve().parent
index=json.loads((root/'release.json').read_text())
source=sys.argv[1] if len(sys.argv)>1 else index['site']
target=root/'web'
target.mkdir(exist_ok=True)
def fetch(name):
    if source.startswith('https://'):
        with urlopen(source.rstrip('/')+'/'+name,timeout=90) as r: data=r.read()
    else:data=(Path(source)/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=index['chunks'][name]:raise ValueError('Wrong chunk '+name)
    return data
with ThreadPoolExecutor(4) as pool:
    for name,(parts,size,base) in index['files'].items():
        data=gzip.decompress(b''.join(pool.map(fetch,parts)))
        if base:
            import numpy as np
            data=(np.frombuffer(data,dtype='<u2') ^ np.fromfile(target/base,dtype='<u2')).tobytes()
        if len(data)!=size or hashlib.sha256(data).hexdigest()!=index['hashes'][name]:raise ValueError(name)
        (target/name).write_bytes(data)
print('Restored and verified',len(index['files']),'assets')

(target/'domain.dat').write_bytes(fetch('domain.dat'))

