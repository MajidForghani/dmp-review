"""Rebuild all tables from checkpoint records without rerunning the algorithms."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median, mean, geometric_mean
from dmpbench.all_algorithms import PHASES, ALGORITHMS

FB, YEH, DIAG, BAI, LIN, NIU = ALGORITHMS
EXACT = (FB, YEH, BAI, LIN, NIU)
CLOCKS = ['T_'+k for k in PHASES]

def table(file, rows):
    cols = list(dict.fromkeys(k for row in rows for k in row))
    with file.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f,fieldnames=cols)
        writer.writeheader()
        writer.writerows(rows)

def summary(dest, jobs, manifest):
    by_id = {r['path']:r for r in manifest}
    timings, memory, levels, partial, problems = [], [], [], [], []
    groups = defaultdict(list)
    for row in jobs:
        src, name, rep = row['instance_path'],row['algorithm'],row['run_id']
        case = by_id[src]
        key = dict(instance=Path(src).stem, family=case['family'], algorithm=name,run_id=rep)
        flat = {k:v for k,v in row.items() if k not in ('levels','steps')}
        flat.update(key)
        (memory if rep=='memory' else timings).append(flat)
        groups[src,name].append(flat)
        issues = []
        for step in row.get('steps',[]):
            d = step['d']
            ref = case['levels'][str(d)]
            match = all(step[k]==v for k,v in ref.items())
            correct_count = name!=FB or (step['bounded_flow_vectors_examined']==case['pivot_counts'][d-1]
                             ==step['raw_path_flows']+step['arc_bound_rejections'])
            partial.append(dict(key, sweep_status=row['status'],matches=match,
                                correct_pivot_count=correct_count,**step))
            if not (match and correct_count): issues.append(f'level {d} check failed')
        if row['status']=='ok':
            exact = row['output_digest']==case['digest'] and row['output_count']==case['total']
            per_level = row['levels']==case['levels']
            flat['reference_match'] = exact and per_level
            flat['coverage'] = row['output_count']/case['total']
            if not flat['reference_match'] and name!=DIAG: issues.append('reference mismatch')
            if sum(v['output_count'] for v in row['levels'].values())!=row['output_count']:
                issues.append('level totals inconsistent')
            for d,ref in case['levels'].items():
                got = row['levels'].get(d,{'output_count':0,'output_digest':''})
                levels.append(dict(key,d=int(d),archived_fixed_d=int(d) in case['archived_d'],
                                   expected=ref['output_count'],matches=ref==got,**got))
            if rep!='memory':
                if abs(sum(row[k] for k in CLOCKS)-row['phase_sum'])>1e-7 or row['T_total']<=0:
                    issues.append('phase sum failed')
                if name in (FB,LIN,NIU) and ([x['d'] for x in row['steps']]!=list(range(1,case['dmax']+1))
                                 or row['fixed_d_calls']!=case['dmax']):
                    issues.append('incomplete sweep')
            elif row['peak_memory_bytes']<=0:
                issues.append('invalid memory peak')
        elif row['status']!='timeout':
            issues.append(row.get('error','worker error'))
        if issues:
            problems.append(dict(key,issues=issues))
    table(dest/'timing_raw.csv',timings)
    table(dest/'timing_raw_memory.csv',memory)
    table(dest/'output_by_demand.csv',levels)
    table(dest/'repeated_by_demand.csv',partial)
    cases, joint, win, status = [], {}, Counter(), {}
    for src, case in by_id.items():
        times = {}
        for name in ALGORITHMS:
            rows = groups[src,name]
            good = [r for r in rows if r['status']=='ok']
            timed = [r for r in good if r['run_id']!='memory']
            mem = [r for r in good if r['run_id']=='memory']
            if len({r['output_digest'] for r in good})>1:
                problems.append(dict(instance=src,algorithm=name,issues=['inconsistent digests between runs']))
            item = dict(instance=Path(src).stem, family=case['family'],algorithm=name,
                        dmax=case['dmax'], expected=case['total'],completed_times=len(timed),
                        timeouts=sum(r['status']=='timeout' and r['run_id']!='memory' for r in rows),
                        memory_status=next((r['status'] for r in rows if r['run_id']=='memory'),'missing'),
                        peak_MB=mem[0]['peak_memory_bytes']/1e6 if mem else None)
            if good:
                item.update(output_count=good[0]['output_count'],reference_match=all(r['reference_match'] for r in good),
                            coverage=good[0]['coverage'])
            if len(timed)==3:
                for k in timed[0]:
                    if k in ('run_id','started_utc','finished_utc','reference_match','coverage'):continue
                    if all(isinstance(r.get(k),(int,float)) for r in timed):
                        item[k]=median(r[k] for r in timed)
                item['min_s']=min(r['T_total'] for r in timed)
                item['max_s']=max(r['T_total'] for r in timed)
                if name in EXACT and item['reference_match']: times[name]=item['T_total']
            cases.append(item)
        if len(times)==len(EXACT):
            joint[src]=times
            for n in times:
                if times[n]==min(times.values()):win[n]+=1
    table(dest/'case_summary.csv',cases)
    overall, comparisons, shares = [], [], []
    for name in ALGORITHMS:
        rows = [r for r in cases if r['algorithm']==name]
        rr = [r for r in rows if 'T_total' in r and r['reference_match']]
        status[name]=dict(timing=dict(Counter(r['status'] for r in timings if r['algorithm']==name)),
                          memory=dict(Counter(r['status'] for r in memory if r['algorithm']==name)))
        if name==DIAG: continue
        ts=[r['T_total'] for r in rr]
        mb=[r['peak_MB'] for r in rows if r['peak_MB'] is not None and r['reference_match']]
        overall.append(dict(algorithm=name,full_triples=len(ts),joint_triples=len(joint),fastest_joint=win[name],
                            median_s=median(ts) if ts else None,mean_s=mean(ts) if ts else None,
                            maximum_s=max(ts,default=None),memory_successes=len(mb),
                            median_peak_MB=median(mb) if mb else None,maximum_peak_MB=max(mb,default=None)))
        if ts:
            shares.append(dict(algorithm=name,**{k:100*median(r[k]/r['T_total'] for r in rr) for k in CLOCKS}))
    for baseline,other in [(a,b) for a in (FB,LIN,NIU,YEH) for b in (BAI,YEH) if a!=b]:
        for cutoff in [0,.01]:
            ratios=[z[baseline]/z[other] for z in joint.values() if z[BAI]>=cutoff]
            comparisons.append(dict(numerator=baseline,denominator=other,min_Bai_seconds=cutoff,
                            joint_networks=len(ratios),median_ratio=median(ratios) if ratios else None,
                            geometric_mean_ratio=geometric_mean(ratios) if ratios else None,
                            denominator_faster=sum(x>1 for x in ratios)))
    table(dest/'primary_summary.csv',overall)
    table(dest/'phase_percentages.csv',shares)
    table(dest/'paired_ratios.csv',comparisons)
    diagnostic=[r for r in cases if r['algorithm']==DIAG]
    table(dest/'diagnostic_only.csv',diagnostic)
    audit=dict(networks=len(manifest),expected_jobs=len(manifest)*4*len(ALGORITHMS),observed_jobs=len(jobs),
               joint_complete_networks=len(joint),status=status,issues=problems,
               diagnostic_mismatches=sum(r.get('reference_match') is False for r in diagnostic),
               diagnostic_networks_checked=sum('reference_match' in r for r in diagnostic),
               timeouts=sum(r['status']=='timeout' for r in jobs))
    (dest/'audit.json').write_text(json.dumps(audit, indent=2),encoding='utf-8')
    return audit
