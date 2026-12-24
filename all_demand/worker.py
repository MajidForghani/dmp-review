"""One network, one algorithm, one fresh Python process."""
import json
import sys
import tracemalloc
from time import perf_counter
from dmpbench.all_algorithms import ALGORITHMS
from dmpbench.generators import load_instance
from dmpbench.model import is_dmp, output_digest
from dmpbench.runner import result_row

def emit(kind, data):
    print(json.dumps([kind, data], separators=(',', ':'), allow_nan=False), flush=True)

def checkpoint(d, result):
    # Outside the phase clocks. Preserve partial evidence if a whole sweep times out.
    info = {k: v for k, v in result.counters.items() if k != 'output_digest_timed'}
    info.update({'T_'+k:v for k,v in result.times.items()})
    emit('step', dict(info, d=d))

def main():
    path, name, rep = sys.argv[1:]
    net, _ = load_instance(path)
    memory = rep == 'memory'
    opts = {'max_paths':1_000_000}
    overhead=0.
    def observe(d,r):
        nonlocal overhead
        begin=perf_counter()
        checkpoint(d,r)
        overhead+=perf_counter()-begin
    if name.startswith('repeated_') and not memory:
        opts['on_level'] = observe
    if memory:
        tracemalloc.start()
    start = perf_counter()
    result = ALGORITHMS[name](net, 0, **opts)
    elapsed = perf_counter() - start
    if memory:
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        row = dict(peak_memory_bytes=peak, memory_wall_seconds=elapsed,
                   output_count=len(result.vectors), output_digest=result.counters['output_digest'])
    else:
        row = result_row(net, 0, int(rep), result)
        row['wall_total_external'] = elapsed
        row['checkpoint_seconds']=overhead
        row['phase_sum']=row['T_total']
        row['T_total']=elapsed-overhead
        row['unassigned_seconds']=row['T_total']-row['phase_sum']
    # Independent checks are outside the benchmark clocks and allocation tracer.
    out = [i for i,e in enumerate(net.edges) if e.u == net.source]
    caps = net.capacities
    levels = {}
    for x in result.vectors:
        d = sum(x[i] for i in out)
        if (d < 1 or len(x) != len(caps) or
            any(z < 0 or z > cap for z,cap in zip(x,caps)) or not is_dmp(net,x,d)):
            raise AssertionError(f'Invalid output at demand {d}')
        levels.setdefault(d,[]).append(x)
    row['levels'] = {str(k):dict(output_count=len(v),output_digest=output_digest(v))
                     for k,v in sorted(levels.items())}
    emit('result', row)

if __name__ == '__main__':
    main()
