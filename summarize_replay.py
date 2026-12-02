"""Summarize the new clean replay only after every solver stage has passed."""
import json,platform
from pathlib import Path
from importlib.metadata import version
import numpy as np
ROOT=Path(__file__).resolve().parent
FRESH=ROOT/'repro_fresh'
def read(path):return json.loads((FRESH/path).read_text())
def main():
    selected=read('pd_replay_progress.json')
    full=read('full_reference/progress.json')
    fem=read('independent_fields/comparison.json')
    coarse=read('fem_refinement/coarse_comparison.json')
    fine=read('fem_refinement/spotcheck_comparison.json')
    for rows,length,field in [(selected,16,'ok'),(full,16,'passed'),(fem,16,'passed'),(coarse,16,'passed'),(fine,3,'passed')]:
        assert len(rows)==length and all(r[field] for r in rows)
    assert len(read('stages_completed.json'))==5
    report=dict(selected_passes=16,full_support_passes=16,FEM_passes=16,coarse_refinement_passes=16,fine_refinement_passes=3,table3_per_case_records=112,
                max_selected_tip_replay_relative=max(r['tip_replay_relative'] for r in selected),
                max_full_tip_replay_relative=max(r['tip_relative'] for r in full),
                max_full_field_replay_relative=max(r['field_relative'] for r in full),
                max_full_multiplier_replay_relative=max(r['multipliers_relative'] for r in full),
                max_FEM_tip_replay_relative=max(r['FEM_tip_relative'] for r in fem),
                max_FEM_field_replay_relative=max(r['FEM_field_relative'] for r in fem),
                max_selected_full_tip_pct=max(r['new_full_tip_difference_pct'] for r in fem),
                max_selected_full_field_pct=max(r['new_full_field_L2_pct'] for r in fem),
                max_selected_FEM_tip_pct=max(r['new_FEM_tip_error_pct'] for r in fem),
                max_selected_FEM_field_pct=max(r['new_FEM_field_error_pct'] for r in fem),
                python=platform.python_version(),
                packages={n:version(n) for n in ['numpy','scipy','pandas','scikit-learn','joblib','threadpoolctl','pyamg']},
                interrupted_full_projection_resumed=any('RESUME ' in f.read_text(errors='replace') for f in ROOT.glob('replay_run*.log')),
                method='All geometry generation, selected and full PD projections and solves, and Q4 FEM assembly repeated. Table 3 accounting reconstructed from frozen candidate outcomes.',
                scope='Same numerical implementation and dependency versions. No model retraining, external experimental validation or new unseen cohort.')
    (ROOT/'results/clean_replay_summary.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
