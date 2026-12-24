"""Run the frozen all-demand design. Use --smoke for two small cases only."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from dmpbench.all_algorithms import ALGORITHMS
from dmpbench.runner import environment_record
from reports import summary

ROOT = Path(__file__).resolve().parent
MANIFEST = Path('study/all_demand_final/manifest.json')
LIMIT = 1200
NAMES = list(ALGORITHMS)
VERSION = '2.1.0'

def now():
    return datetime.now(timezone.utc).isoformat()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def atomic(path, data):
    temp = path.with_suffix('.tmp')
    with temp.open('w',encoding='utf-8') as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.flush()
        os.fsync(out.fileno())
    temp.replace(path)

def acquire(folder):
    # An OS file lock releases automatically after interruption.
    guard = (folder/'run.lock').open('a+b')
    guard.seek(0)
    try:
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError as ex:
        raise RuntimeError('Close the other running copy before resuming.') from ex
    return guard

def schedule(cases):
    for c in cases:
        for rep in range(3):
            for name in NAMES[rep:]+NAMES[:rep]:
                yield c['path'],name,str(rep)
    for c in cases:
        for name in NAMES:
            yield c['path'],name,'memory'

def execute(src, name, rep):
    row=dict(instance_path=src,algorithm=name,run_id=rep,started_utc=now(),steps=[])
    start=time.perf_counter()
    cmd=[sys.executable,'-B','worker.py',src,name,rep]
    try:
        proc=subprocess.run(cmd,capture_output=True,timeout=LIMIT)
        stdout=proc.stdout
        if proc.returncode:
            row.update(status='error',error=proc.stderr.decode('utf-8','replace')[-3000:].replace(str(ROOT),'.'))
        else:
            row['status']='ok'
    except subprocess.TimeoutExpired as ex:
        stdout=ex.stdout or b''
        row.update(status='timeout',timeout_seconds=LIMIT)
    row.update(process_wall_seconds=time.perf_counter()-start,finished_utc=now())
    complete=False
    for line in stdout.splitlines():
        try:
            kind, data=json.loads(line)
        except ValueError:
            if row['status']=='timeout':continue
            raise
        if kind=='step':
            row['steps'].append(data)
        elif kind=='result' and row['status']=='ok':
            row.update(data)
            row['run_id']=rep
            complete=True
    if row['status']=='ok' and not complete:
        row.update(status='error',error='Missing worker result')
    return row

def prepare(folder,smoke):
    expected=read(Path('checksums.json'))
    for file, digest in expected.items():
        if sha(Path(file))!=digest:
            raise RuntimeError('Changed file: '+file+'. Extract the original package in a fresh folder.')
    info=read(MANIFEST)
    cases=info['instances']
    if len(cases)!=37 or sum(c['dmax'] for c in cases)!=253 or sum(len(c['archived_d']) for c in cases)!=94:
        raise ValueError('Unexpected corpus')
    if smoke:
        cases=[cases[0],cases[2]]
    config=dict(version=VERSION,mode='smoke' if smoke else 'full',repetitions=3,
        timeout_seconds=LIMIT, memory_timeout_seconds=LIMIT, memory_runs=1,
        max_paths=1000000,algorithms=NAMES,hashed_files=expected,
        run_script_sha256=sha(Path('run_final.py')),networks=len(cases),
        platform=environment_record(),machine_fingerprint=hashlib.sha256(
            (os.environ.get('COMPUTERNAME','')+'|'+sys.executable).encode()).hexdigest())
    config_path=folder/'run_config.json'
    if config_path.exists():
        old=read(config_path)
        if config!={k:v for k,v in old.items() if k!='started_utc'}:
            raise RuntimeError('Resume requires the same Python, computer, files and study settings.')
    else:
        if list(folder.glob('records/*.json')):raise RuntimeError('Missing configuration for saved results.')
        atomic(config_path,dict(config,started_utc=now()))
    print('Validating pivot enumeration, published examples and small networks...',flush=True)
    result=subprocess.run([sys.executable,'-B','validate.py'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (folder/'validation_log.txt').write_bytes(result.stdout)
    if result.returncode:
        print(result.stdout.decode('utf-8','replace'))
        raise RuntimeError('Validation stopped. See validation_log.txt.')
    print('Validation passed. The expected Yeh-Zuo omissions are recorded separately.',flush=True)
    atomic(folder/'manifest.json',dict(info,instances=cases,mode=config['mode']))
    return cases

def pack(folder,archive):
    temp=archive.with_suffix('.tmp')
    with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.rglob('*')):
            if f.is_file() and f.suffix in {'.json','.txt','.csv'}:
                z.write(f,f.relative_to(folder).as_posix())
        for f in sorted(Path('study/all_demand_final/instances').glob('*.json')):
            z.write(f,f.as_posix())
        z.write('RESULTS_GUIDE.txt')
        z.write('study/all_demand_final/terminal_selection.json')
        for file in sorted(Path('.').glob('*.py'))+sorted(Path('dmpbench').glob('*.py')):
            z.write(file,'source/'+file.as_posix())
    with zipfile.ZipFile(temp) as z:
        if z.testzip() is not None:raise IOError('ZIP verification failed')
    temp.replace(archive)

def run(smoke):
    os.chdir(ROOT)
    tag='all_demand_smoke_v21' if smoke else 'all_demand_final_v21'
    folder=Path('results')/tag
    archive=folder.with_name(tag+'_results.zip')
    saved=folder/'records'
    saved.mkdir(parents=True,exist_ok=True)
    with acquire(folder):
        cases=prepare(folder,smoke)
        plan=list(schedule(cases))
        jobs=[]
        print(f'{tag} | {len(plan)} jobs | 1,200 seconds per whole job. Long pauses are normal.',flush=True)
        resumed=0
        for i,(src,name,rep) in enumerate(plan,1):
            checkpoint=saved/f'{i:04}.json'
            if checkpoint.exists():
                row=read(checkpoint)
                resumed+=1
                if (row['instance_path'],row['algorithm'],row['run_id'])!=(src,name,rep):
                    raise RuntimeError('Saved job does not match plan')
            else:
                print(f'[{i}/{len(plan)}] {Path(src).stem} | {name} | {rep}',flush=True)
                row=execute(src,name,rep)
                atomic(checkpoint,row)
                print('  '+row['status']+f"  {row['process_wall_seconds']:.2f} s",flush=True)
                if row['status']=='error':print(row['error'],flush=True)
            jobs.append(row)
        if resumed: print(f'Reused {resumed} completed jobs.')
        audit=summary(folder,jobs,cases)
        pack(folder,archive)
        print(f"Completed {len(jobs)} jobs. Timeouts: {audit['timeouts']}. Audit issues: {len(audit['issues'])}.")
        if smoke:
            print('Smoke test only. For the full comparison run: python run_final.py')
        else:
            print('Please send this ZIP, including any recorded timeouts or audit issues:')
        print(archive.resolve())
        if audit['issues'] or (smoke and audit['timeouts']):raise SystemExit(2)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke',action='store_true')
    try:
        run(parser.parse_args().smoke)
    except KeyboardInterrupt:
        print('\nStopped. Use the same command to resume from the last completed job.')
        raise SystemExit(130)
