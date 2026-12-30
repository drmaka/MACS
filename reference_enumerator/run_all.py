"""Execute all available artifacts and record actual process receipts."""
import sys,subprocess,hashlib,json,platform
from pathlib import Path
import scipy,numpy
R=Path(__file__).resolve().parent
OUT=R/'results';OUT.mkdir(exist_ok=True)
def sha(p):
    b=p.read_bytes()
    return {'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def run(args,cwd):
    p=subprocess.run([sys.executable,*args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    r={'command':['python',*args],'cwd':cwd.name,'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    print(cwd.name, args, 'exit',p.returncode)
    return r
runs=[]
runs.append(run(['-m','unittest','discover','-s','tests','-v'],R))
runs.append(run(['experiments/run.py'],R))
# During repository reproduction use the preserved original sources, rather
# than copied snapshots (snapshots used only for this execution receipt).
proto=R.parent/'prototype'
if not proto.exists():proto=R/'prototype_snapshot'
legacy=R.parent.parent
if not (legacy/'acvm_oxygen_test.py').exists():legacy=R/'legacy'
if proto.exists() and all((proto/n).exists() for n in ['core.py','cargo.py','test_core.py','test_cargo.py']):
    runs.append(run(['-m','unittest','discover','-v'],proto))
    proto_hashes={n:sha(proto/n) for n in ['core.py','cargo.py','test_core.py','test_cargo.py']}
else:proto_hashes={}
legacy_names=['acvm_oxygen_test.py','acvm_coupled_test.py','acvm_sensitivity.py','acvm_event.py']
legacy_hashes={}
for n in legacy_names:
    if (legacy/n).exists():
        legacy_hashes[n]=sha(legacy/n);runs.append(run([n],legacy))
files=[p for p in R.rglob('*') if p.is_file() and p.suffix in ('.py','.json','.csv','.tex','.md','.txt') and '__pycache__' not in p.parts and all(x not in p.parts for x in ('legacy','prototype_snapshot')) and p.name!='execution.json']
manifest={'python':sys.version,'platform':platform.platform(),'scipy':scipy.__version__,'numpy':numpy.__version__,'runs':runs,'original_prototype_hashes':proto_hashes,'original_v1_hashes':legacy_hashes,'artifact_hashes':{str(p.relative_to(R)):sha(p) for p in sorted(files)}}
(OUT/'execution.json').write_text(json.dumps(manifest,indent=2)+'\n')
if any(x['exit_code'] for x in runs):sys.exit(1)
