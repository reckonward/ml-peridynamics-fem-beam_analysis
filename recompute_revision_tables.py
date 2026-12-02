"""Recompute revision tables from the extracted frozen experiment archive."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
def main(source,output):
    output.mkdir(parents=True,exist_ok=True)
    data=pd.read_csv(source/'final/full_dataset_252.csv')
    reduced=data[data.budget>0].copy()
    cert=pd.read_csv(source/'final/certificate_audit.csv')
    certified=set(zip(cert.loc[cert.passed,'case'],cert.loc[cert.passed,'method']))
    reduced['dual_certificate']=[(c,m) in certified for c,m in zip(reduced.case,reduced.method)]
    reduced['iteration_limit']=(~reduced.accepted)&~reduced.dual_certificate
    assert reduced.loc[reduced.iteration_limit,'error'].str.contains('Projection iteration cap').all()
    assert reduced.loc[reduced.accepted,'accuracy_pass'].all()
    table=reduced.groupby('budget').agg(candidates=('case','size'),accepted=('accepted','sum'),iteration_limit=('iteration_limit','sum'),dual_certificate=('dual_certificate','sum'))
    assert table.sum().to_dict()==dict(candidates=210,accepted=155,iteration_limit=46,dual_certificate=9)
    table.to_csv(output/'budget_acceptance.csv')
    policies=pd.read_csv(source/'final/policy_results.csv')
    blocks=policies.groupby(['seed','policy']).agg(triplets=('triplets','sum'),attempts=('attempts','sum')).reset_index()
    seeds=sorted(blocks.seed.unique())
    draw=np.random.default_rng(75801).integers(0,len(seeds),size=(10000,len(seeds)))
    ml=blocks.query("policy=='ML'").set_index('seed').loc[seeds]
    summaries=[]
    for name in ['constant','tree2','tree3','lookup','low_first']:
        control=blocks[blocks.policy==name].set_index('seed').loc[seeds]
        boot=100*(control.attempts.to_numpy()[draw].sum(1)-ml.attempts.to_numpy()[draw].sum(1))/control.attempts.to_numpy()[draw].sum(1)
        summaries.append(dict(comparator=name,attempt_reduction_pct=100*(control.attempts.sum()-ml.attempts.sum())/control.attempts.sum(),adjusted_one_sided_lower=np.quantile(boot,.01)))
    result=pd.DataFrame(summaries)
    old=pd.read_csv(source/'final/superiority_gates.csv')
    chk=result.merge(old,on='comparator')
    for col in ['attempt_reduction_pct','adjusted_one_sided_lower']:
        assert np.allclose(chk[col+'_x'],chk[col+'_y'],rtol=0,atol=1e-12)
    result.to_csv(output/'adjusted_bounds.csv',index=False)
    minimum=reduced[(reduced.role=='test')&reduced.accuracy_pass].groupby('case').triplets.min()
    sensitivity=[]
    for omitted in seeds:
        z=policies[(policies.seed!=omitted)&(policies.policy=='ML')]
        reference=minimum.loc[z.case].sum()
        excess=100*(z.triplets.sum()/reference-1)
        assert excess>5
        sensitivity.append(dict(omitted_seed=omitted,remaining_geometries=len(z),retained_triplets=int(z.triplets.sum()),grid_minimum=int(reference),excess_pct=excess,count_gate_pass=bool(excess<=5),primary_gate_pass=False))
    pd.DataFrame(sensitivity).to_csv(output/'leave_one_block_out.csv',index=False)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    main(args.source,args.output)
