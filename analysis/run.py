from pathlib import Path
import sys
from threadpoolctl import threadpool_limits
from clinic import (load,save,cohorts,channels,capacity,segment,evaluate_ml,
                    daily_data,rolling,plan,totals,sensitivity,budget_check)

def main(path):
    m,v,b,r=load(path)
    daily=daily_data(v)
    summary,ret=cohorts(v)
    groups,sil=segment(v)
    clf,reg=evaluate_ml(v,daily)
    raw,scores,paths,winner=rolling(m)
    cases=plan(m,paths[winner])
    tables=dict(monthly=m,daily=daily,cohorts=summary,retention=ret,
           channels=channels(m,v,b),doctors=capacity(v),segments=groups,silhouette=sil,
           classification=clf,daily_ml=reg,backtest=raw,metrics=scores,demand=paths,
           scenarios=cases,summary=totals(cases),stress=sensitivity(m,paths),budget_check=budget_check(m))
    for name,table in tables.items():
        save(name,table)
    print('Demand:',winner)
    print(totals(cases).round(1).to_string())

if __name__=='__main__':
    with threadpool_limits(limits=1):
        main(sys.argv[1] if len(sys.argv)>1 else next(Path(__file__).parent.glob('data/*.xlsx')))
