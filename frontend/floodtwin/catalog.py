import json
from pathlib import Path
def read(n):return json.loads(Path('web/'+n+'.json').read_text())['summary']
data={'design':[read('base0')]+[read('plan'+str(i)) for i in range(1,8)],'era':[read('era0'),read('era7')],'sensitivity':{p.stem[12:]:json.loads(p.read_text())['peak'] for p in sorted(Path('results').glob('sensitivity_*.json'))}}
print(data['sensitivity'])
Path('web/catalog.json').write_text(json.dumps(data))
