"""Repeat the archived FEM mesh-refinement checks from a clean Q4 assembly."""

import gc
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
CODE = ROOT / 'repro_work/tbpd_finish_20261105'
BASE = ROOT / 'repro_base/tbpd_finish_20261105'
OUT = ROOT / 'repro_fresh/fem_refinement'
sys.path.insert(0, str(CODE))
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

from study import setup_mixture
from matched_fem_reference import assemble, solve_for


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cases = json.loads((BASE / 'protocol.json').read_text())['cases']['test']
    records = []
    # Reproduce the archived h=0.75 mm / h=0.5 mm comparison for all 16 cases.
    print('FEM coarse Q4 factorization: h=0.75 mm', flush=True)
    mesh = assemble(.00075)
    print('FEM coarse factorization complete', flush=True)
    main_comparison = json.loads((ROOT / 'repro_fresh/independent_fields/comparison.json').read_text())
    freshly_fine = {r['case']: r['new_FEM_tip_m'] for r in main_comparison}
    for i, case in enumerate(cases, 1):
        s = setup_mixture(case)
        coarse, _ = solve_for(mesh, s['x'], s['force'])
        name = case['case']
        ref = json.loads((BASE/'test/responses'/name/'FEM.json').read_text())
        delta = 100 * abs(coarse['tip_FEM_m']/freshly_fine[name] - 1)
        original_delta = float(ref['coarse_fine_tip_difference_pct'])
        passed = abs(delta - original_delta) < 1e-7
        r = dict(case=name, mesh_h_m=.00075, nodes=coarse['nodes'],
                 elements=coarse['elements'], new_coarse_tip_m=coarse['tip_FEM_m'],
                 new_coarse_fine_pct=delta, original_coarse_fine_pct=original_delta,
                 delta_absolute_pp=abs(delta-original_delta), passed=bool(passed))
        records.append(r)
        (OUT/'coarse_comparison.json').write_text(json.dumps(records,indent=2))
        print(f"FEM h=.75 {i}/16 {name}: {'PASS' if passed else 'FAIL'}, delta={delta:.9f}%",flush=True)
        del s
        gc.collect()
    del mesh
    gc.collect()

    # Reproduce the explicitly declared h=0.4 mm spot checks at test positions 0, 7, 15.
    spot = pd.read_csv(BASE/'final/FEM_reference_spotcheck.csv').set_index('case')
    print('FEM finest Q4 factorization: h=0.4 mm',flush=True)
    finest_mesh = assemble(.0004)
    print('FEM finest factorization complete',flush=True)
    checks = []
    for i in (0, 7, 15):
        c=cases[i]
        name=c['case']
        s=setup_mixture(c)
        fine, _=solve_for(finest_mesh,s['x'],s['force'])
        delta=100*abs(fine['tip_FEM_m']/freshly_fine[name]-1)
        old=spot.loc[name]
        err_tip=abs(fine['tip_FEM_m']/float(old['tip_FEM_m'])-1)
        err_delta=abs(delta-float(old['tip_change_pct']))
        passed=err_tip<1e-8 and err_delta<1e-7
        result=dict(case=name,declared_index=i,mesh_h_m=.0004,nodes=fine['nodes'],
                    elements=fine['elements'],new_fine_tip_m=fine['tip_FEM_m'],
                    original_fine_tip_m=float(old['tip_FEM_m']),
                    new_05_to_04_difference_pct=delta,
                    original_05_to_04_difference_pct=float(old['tip_change_pct']),
                    tip_relative_error=err_tip,delta_absolute_pp=err_delta,passed=bool(passed))
        checks.append(result)
        (OUT/'spotcheck_comparison.json').write_text(json.dumps(checks,indent=2))
        print(f"FEM h=.4 {i} {name}: {'PASS' if passed else 'FAIL'}, relative tip={err_tip:.3e}",flush=True)
        del s
        gc.collect()
    return 0 if all(r['passed'] for r in records+checks) else 1


if __name__=='__main__':
    raise SystemExit(main())
