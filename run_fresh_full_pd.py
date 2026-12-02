"""Regenerate all 16 full-support PD baselines from new constrained projections.

This runner uses the original source implementation and the archived test
geometry parameters. Each full-support angular multiplier field, stiffness
matrix and displacement field is computed anew. Archived values are accessed
only after computing results, for comparison.
"""

import gc
import json
import os
import sys
import time
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
CODE = ROOT / 'repro_work/tbpd_finish_20261105'
BASE = ROOT / 'repro_base/tbpd_finish_20261105'
FRESH = ROOT / 'repro_fresh'
OUT = FRESH / 'full_reference'
sys.path.insert(0, str(CODE))
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'

from study import (BeamMomentModel, setup_mixture, fixed_fit, install, solve)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    cases=json.loads((BASE/'protocol.json').read_text())['cases']['test']
    records=[]
    for i,c in enumerate(cases,1):
        name=c['case']
        case_out=OUT/name
        checkpoint=case_out/'fresh_full_result.json'
        if checkpoint.exists():
            item=json.loads(checkpoint.read_text())
            print(f'FULL PD {i}/16 {name}: completed in this clean replay',flush=True)
        else:
            case_out.mkdir(exist_ok=True)
            started=time.monotonic()
            s=setup_mixture(c)
            m=BeamMomentModel(s['beam'],correct=False)
            install(m,'normal',FRESH/name/'normal')
            fixed_fit(m,'angular',case_out/'angular')
            u,diag=solve(m,s['force'],s['mirror'])
            tip=float(s['tipw']@u[:,1])
            with np.load(BASE/'test/responses'/name/'reference_fields.npz') as z:
                field_relative=float(np.linalg.norm(u-z['u_full'])/np.linalg.norm(z['u_full']))
            with np.load(BASE/'test/responses'/name/'full_angular/accepted.npz') as old_q:
                with np.load(case_out/'angular/accepted.npz') as new_q:
                    multipliers_relative=float(np.linalg.norm(new_q['q']-old_q['q'])/np.linalg.norm(old_q['q']))
            saved=json.loads((BASE/'test/responses'/name/'full_result.json').read_text())
            tip_relative=abs(tip/saved['tip_PD_m']-1)
            passed=tip_relative<1e-8 and field_relative<1e-8 and multipliers_relative<1e-8
            item=dict(case=name,passed=bool(passed),triplets=int(len(m.terms['angular'][2])),
                      tip_PD_m=tip,baseline_tip_PD_m=float(saved['tip_PD_m']),
                      tip_relative=tip_relative,field_relative=field_relative,
                      multipliers_relative=multipliers_relative,
                      seconds=time.monotonic()-started)
            np.savez_compressed(case_out/'fresh_fields.npz',u_full=u,x=s['x'],v=s['v'],force=s['force'])
            checkpoint.write_text(json.dumps(item,indent=2))
            del s,m,u,diag
            gc.collect()
        records.append(item)
        (OUT/'progress.json').write_text(json.dumps(records,indent=2))
        print(f"FULL PD {i}/16 {name}: {'PASS' if item['passed'] else 'FAIL'}; "
              f"tip={item['tip_relative']:.3e}, field={item['field_relative']:.3e}, "
              f"q={item['multipliers_relative']:.3e}; {item['seconds']:.1f} s",flush=True)
    correct=sum(r['passed'] for r in records)
    print(f'ALL FRESH FULL SUPPORT: {correct}/16',flush=True)
    return 0 if correct==16 else 1


if __name__=='__main__':
    raise SystemExit(main())
