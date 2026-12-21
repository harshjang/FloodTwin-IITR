"""Run after static_build.py with FFmpeg configured with Flite."""
from pathlib import Path
import json,subprocess,tempfile
def build(out,cache=None):
 rows=[s.split('|') for s in Path('walk.txt').read_text().splitlines()]
 with tempfile.TemporaryDirectory() as tmp:
  f=Path(tmp)/'voice.txt'
  for i,row in enumerate(rows):
   dest=out/f'voice{i}.mp3'
   if cache:dest.write_bytes((cache/f'{i}.mp3').read_bytes())
   else:
    f.write_text(row[3])
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i',f'flite=textfile={f}:voice=slt','-af','atempo=0.97,apad=pad_dur=0.8','-b:a','48k',str(dest)],check=True)
 (out/'walkthrough.html').write_text(Path('walkthrough.template.html').read_text().replace('DATAHERE',json.dumps(rows)))
if __name__=='__main__':build(Path('dist'))
