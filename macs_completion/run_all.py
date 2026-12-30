"""Record actual execution logs/hashes for new research only."""
import hashlib,json,platform,subprocess,sys,time
from pathlib import Path
import scipy,numpy
R=Path(__file__).resolve().parent;OUT=R/'results'
BASE=R.parent/'reference_enumerator'
if not BASE.is_dir():BASE=R.parent/'acvm_research'
def hashes(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
runs=[]
for args in (['-m','unittest','discover','-s','tests','-v'],['experiments/run.py']):
    t=time.perf_counter();p=subprocess.run([sys.executable,*args],cwd=R,text=True,capture_output=True)
    runs.append({'command':['python',*args],'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':time.perf_counter()-t})
    print(p.stdout,p.stderr,sep='',end='');print('Exit:',p.returncode,flush=True)
    if p.returncode:break
manifest={'scope':'new independent MACS evidence only','python':sys.version,'platform':platform.platform(),'numpy':numpy.__version__,'scipy':scipy.__version__,'commands':runs,
  'prior_inputs':{k:hashes(BASE/k) for k in ['src/acvm.py','data/benchmark.json','results/portfolios.csv','results/summary.json']},
  'files':{str(p.relative_to(R)):hashes(p) for p in sorted(R.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='execution.json'}}
(OUT/'execution.json').write_text(json.dumps(manifest,indent=2)+'\n')
sys.exit(int(any(x['exit_code'] for x in runs)))
