"""Check frozen results in a temporary folder without running the benchmarks."""
import sys, shutil, tempfile, subprocess, hashlib, zipfile, os
from pathlib import Path
root = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("Run with Python assertions enabled.")
data = root / "benchmark_data.zip"
if hashlib.sha256(data.read_bytes()).hexdigest() != "6c18c3098a17c41f3184e8068445bd4fe24fc4a93f8cb9daf49195447492776c":
    raise SystemExit("The benchmark archive has changed.")
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)
    for name in ("Networks.csv","Arcs.csv","verify_tables.py","corpus/corpus_metadata.csv"):
        (dest/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(root/name, dest/name)
    for name in ("fixed_d","all_demand"):
        for path in (root/name).rglob("*.py"):
            if "results" in path.parts:
                continue
            target = dest/path.relative_to(root)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(path,target)
    with zipfile.ZipFile(data) as z:
        z.extractall(dest)
    subprocess.run([sys.executable, str(dest/"verify_tables.py")],check=True,
                   env=dict(os.environ,MPLBACKEND="Agg"))
    import pandas as pd
    for name in ["fixed_d/overall.csv","fixed_d/by_structure.csv","fixed_d/phase_percentages.csv",
                 "fixed_d/fixed_d_medians.csv","fixed_d/profile_counts.csv","fixed_d/case_details.csv",
                 "all_demand/phase_percentages.csv","all_demand/primary_summary.csv",
                 "all_demand/paired_ratios.csv","all_demand/repeated_by_demand.csv",
                 "all_demand/diagnostic_only.csv","all_demand/case_summary.csv"]:
        check=dest/name
        if not check.exists():
            check=dest/"all_demand/observations"/check.name
        pd.testing.assert_frame_equal(pd.read_csv(root/name), pd.read_csv(check),check_exact=False,rtol=1e-9,atol=1e-10)
print("Release verification passed.")
