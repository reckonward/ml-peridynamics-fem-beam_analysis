"""Run all four fresh solver stages serially and verify Table 3."""
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
def main():
    env=os.environ.copy()
    env['PYTHONPATH']=str(ROOT/'repro_deps')
    for name in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
        env[name]='1'
    stages=['verify_table3.py','run_fresh_online_pd.py','run_fresh_full_pd.py','run_fresh_fem_and_fields.py','run_fresh_fem_refinement.py']
    completed=[]
    for script in stages:
        print('RUN',script,flush=True)
        subprocess.run([sys.executable,str(ROOT/script)],cwd=ROOT,env=env,check=True)
        completed.append(script)
        (ROOT/'repro_fresh/stages_completed.json').write_text(json.dumps(completed,indent=2))
    subprocess.run([sys.executable,str(ROOT/'summarize_replay.py')],cwd=ROOT,env=env,check=True)
    print('ALL TABLE 3 AND TABLE 6 REPLAY STAGES PASSED',flush=True)
if __name__=='__main__':main()
