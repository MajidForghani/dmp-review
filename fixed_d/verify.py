"""Check the recorded measurements and rebuild manuscript summaries."""
from pathlib import Path
import pandas as pd, numpy as np, json,hashlib,zipfile,io
home=Path(__file__).resolve().parent
root=home/'data';r=root/'fixed_d_final_v2'
meta=json.loads((root/'study/manifest.json').read_text())['instances']
refs={Path(i['path']).name:i for i in meta}
ident=json.loads((r/'run_identity.json').read_text())
config=json.loads((r/'run_config.json').read_text())
assert len(refs)==94
methods=config['algorithms']
assert len(methods)==5
pkg=home
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
assert sha(root/'study/manifest.json')==ident['manifest_sha256']==sha(pkg/'study/fixed_d_complete/manifest.json')
for k,v in ident['hashes'].items():assert sha(pkg/k.replace('\\','/'))==v
for i in meta:assert sha(pkg/i['path'])==i['input_sha256']
def read(name,n):
 a=pd.read_csv(r/name,float_precision='round_trip')
 a['case']=a.instance_path.str.replace('\\','/',regex=False).str.split('/').str[-1]
 assert set(a.case)==set(refs) and a.status.eq('ok').all()
 assert set(a.algorithm)==set(methods) and len(a)==94*5*n and not a.duplicated(['case','algorithm','run_id']).any()
 assert set(a.run_id)==(set(range(3)) if n==3 else {'memory'})
 for t in a.itertuples():
  obj=refs[t.case];ref=obj['archived_output']
  assert t.demand==obj['demand'] and t.output_digest==ref['output_digest'] and t.output_count==ref['output_count']
 return a
a=read('timing_raw.csv',3);b=read('timing_raw_memory.csv',1)
ph=['T_'+s for s in ['pre','search','map','dup','verify','output']]
assert np.allclose(a[ph].sum(axis=1),a.T_total,rtol=0,atol=1e-8) and a.output_digest.eq(a.output_digest_timed).all()
assert (a[ph]>=0).all().all()
key=['case','algorithm']
t=a.groupby(key).median(numeric_only=True).join(b.set_index(key).peak_memory_bytes).reset_index()
t['family']=t.case.map(lambda k:refs[k]['family'])
t['MB']=t.peak_memory_bytes/1e6
t['method']=t.algorithm.str[0].str.upper()
p=t.pivot(index='case',columns='method',values='T_total')[list('LFHNW')]
ratio=p.div(p.min(axis=1),axis=0)
assert ratio.eq(1).sum(axis=1).eq(1).all()
names=dict(zip('LFHNW',['Lin et al. (1995)','Forghani-elahabad and Bonani (2017)','Huang et al. (2020)','Niu et al. (2020)','Wu (2025)']))
assert b.peak_memory_bytes.gt(0).all()
for k,obj in refs.items():
 assert (a[a.case==k].instance_path==obj['path']).all()
assert (a.groupby(key).size()==3).all()
assert (a.groupby(key).output_count.nunique()==1).all()
def stats(q):
 x=q.agg(['count','median','mean','max']).T
 x['fastest']=q.eq(q.min(axis=1),axis=0).sum()
 x['median_peak_MB']=t[t.case.isin(q.index)].groupby('method').MB.median()
 x['maximum_peak_MB']=t[t.case.isin(q.index)].groupby('method').MB.max()
 return x.rename(index=names)
overall=stats(p)
print(overall.to_string())
overall.to_csv(home/'overall.csv')
pd.concat({f:stats(p.loc[g.case.unique()]) for f,g in t.groupby('family')},names=['family','method']).to_csv(home/'by_structure.csv')
medians=p.rename(columns=names)
medians.to_csv(home/'fixed_d_medians.csv')
counts=pd.DataFrame({x:(ratio<=x).sum() for x in [1,2,10]}).rename(index=names)
counts.to_csv(home/'profile_counts.csv')
t[ph].div(t.T_total,axis=0).groupby(t.method).median().mul(100).rename(index=names).to_csv(home/'phase_percentages.csv')
t[['case','algorithm','family','output_count','T_total','MB']+ph+['raw_path_flows','bounded_flow_vectors_examined','arc_bound_rejections','binding_flow_vectors','beta_complete','boxes_examined','circulation_tests','d_flow_candidates','cycle_rejections','dd_nodes','dd_invalid_subproblems','distinct_candidates','duplicate_candidates_removed','minimality_rejections']].to_csv(home/'case_details.csv',index=False)
w=a.pivot(index=['case','run_id'],columns='algorithm',values='T_total').idxmin(axis=1).unstack()
print('Same fastest method across all three repetitions:',sum(w.nunique(axis=1)==1))
print('First places excluding cases with best median below 1 ms:')
print(stats(p[p.min(axis=1)>=.001]).fastest)
f=t[t.method=='F']
assert (f.bounded_flow_vectors_examined==f.raw_path_flows+f.arc_bound_rejections).all()
u=t[t.method=='W']
assert (u.d_flow_candidates==u.output_count+u.cycle_rejections.fillna(0)).all()
print('All 1,410 timings and 470 memory records agree with the archived outputs.')
import runpy
runpy.run_path(str(home/'plot_fixed.py'))
