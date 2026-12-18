"""Regenerate inputs for the local custom storm worker."""
from pathlib import Path
import shutil,subprocess,sys,os
root=Path(__file__).resolve().parent
os.chdir(root)
Path('results').mkdir(exist_ok=True)
def run(*args):
    subprocess.run([sys.executable,*args],check=True)
run('geospatial/extract.py','web/campus.glb','--out','geospatial/outputs')
run('geospatial/connectivity.py')
for tag in ['1m','05m']:
    shutil.copyfile('geospatial/outputs/hydraulic_domain_'+tag+'.npz','hydraulic_domain_'+tag+'.npz')
run('prepare.py')
run('model.py','base0')
run('sites.py')
run('verify.py')
