"""Independently rerun sealed selected PD projections and displacements.

Uses the original numerical source and original model choices; all projected
weights, sparse matrices and displacements are newly computed. The original
archive is never modified. One process is used at a time for memory safety.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'repro_base/tbpd_finish_20261105'
CODE = ROOT / 'repro_work/tbpd_finish_20261105'
OUT = ROOT / 'repro_fresh'
PROGRAM = CODE / 'online.py'


def main() -> int:
    OUT.mkdir(exist_ok=True)
    (OUT / 'logs').mkdir(exist_ok=True)
    labels = pd.read_csv(BASE / 'final/policy_results.csv')
    raw_labels = pd.read_csv(BASE / 'test/labels.csv')
    test = json.loads((BASE / 'protocol.json').read_text())['cases']['test']
    assert len(test) == 16
    env = os.environ.copy()
    env['PYTHONPATH'] = str(ROOT / 'repro_deps')
    for key in ['OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS']:
        env[key] = '1'
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    records = []
    for i, item in enumerate(test, 1):
        case = item['case']
        folder = OUT / case
        manifest = folder / 'online.json'
        if manifest.exists():
            print(f'PD {i}/16 {case}: previously completed in THIS clean replay', flush=True)
            result = json.loads(manifest.read_text())
            returncode = 0
            seconds = None
        else:
            start = time.monotonic()
            with (OUT / 'logs' / f'{case}.log').open('w') as log:
                proc = subprocess.run(
                    [sys.executable, str(PROGRAM), case, 'ML', str(folder)],
                    cwd=CODE, stdout=log, stderr=subprocess.STDOUT,
                    env=env, timeout=900, check=False,
                )
            seconds = time.monotonic() - start
            returncode = proc.returncode
            result = json.loads(manifest.read_text()) if manifest.exists() else {}
        original = labels[(labels.case == case) & (labels.policy == 'ML')].iloc[0]
        correct = bool(
            returncode == 0
            and result.get('actual') == original.actual
            and int(result.get('triplets', -1)) == int(original.triplets)
            and int(result.get('attempts', -1)) == int(original.attempts)
            and float(result.get('tip_replay_relative', 1)) < 1e-8
        )
        records.append(dict(
            case=case, ok=correct, seconds=seconds,
            actual=result.get('actual'), triplets=result.get('triplets'),
            attempts=result.get('attempts'),
            tip_PD_new_m=result.get('tip_PD_m'),
            tip_PD_reference_m=float(raw_labels[(raw_labels.case == case)
                                                 & (raw_labels.method == original.actual)]['tip_PD_m'].iloc[0]),
            tip_replay_relative=result.get('tip_replay_relative'),
            returncode=returncode,
        ))
        (OUT / 'pd_replay_progress.json').write_text(json.dumps(records, indent=2))
        print(f"PD {i}/16 {case}: {'PASS' if correct else 'FAIL'}; "
              f"{result.get('tip_replay_relative', None)} relative tip error; "
              f"{seconds if seconds is not None else 'cached'} seconds", flush=True)
    good = sum(row['ok'] for row in records)
    print(f'PD FINAL {good}/16 identical selected solutions', flush=True)
    return 0 if good == 16 else 1


if __name__ == '__main__':
    raise SystemExit(main())
