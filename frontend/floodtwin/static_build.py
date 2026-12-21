"""Create a self-contained static hosting directory. Includes the public solver."""
from pathlib import Path
from shutil import copyfile
from hashlib import sha256
import gzip,json
import numpy as np
web=Path('web');dest=Path('dist');dest.mkdir(exist_ok=True)
html=(web/'index.html').read_text().replace('<body>', '<body data-worker="true">').replace('<script src="app.js">','<script src="loader.js"></script><script src="app.js">').replace('Local · Research build','Research model')
html=html.replace('Custom solver','Custom rainfall').replace('max=60 value=15','max=60 value=1').replace('Choose measures below.', 'Runs on this device. Keep this tab open. Long storms can take tens of minutes.')
from browser_domain import export
export(dest)
(dest/'index.html').write_text(html)
copyfile(web/'app.js',dest/'app.js');copyfile('THREE-LICENSE.txt',dest/'THREE-LICENSE.txt')
keys=['campus.glb','sites.json','catalog.json','gridReport.json']+[x+'.bin' for x in 'ground eligible road interior slope_deg contributing_area depression_depth pulseGrid stormGrid'.split()]
keys+=[n+e for n in ['base0','era0','era7']+['plan'+str(i) for i in range(1,8)] for e in ['.bin','.json']]
manifest={}
for name in keys:
 raw=(web/name).read_bytes()
 baseline=('base0.bin' if name.startswith('plan') else 'era0.bin' if name=='era7.bin' else '') if name.endswith('.bin') else ''
 encoded=raw
 if baseline:
  base=np.fromfile(web/baseline,dtype='<u2')
  encoded=(np.frombuffer(raw,dtype='<u2') ^ base).tobytes()
 data=gzip.compress(encoded,compresslevel=5,mtime=0)
 parts=[]
 for i in range(0,len(data),4000000):
  part=data[i:i+4000000]
  fname=sha256(part).hexdigest()[:24]+'.dat'
  (dest/fname).write_bytes(part)
  parts.append(fname)
 decoded=gzip.decompress(b''.join((dest/f).read_bytes() for f in parts))
 if baseline:decoded=(np.frombuffer(decoded,dtype='<u2') ^ base).tobytes()
 assert decoded==raw
 manifest[name]=[parts,len(raw),baseline]
(dest/'loader.js').write_text('const files='+json.dumps(manifest)+''';
const fetchOriginal=window.fetch.bind(window)
const cached=new Map()
async function unpack(name){
 const [parts,size,base]=files[name]
 const buffers=await Promise.all(parts.map(async part=>{
  let r=await fetchOriginal(part);if(!r.ok)throw Error('Missing asset for '+name)
  return r.arrayBuffer()
 }))
 const raw=await new Response(new Blob(buffers).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 if(raw.byteLength!==size)throw Error('Invalid size for '+name)
 if(base){
  const original=new Uint16Array(await getAsset(base)),delta=new Uint16Array(raw)
  for(let i=0;i<delta.length;i++)delta[i]^=original[i]
 }
 return raw
}
function getAsset(name){
 if(name!=='base0.bin'&&name!=='era0.bin')return unpack(name)
 if(!cached.has(name))cached.set(name,unpack(name).catch(e=>{cached.delete(name);throw e}))
 return cached.get(name)
}
window.fetch=async input=>{
 const name=(input.url||String(input)).split('/').pop()
 if(!Object.hasOwn(files,name))return fetchOriginal(input)
 const raw=await getAsset(name)
 return new Response(raw,{headers:{'Content-Length':String(raw.byteLength)}})
}
''')
print('Verified',len(keys),'assets')


# Preserve the notices for bundled JavaScript dependencies.
with (dest/'NOTICE.txt').open('w') as out:
 for module in sorted(Path('node_modules').glob('*')):
  if module.name.startswith(('.', '@','esbuild')):continue
  for file in module.iterdir():
   if file.name.lower().startswith('license') and file.is_file():
    print(module.name,file.read_text(),sep='\n',file=out)

# Original campus texture uses UV = (x/500, z/222). Keep north at the top.
import struct
with (web/'campus.glb').open('rb') as glb:
 glb.seek(12)
 length,kind=struct.unpack('<II',glb.read(8))
 model=json.loads(glb.read(length))
 glb.read(8)
 image=model['images'][0]
 assert image['mimeType']=='image/jpeg'
 view=model['bufferViews'][image['bufferView']]
 glb.seek(view.get('byteOffset',0),1)
 (dest/'campus.jpg').write_bytes(glb.read(view['byteLength']))

# Recompute the four replay cases whenever the domain or solver is rebuilt.
import subprocess
subprocess.run(['node','build_comparison.cjs'],check=True)
copyfile(web/'guide.html',dest/'guide.html')
for script in ['check_waves.cjs','build_waves.cjs','build_stress.cjs','check_lab.mjs']:
 subprocess.run(['node',script],check=True)

# Keep the shareable tour independent of the owner-only simulator.
from shutil import copytree
tour = dest / 'tour'
copytree(Path(__file__).resolve().parents[2] / 'judges' / 'public', tour, dirs_exist_ok=True)
page = tour / 'index.html'
page.write_text(page.read_text(encoding='utf-8').replace('</header>', '<a href="../">Simulator</a><a href="../guide.html">Full guide</a></header>'), encoding='utf-8')
