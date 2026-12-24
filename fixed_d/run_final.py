"""Run complete second-round study from Spyder or CMD, with safe checkpointing."""
import argparse, hashlib, json, platform, subprocess, sys, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
METHODS=["lin_1995","forghani_bonani_2017","huang_2020","niu_2020","wu_2025"]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(args,log=None):
    with subprocess.Popen([sys.executable,"-u",*map(str,args)],cwd=ROOT,
                          stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          text=True,errors="replace",bufsize=1) as proc:
        try:
            for line in proc.stdout:
                print(line.rstrip(),flush=True)
                if log:
                    log.write(line); log.flush()
            return proc.wait()
        except KeyboardInterrupt:
            proc.terminate(); proc.wait(); raise

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--smoke",action="store_true",help="five validation cases, one repetition")
    p.add_argument("--tag",default="",help="use a new directory for fresh runs")
    a=p.parse_args()
    if a.tag and (not a.tag.isascii() or not all(c.isalnum() or c in "-_" for c in a.tag)):
        p.error("tag must contain only ASCII letters, digits, hyphen or underscore")
    name="fixed_d_smoke_v2" if a.smoke else "fixed_d_final_v2"
    if a.tag: name+="_"+a.tag
    folder=ROOT/"results"/name
    folder.mkdir(parents=True,exist_ok=True)
    manifest=ROOT/"study"/("smoke_manifest.json" if a.smoke else "fixed_d_complete/manifest.json")
    reps=1 if a.smoke else 3
    items=json.loads(manifest.read_text(encoding="utf-8"))["instances"]
    for item in items:
        if sha(ROOT/item["path"])!=item["input_sha256"]:
            raise SystemExit("Benchmark input hash mismatch: "+item["path"])
    files=sorted([*ROOT.glob("*.py"),*ROOT.glob("dmpbench/*.py")])
    identity={"hashes":{str(f.relative_to(ROOT)):sha(f) for f in files},
              "manifest_sha256":sha(manifest),
              "python":sys.version,"python_executable":sys.executable,
              "platform":platform.platform(),"processor":platform.processor(),
              "computer":platform.node(),"root":str(ROOT)}
    identityfile=folder/"run_identity.json"
    if identityfile.exists() and json.loads(identityfile.read_text(encoding="utf-8"))!=identity:
        raise SystemExit("Refusing to resume with changed code, environment or directory; use --tag.")
    identityfile.write_text(json.dumps(identity,indent=2),encoding="utf-8")
    print(f"{len(items)} cases, {len(METHODS)} methods, {reps} repetitions. 600 s per run, separate memory pass.")
    with (folder/"validation_log.txt").open("w",encoding="utf-8") as log:
        if run([ROOT/"validate_published.py"],log):
            raise SystemExit("Pre-run validation failed. Contact Majid/assistant before proceeding.")
    # Preserve exact prior rotation (the existing study runner rotates the order
    # once per repetition). No selective timeout changes.
    rc=run([ROOT/"run_study.py",manifest,"--algorithms",*METHODS,
            "--repetitions",reps,"--timeout",600,"--memory","once",
            "--memory-timeout",600,"--output",folder/"timing_raw.csv","--no-summary"])
    audit_rc=run([ROOT/"audit_rerun.py",manifest,folder,"--repetitions",reps])
    if (folder/"timing_raw.csv").exists():
        sum_rc=run([ROOT/"summarize_results.py",folder/"timing_raw.csv",
            "--memory",folder/"timing_raw_memory.csv","--manifest",manifest,
            "--output-dir",folder/"summary"])
    else:
        sum_rc=1
    archive=ROOT/"results"/(name+"_results.zip")
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for file in sorted(folder.rglob("*")):
            if file.is_file(): z.write(file,arcname=str(file.relative_to(folder.parent)))
        z.write(manifest,arcname="study/manifest.json")
    print(f"Please send: {archive}",flush=True)
    if rc or audit_rc:
        raise SystemExit("Study or audit reported an issue. Send the results ZIP anyway.")
    if sum_rc:
        print("Raw results and audits saved. Optional plotting/summary failed; send ZIP anyway.")
    else:
        print("Experiment complete. Recorded timeouts and errors are preserved.")

if __name__=="__main__":
    main()
