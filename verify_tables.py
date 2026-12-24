"""Verify archived results with Python, NumPy and pandas. Run with assertions enabled."""
if not __debug__:
    raise RuntimeError("Please run with assertions enabled.")
import pandas as pd, numpy as np,json,hashlib, itertools
from pathlib import Path
home=Path(__file__).resolve().parent
r=home/'all_demand/observations'
load=lambda p:json.loads(p.read_text())
co=load(r/'run_config.json')
pkg=home/'all_demand'
for k,v in co['hashed_files'].items():
 assert hashlib.sha256((pkg/k).read_bytes()).hexdigest()==v

refs={x['path']:x for x in load(r/'manifest.json')['instances']}
assert list(refs.values())==load(pkg/'study/all_demand_final/manifest.json')['instances']
for k,v in refs.items():assert hashlib.sha256((r/k).read_bytes()).hexdigest()==v['sha256']
A=co['algorithms'];F,Y,D,B,L,N=A
ph=['T_'+x for x in 'pre search map dup verify output'.split()]
records=[load(p) for p in sorted((r/'records').glob('*.json'))]
assert len(records)==888 and set((d['instance_path'],d['algorithm'],d['run_id']) for d in records)==set(itertools.product(refs,A,['0','1','2','memory']))
for d in records:
 x=refs[d['instance_path']]
 if d['status']!='ok':
  assert d['status']=='timeout';print(d['instance_path'],d['algorithm'],d['run_id']);continue
 if d['algorithm']!=D:assert d['output_digest']==x['digest'] and d['levels']==x['levels'] and d['output_count']==x['total']
 if d['run_id']!='memory':
  assert abs(sum(d[k] for k in ph)+d['unassigned_seconds']-d['T_total'])<1e-6 and abs(d['wall_total_external']-d['checkpoint_seconds']-d['T_total'])<1e-7
  if d['algorithm'] in [L,F,N]:
   assert len(d['steps'])==x['dmax']
   for j,ss in enumerate(d['steps'],1):
    assert all(ss[k]==v for k,v in x['levels'][str(j)].items())
    if d['algorithm']==F:assert ss['bounded_flow_vectors_examined']==x['pivot_counts'][j-1]
a=pd.DataFrame(records)
b=a[(a.run_id!='memory')&(a.status=='ok')]
k=['instance_path','algorithm']
t=b.groupby(k).median(numeric_only=True).reset_index()
p=t.pivot(index='instance_path',columns='algorithm',values='T_total').drop(columns=D)
m=a[(a.run_id=='memory')].groupby('algorithm').peak_memory_bytes.agg(['count','median','max'])

assert len(p)==37 and p.notna().all().all()
assert sum(x['dmax'] for x in refs.values())==253
assert (a.status!='ok').sum()==5 and len(b)==663
assert len(b[b.algorithm!=D])==555
for _,record in a[(a.run_id=="memory") & (a.status=="ok")].iterrows():
    group=b[(b.instance_path==record.instance_path)&(b.algorithm==record.algorithm)]
    assert len(group)==3 and group.output_digest.eq(record.output_digest).all()
out=p.agg(['median','mean','max']).T
out['first']=p.idxmin(axis=1).value_counts().reindex(p.columns,fill_value=0)
out['memory_MB']=m['median']/1e6
out['peaks']=m['count']
print("Table 14",out.to_string(),sep=chr(10))
assert out['first'].to_dict()=={F:0,L:7,N:0,B:20,Y:10}
shares=t[ph+['unassigned_seconds']].div(t.T_total,axis=0).groupby(t.algorithm).median()*100
print("Table 15, all demands including diagnostic",shares.round(2).to_string(),sep=chr(10))
shares.rename(columns={'unassigned_seconds':'Other_pct'}).to_csv(pkg/'phase_percentages.csv')
d=t[t.algorithm==D]
assert len(d)==36 and sum(d.output_count)==126264 and sum(refs[x]['total'] for x in d.instance_path)==279874
assert sum(d.output_count==d.instance_path.map(lambda x:refs[x]['total']))==12
print("Diagnostic completeness verified on 12 of 36 completed networks.")
nets=pd.read_csv(home/'Networks.csv').set_index('case')
edges=pd.read_csv(home/'Arcs.csv')
byname={Path(x).name:x for x in refs}
assert len(nets)==94 and len(edges)==1838 and set(nets.network)==set(byname)
expected={}
for case,row in nets.iterrows():
    g=load(home/row.input_file)
    key=byname[row.network]
    h=load(pkg/key)
    assert all(g[k]==h[k] for k in ('n','source','sink','edges'))
    assert [row.nodes,row.source,row.sink,row.demand,row.max_flow]==[g['n'],g['source'],g['sink'],g['demand'],refs[key]['dmax']]
    arcs=edges[edges['case']==case].sort_values('arc_position')
    assert row.arcs==len(arcs) and arcs[['tail','head','capacity']].values.tolist()==g['edges']
    ref=refs[key]['levels'][str(row.demand)]
    assert row.outputs==ref['output_count']
    expected[case]=ref['output_digest']

import subprocess,sys
fixed=pd.read_csv(home/'fixed_d/data/fixed_d_final_v2/timing_raw.csv')
cases=fixed.instance_path.str.replace(chr(92),'/').str.split('/').str[-1]
assert fixed.output_digest.eq(cases.map(expected)).all()
assert hashlib.sha256((pkg/'run_final.py').read_bytes()).hexdigest()==co['run_script_sha256']
assert len(pd.read_csv(home/'corpus/corpus_metadata.csv'))==101
subprocess.run([sys.executable,str(home/'fixed_d/verify.py')],check=True)
print("Checked the 94 fixed cases, 37 networks and 253 levels.")
summary=pd.read_csv(r/'primary_summary.csv').set_index('algorithm').loc[out.index]
for col,field in [('median','median_s'),('mean','mean_s'),('max','maximum_s'),('first','fastest_joint'),('memory_MB','median_peak_MB'),('peaks','memory_successes')]:
    np.testing.assert_allclose(out[col],summary[field],rtol=1e-9,atol=1e-10)
