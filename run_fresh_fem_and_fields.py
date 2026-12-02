"""Reassemble/resolve Q4 FEM and PD fields from fresh projected weights.

All stiffness matrices and FEM factorization are newly built. PD multipliers
are taken only from the NEW independent on-line projection run, not from the
baseline archive. Baseline arrays are used solely as after-the-fact comparators.
"""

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
FRESH = ROOT / 'repro_fresh'
OUT = FRESH / 'independent_fields'
sys.path.insert(0, str(CODE))
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
for key in ['OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS']:
    os.environ[key] = '1'

from study import (VectorCatalogue, candidate, feature_score, install,
                   setup_mixture, solve, wave_metrics, phase_metrics)
from matched_fem_reference import assemble, solve_for


def ratio_diff(new, old):
    return float(np.linalg.norm(new - old) / np.linalg.norm(old))


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    protocol = json.loads((BASE/'protocol.json').read_text())
    archived = pd.read_csv(BASE/'final/independent_audit.csv').set_index('case')
    labels = pd.read_csv(BASE/'test/labels.csv')
    report = []
    print('FEM factorization start, h=0.5 mm', flush=True)
    mesh = assemble(.0005)
    print('FEM factorization ready; nodes', len(mesh[0]), flush=True)
    for i, case in enumerate(protocol['cases']['test'], 1):
        name = case['case']
        online = json.loads((FRESH/name/'online.json').read_text())
        item = labels[(labels.case==name)&(labels.method==online['actual'])].iloc[0]
        s = setup_mixture(case)
        cache = VectorCatalogue(s['beam'])
        score = feature_score(cache)
        m, _ = candidate(cache, score, int(case['seed']), float(online['requested']))
        install(m, 'normal', FRESH/name/'normal')
        install(m, 'angular', FRESH/name/online['actual'])
        u, diag = solve(m,s['force'],s['mirror'])
        tip = float(s['tipw'] @ u[:,1])
        fem, values = solve_for(mesh, s['x'], s['force'])
        fem_tip = float(fem['tip_FEM_m'])
        fem_error = 100*abs(tip/fem_tip-1)
        fem_field = 100*np.sqrt(np.sum(s['v'][:,None]*(u-values['u_at_PD'])**2)
                                /np.sum(s['v'][:,None]*values['u_at_PD']**2))
        wave, _ = wave_metrics(m)
        phase, _ = phase_metrics(m)
        original = archived.loc[name]
        archived_fem = json.loads((BASE/'test/responses'/name/'FEM.json').read_text())
        with np.load(BASE/'final'/(name+'_fields.npz')) as ref:
            pd_field_rel = ratio_diff(u,ref['u_PD'])
            fem_field_rel = ratio_diff(values['u_at_PD'],ref['u_FEM'])
        pd_tip_relative = abs(tip/float(item['tip_PD_m'])-1)
        fem_tip_relative = abs(fem_tip/float(archived_fem['tip_FEM_m'])-1)
        with np.load(FRESH/'full_reference'/name/'fresh_fields.npz') as fresh_full:
            u_full = fresh_full['u_full']
        full_tip = float(s['tipw'] @ u_full[:, 1])
        full_tip_difference_pct = 100*abs(tip/full_tip-1)
        full_field_difference_pct = 100*np.sqrt(
            np.sum(s['v'][:, None]*(u-u_full)**2)/
            np.sum(s['v'][:, None]*u_full**2))
        ok = (
            pd_tip_relative<1e-8 and fem_tip_relative<1e-8
            and pd_field_rel<1e-8 and fem_field_rel<1e-8
            and abs(fem_error-float(original['FEM_tip_error_pct']))<1e-7
            and abs(fem_field-float(original['FEM_field_L2_pct']))<1e-7
            and abs(wave['wave_energy_direction_rms_pct']-float(item['wave_energy_direction_rms_pct']))<1e-7
            and abs(phase['phase_avg_orientation_range_pp']-float(item['phase_avg_orientation_range_pp']))<1e-7
            and abs(full_tip_difference_pct-float(item['tip_full_difference_pct']))<1e-7
            and abs(full_field_difference_pct-float(item['field_full_L2_pct']))<1e-7
        )
        rec = dict(
            case=name,passed=bool(ok),new_PD_tip_m=tip,new_FEM_tip_m=fem_tip,
            PD_tip_relative=pd_tip_relative,FEM_tip_relative=fem_tip_relative,
            PD_field_relative=pd_field_rel,FEM_field_relative=fem_field_rel,
            new_FEM_tip_error_pct=fem_error,new_FEM_field_error_pct=float(fem_field),
            new_full_tip_difference_pct=float(full_tip_difference_pct),
            original_full_tip_difference_pct=float(item['tip_full_difference_pct']),
            new_full_field_L2_pct=float(full_field_difference_pct),
            original_full_field_L2_pct=float(item['field_full_L2_pct']),
            original_FEM_tip_error_pct=float(original['FEM_tip_error_pct']),
            new_directional_rms_pct=float(wave['wave_energy_direction_rms_pct']),
            new_orientation_range_pp=float(phase['phase_avg_orientation_range_pp']),
            linear_solver=diag,
        )
        report.append(rec)
        np.savez_compressed(OUT/(name+'_recomputed.npz'),x=s['x'],v=s['v'],force=s['force'],u_PD=u,u_FEM=values['u_at_PD'])
        (OUT/'comparison.json').write_text(json.dumps(report,indent=2,default=str))
        print(f"FEM+PD {i}/16 {name}: {'PASS' if ok else 'FAIL'}, "
              f"tip rel PD={pd_tip_relative:.3e}, FEM={fem_tip_relative:.3e}, "
              f"field rel PD={pd_field_rel:.3e}, FEM={fem_field_rel:.3e}", flush=True)
        del s,cache,score,m,u,values
        gc.collect()
    good=sum(x['passed'] for x in report)
    print(f'INDEPENDENT FIELDS AND FEM: {good}/16 PASS',flush=True)
    return 0 if good==16 else 1


if __name__ == '__main__':
    raise SystemExit(main())
