"""Rebuild Table 3 from frozen requested choices and all candidate outcomes."""
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parent
BASE=ROOT/'repro_base/tbpd_finish_20261105'
def main():
    choices=pd.read_csv(BASE/'test/choices_BEFORE_responses.csv')
    outcomes=pd.read_csv(BASE/'test/labels.csv')
    expected=pd.read_csv(BASE/'final/policy_results.csv')
    budgets=[1.,1.125,1.25,1.375,1.5]
    rows=[]
    for c in choices.itertuples():
        for attempt,b in enumerate([b for b in budgets if b>=c.requested]+[0.],1):
            method='full' if b==0 else f'b{b:g}'
            o=outcomes[(outcomes.case==c.case)&(outcomes.method==method)].iloc[0]
            if o.accepted:
                rows.append(dict(case=c.case,policy=c.policy,requested=c.requested,actual=method,triplets=int(o.triplets),attempts=attempt,accuracy_pass=bool(o.accuracy_pass)))
                break
        else:
            raise AssertionError(f'No accepted result for {c.case}, {c.policy}')
    got=pd.DataFrame(rows).sort_values(['policy','case']).reset_index(drop=True)
    old=expected.sort_values(['policy','case']).reset_index(drop=True)
    for key in ['case','policy','requested','actual','triplets','attempts','accuracy_pass']:
        assert got[key].equals(old[key]),key
    target=ROOT/'repro_fresh';target.mkdir(exist_ok=True)
    got.to_csv(target/'table3_per_case.csv',index=False)
    got.groupby('policy').agg(cases=('case','size'),passes=('accuracy_pass','sum'),triplets=('triplets','sum'),attempts=('attempts','sum')).to_csv(target/'table3_summary.csv')
    print('TABLE 3 PASS. All frozen policies and fallback attempts reconstructed.',flush=True)
if __name__=='__main__':main()
