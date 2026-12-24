"""Compare every successful run to archived exact output, even if peers timeout."""
import argparse
from collections import Counter
import csv, json
from pathlib import Path, PureWindowsPath
from dmpbench.algorithms import ALGORITHMS, PHASES


def basename(p):
    return PureWindowsPath(p).name if "\\" in p else Path(p).name


def main():
    p=argparse.ArgumentParser()
    p.add_argument("manifest",type=Path)
    p.add_argument("results",type=Path)
    p.add_argument("--repetitions",type=int,default=3)
    a=p.parse_args()
    items=json.loads(a.manifest.read_text(encoding="utf-8"))["instances"]
    refs={basename(i["path"]): i["archived_output"] for i in items}
    issues=[]; missing=[]; reports={}
    for kind,file,ids in [("timing","timing_raw.csv",range(a.repetitions)),
                          ("memory","timing_raw_memory.csv",["memory"])]:
        path=a.results/file
        with path.open(newline="",encoding="utf-8") as f:
            rows=list(csv.DictReader(f))
        planned={(case,alg,str(rep)) for case in refs for alg in ALGORITHMS for rep in ids}
        keys=set(); ok=0
        for r in rows:
            k=(basename(r["instance_path"]),r["algorithm"],r["run_id"])
            if k in keys or k not in planned:
                issues.append(f"{kind}: duplicate or unexpected key: {k}")
                continue
            keys.add(k)
            if r["status"]!="ok":
                continue
            ok+=1
            ref=refs[k[0]]
            if r["output_digest"]!=ref["output_digest"] or int(r["output_count"])!=ref["output_count"]:
                issues.append(f"{kind}: archived output disagrees at {k}")
            if kind=="timing":
                if r["output_digest_timed"]!=ref["output_digest"]:
                    issues.append(f"timed digest differs at {k}")
                if abs(sum(float(r["T_"+phase]) for phase in PHASES)-float(r["T_total"]))>1e-7:
                    issues.append(f"phase total differs at {k}")
                if any(float(r["T_"+phase])<0 for phase in PHASES):
                    issues.append(f"negative phase time at {k}")
                if k[1]=="wu_2025" and int(r["d_flow_candidates"])!=int(r["output_count"])+int(r.get("cycle_rejections") or 0):
                    issues.append(f"Wu candidate accounting differs at {k}")
        missing.extend([{"kind":kind,"key":k} for k in sorted(planned-keys)])
        reports[kind]={"planned":len(planned),"observed":len(rows),"successful":ok,
                       "status_counts":dict(Counter(r["status"] for r in rows))}
    report={"cases":len(refs),"reports":reports,"missing_records":missing,"disagreements":issues,
            "complete_without_output_disagreement":not(missing or issues)}
    (a.results/"archived_output_audit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    if issues or missing: raise SystemExit("Archived-output audit failed; send results for diagnosis.")


if __name__=="__main__":
    main()
