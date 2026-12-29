import argparse, json
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import binomtest


def analyze(folder, output):
    output.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(folder / 'trials.csv')
    a = pd.read_csv(folder / 'actions.csv')
    cases = json.loads((folder / 'cases.json').read_text(encoding='utf-8-sig'))
    assert not t.duplicated(['case_id','method']).any(), 'Duplicate trials'
    assert t.trial_id.is_unique and a.trial_id.isin(t.trial_id).all()
    assert set(t.case_id) == {c['case_id'] for c in cases}
    assert set(t.method) == {'rule','gemini'}
    assert len(t) == 2*len(cases), 'Incomplete paired dataset'
    for c in cases:
        for _, r in t[t.case_id == c['case_id']].iterrows():
            assert json.loads(r.expected_plan) == c['expected']
            assert r.command == c['command'] and r.scene_id == f"seed_{c['seed']}"
            assert int((None if pd.isna(r.generated_plan) else json.loads(r.generated_plan)) == c['expected']) == r.parsing_correct
    a = a.merge(t[['trial_id','method','difficulty']], on='trial_id', validate='many_to_one')
    last = a.sort_values('attempt').drop_duplicates(['trial_id','action_index'], keep='last')
    first = a[a.attempt == 1]
    summary = t.groupby('method').agg(trials=('trial_id','size'), correct=('parsing_correct','sum'), successes=('task_success','sum'), parsing_rate=('parsing_correct','mean'), task_rate=('task_success','mean'), latency_mean_s=('parsing_time_s','mean'), latency_median_s=('parsing_time_s','median'))
    summary['conditional_task_rate'] = summary.successes / summary.correct
    summary.to_csv(output/'summary.csv')
    level = t.groupby(['difficulty','method'])[['parsing_correct','task_success']].mean()
    level.to_csv(output/'difficulty.csv')
    failures = pd.crosstab(t.failure_type,t.method)
    failures.to_csv(output/'failures.csv')
    precision = last.groupby('method')[['localization_error_mm','placement_error_mm']].agg(['count','mean','std','median'])
    precision.to_csv(output/'precision.csv')
    tests=[]
    for metric in ['parsing_correct','task_success']:
        p=t.pivot(index='case_id',columns='method',values=metric)
        b=int(((p.rule==1)&(p.gemini==0)).sum()); c=int(((p.rule==0)&(p.gemini==1)).sum())
        tests.append(dict(metric=metric,both_success=int(((p.rule==1)&(p.gemini==1)).sum()),rule_only=b,gemini_only=c,both_fail=int(((p.rule==0)&(p.gemini==0)).sum()),p_value=binomtest(b,b+c,.5).pvalue if b+c else 1.0))
    pd.DataFrame(tests).to_csv(output/'paired_tests.csv',index=False)
    retry=pd.DataFrame([{'stage':name,'actions':len(d),'grasp_failures':int((d.failure_type=='grasp_failure').sum())} for name,d in [('first',first),('final',last)]])
    retry.to_csv(output/'retry.csv',index=False)
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    def save(fig,name):
        fig.tight_layout(); fig.savefig(output/f'{name}.png',dpi=300,bbox_inches='tight'); fig.savefig(output/f'{name}.svg',bbox_inches='tight'); plt.close(fig)
    def bars(data,name,ylabel,title,percent=False):
        fig,ax=plt.subplots(figsize=(7,4.4)); data.plot.bar(ax=ax,rot=0); ax.set(ylabel=ylabel,title=title,xlabel=''); ax.legend(frameon=False)
        if percent: ax.set_ylim(0,110)
        for container in ax.containers: ax.bar_label(container,fmt='%.1f',padding=3,fontsize=9)
        save(fig,name)
    labels={'rule':'Rule-based','gemini':'Gemini'}
    for metric,name,title in [('parsing_correct','01_parsing_accuracy','Command parsing accuracy'),('task_success','02_task_success','Oracle-gated task success')]:
        d=level[metric].unstack().reindex(columns=['rule','gemini']).rename(columns=labels)*100; d.index=['Level '+str(x) for x in d.index]; bars(d,name,'Success rate (%)',title,True)
    fig,ax=plt.subplots(figsize=(6,4.4)); ax.boxplot([t.loc[t.method==m,'parsing_time_s'] for m in ['rule','gemini']],tick_labels=['Rule-based','Gemini']); ax.set_yscale('log'); ax.set(ylabel='Parsing latency (s, log scale)',title='Command parsing latency'); save(fig,'03_latency')
    for col,name,title in [('localization_error_mm','04_localization','Visual localization error'),('placement_error_mm','05_placement','Final placement error')]:
        fig,ax=plt.subplots(figsize=(6,4.4)); ax.boxplot([last.loc[last.method==m,col].dropna() for m in ['rule','gemini']],tick_labels=['Rule-based','Gemini']); ax.set(ylabel='Error (mm)',title=title); save(fig,name)
    bars(failures.drop(index='none',errors='ignore').T.rename(index=labels).rename(columns={'incorrect_plan':'Incorrect plan','api_or_parser_error':'API/parser error','placement_failure':'Placement failure'}),'06_failures','Trials','Failure categories')
    fig,ax=plt.subplots(figsize=(6,4.4)); rates=(1-retry.grasp_failures/retry.actions)*100; ax.bar(['First attempt','After retry'],rates); ax.set(ylim=(0,110),ylabel='Actions without grasp failure (%)',title='Grasp retry outcomes'); ax.bar_label(ax.containers[0],fmt='%.1f%%'); save(fig,'07_retry')
    print(summary.to_string()); print(pd.DataFrame(tests).to_string(index=False)); print('Output:',output)

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('folder',type=Path); parser.add_argument('--output',type=Path); args=parser.parse_args(); analyze(args.folder,args.output or args.folder/'analysis')
