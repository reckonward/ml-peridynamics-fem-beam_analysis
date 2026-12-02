"""Use with the extracted TBPD_Bilimsel_Tamamlama_20261105 archive."""
import argparse
import csv
import functools
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import perf_counter

CASES = ['55211_mix0', '55295_mix1']
POLICIES = ['constant', 'tree3']

def run_one(source, case, policy, checkpoint):
    sys.path.insert(0, str(source))
    import online
    from importlib.metadata import version
    from threadpoolctl import threadpool_info
    assert online.R.resolve() == source
    phases = {}
    def instrument(function, key):
        original = getattr(online, function)
        @functools.wraps(original)
        def timed(*args, **kwargs):
            start = perf_counter()
            try:
                return original(*args, **kwargs)
            finally:
                label = key if function != 'fixed_fit' else args[1] + '_projection_s'
                phases[label] = phases.get(label, 0.) + perf_counter() - start
        setattr(online, function, timed)
    # Scopes overlap the original decision and geometry counters. All projection
    # failures are charged through finally. Original replay checks remain active.
    for function, key in [('feature_one','budget_features_s'),('feature_score','common_score_s'),
                          ('candidate','support_build_s'),('fixed_fit','projection'),
                          ('solve','mechanical_solve_s'),('mechanical_checks','mechanical_checks_s')]:
        instrument(function,key)
    row = online.execute_online(case,policy,checkpoint)
    row.update(phases)
    row.setdefault('budget_features_s',0.)
    row['projection_s'] = row['angular_projection_s'] + row['normal_projection_s']
    row['feature_preparation_s'] = row['budget_features_s'] + row['common_score_s']
    expected=online.pd.read_csv(source/'final/policy_results.csv').query('case==@case and policy==@policy').iloc[0]
    assert (row['requested'],row['triplets']) == (expected.requested,expected.triplets)
    assert all(info['num_threads']==1 for info in threadpool_info())
    row['python']=platform.python_version()
    row['pyamg']=version('pyamg')
    return row

def run_all(source, output):
    output.mkdir(parents=True, exist_ok=True)
    if (output/'measurements.csv').exists():
        raise FileExistsError('Choose an empty output directory for a fresh timing series')
    env=os.environ.copy()
    for name in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS']:
        env[name]='1'
    for i,case in enumerate(CASES):
        for rep in range(3):
            for order,policy in enumerate(POLICIES if (i+rep)%2==0 else POLICIES[::-1]):
                with tempfile.TemporaryDirectory() as tmp:
                    dest=Path(tmp)/'row.json'
                    cmd=[sys.executable,__file__,str(source),str(dest),'--case',case,'--policy',policy]
                    start=perf_counter()
                    with (output/f'{case}_{rep+1}_{policy}.log').open('w') as log:
                        subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
                    elapsed=perf_counter()-start
                    row=json.loads(dest.read_text())
                row.update(repetition=rep+1,order=order+1,process_wall_s=elapsed)
                path=output/'measurements.csv'
                new=not path.exists()
                with path.open('a',newline='') as f:
                    writer=csv.DictWriter(f,fieldnames=sorted(row))
                    if new:writer.writeheader()
                    writer.writerow(row)
                print(case,rep+1,policy,round(elapsed,2),row['attempts'],flush=True)
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('source',type=Path,help='Extracted tbpd_finish_20261105 directory')
    arg.add_argument('output',type=Path,help='New directory for this run')
    arg.add_argument('--case',choices=CASES)
    arg.add_argument('--policy',choices=POLICIES)
    args=arg.parse_args()
    if args.case:
        args.output.write_text(json.dumps(run_one(args.source.resolve(),args.case,args.policy,args.output.parent),indent=2))
    else:
        run_all(args.source.resolve(),args.output)
