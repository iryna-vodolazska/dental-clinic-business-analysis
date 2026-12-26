"""Dental Smile. Only aggregated results leave memory."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingRegressor, IsolationForest
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score, brier_score_loss, silhouette_score

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'
OUT.mkdir(exist_ok=True)
SEED = 42

def save(name, table):
    table.to_csv(OUT / (name+'.csv'), float_format='%.6f')
    return table

def load(path):
    book = pd.ExcelFile(path, engine='openpyxl')
    rows = {4:'new',5:'ad',6:'referral',11:'needs',12:'requests',13:'visits',
            18:'nps',23:'cost',24:'marketing',25:'operations',26:'payroll',
            27:'materials',29:'revenue',31:'profit',32:'balance'}
    report = book.parse('REPORT 2.3', header=None, nrows=32)
    m = report.iloc[np.array(list(rows))-1,1:13].T.astype(float)
    m.columns = list(rows.values())
    m.index = pd.Index(range(1,13), name='period')
    def get(sheet, columns):
        t = book.parse(sheet+' 2.3', usecols=columns)
        t.columns = [c.lower().replace(' ','_').replace('_id','') for c in t.columns]
        assert not t.isna().any().any()
        assert t.period.between(1,12).all()
        assert not t.duplicated(['period','client']).any()
        return t
    b = get('BRANDING',['Period','Client ID','Source'])
    b['ad'] = (b.pop('source')=='ADVERTISEMENT').astype(int)
    n = get('NEEDS',['Period','Client ID','Is Branded'])
    r = get('REQUESTS',['Period','Client ID','RequestStatus'])
    v = get('VISITS',['Period','Day','Doctor ID','Client ID','Service Price','Service Cost','PS'])
    book.close()
    assert b.client.is_unique
    def keys(t): return set(zip(t.period,t.client))
    branded = n[n.is_branded=='YES']
    assert keys(v)==keys(r[r.requeststatus=='SCHEDULED'])
    assert keys(r)<=keys(branded)
    v = v.merge(b[['client','ad']],on='client',validate='m:1')
    v['margin'] = v.service_price-v.service_cost
    g = v.groupby('period')
    checks = dict(new=b.groupby('period').size(),ad=b.groupby('period').ad.sum(),
                  needs=branded.groupby('period').size(),requests=r.groupby('period').size(),
                  visits=g.size(),revenue=g.service_price.sum(),materials=g.service_cost.sum(),
                  cost=m.marketing+m.operations+m.payroll+m.materials,
                  profit=m.revenue-m.cost,balance=m.profit.cumsum())
    for col, values in checks.items():
        np.testing.assert_allclose(values,m[col],err_msg=col)
    m['doctors'] = g.doctor.nunique()
    m['days_seen'] = g.day.nunique()
    m['ticket'] = m.revenue/m.visits
    m['conversion'] = m.requests/m.needs
    m['missed'] = m.requests-m.visits
    m['unit_margin'] = (m.revenue-m.materials)/m.visits
    return m,v,b,r

# 02
def daily_data(v):
    daily = v.groupby(['period','day']).agg(visits=('client','size'),
        revenue=('service_price','sum'),doctors=('doctor','nunique')).reset_index()
    daily['ticket'] = daily.revenue/daily.visits
    cols = ['visits','revenue','ticket']
    detector = IsolationForest(random_state=SEED,contamination=.03)
    daily['flag'] = detector.fit_predict(daily[cols])==-1
    return daily

# 03
def cohorts(v):
    t = v.copy()
    t['first'] = t.groupby('client').period.transform('min')
    t['lag'] = t.period-t['first']
    counts = pd.crosstab(t['first'],t.lag).reindex(columns=range(12),fill_value=0)
    ret = counts.div(counts[0], axis=0)
    for lag in ret:
        ret.loc[ret.index+lag>12,lag] = np.nan
    summary = t.groupby('first').agg(clients=('client','nunique'),revenue=('service_price','sum'))
    summary['observed_value'] = summary.revenue/summary.clients
    summary['value_3m'] = t[t.lag<3].groupby('first').service_price.sum()/summary.clients
    summary.loc[summary.index>10,'value_3m'] = np.nan
    return summary, ret

# 04
def channels(m,v,b):
    # Equal three-period follow-up. Late cohorts are excluded.
    z = b[b.period<=10].merge(v.groupby('client').period.min().rename('first'),on='client',how='left')
    assert (z['first'].dropna() >= z.loc[z['first'].notna(),'period']).all()
    z['converted'] = z['first'] < z.period+3
    summary=z.groupby('ad').agg(contacts=('client','size'),patients=('converted','sum'),
                                 conversion=('converted','mean'))
    summary.index=['Referral','Advertising']
    summary['spend_per_patient']=[np.nan,m.marketing.sum()/summary.loc['Advertising','patients']]
    return summary

# 05
def capacity(v):
    d = v.groupby(['period','day','doctor']).size()
    a = v.groupby('doctor').agg(active_months=('period','nunique'),visits=('client','size'),
             ticket=('service_price','mean'),contribution=('margin','sum'),mean_ps=('ps','mean'))
    a['observed_shifts']=d.groupby('doctor').size()
    a['margin_per_visit']=a.contribution/a.visits
    a['visits_per_shift']=a.visits/a.observed_shifts
    a.index = ['D'+str(i+1) for i in range(len(a))]
    return a

# 06
def segment(v):
    t = v.groupby('client').agg(last=('period','max'),frequency=('period','size'),
                               value=('service_price','sum'))
    t['recency']=12-t.pop('last')
    x=StandardScaler().fit_transform(np.log1p(t))
    scores={}
    for k in (2,3,4,5):
        labels=KMeans(n_clusters=k,n_init=15,random_state=SEED).fit_predict(x)
        scores[k]=silhouette_score(x,labels)
    k=max(scores,key=scores.get)
    t['group']=KMeans(n_clusters=k,n_init=15,random_state=SEED).fit_predict(x)
    a=t.groupby('group').mean()
    a['clients']=t.groupby('group').size()
    return a.sort_values('value'), pd.DataFrame({'silhouette':scores})

# 07
def evaluate_ml(v,daily):
    # At end of month p predict a return during p+1 among this month's visitors.
    t=v.sort_values(['client','period']).copy()
    g=t.groupby('client')
    t['count']=g.cumcount()+1
    t['tenure']=t.period-g.period.transform('min')
    t['repeat']=(g.period.shift(-1)==t.period+1).astype(int)
    cols=['count','tenure','ps','service_price','ad']
    train=t.period<=8
    test=t.period.between(9,11)
    y=t.loc[train,'repeat']
    actual=t.loc[test,'repeat']
    rows=[]
    for name,model in [('Prior',None),('Logistic',make_pipeline(StandardScaler(),LogisticRegression())),
               ('Forest',RandomForestClassifier(n_estimators=150,min_samples_leaf=30,random_state=SEED))]:
        prob=np.repeat(y.mean(),len(actual)) if model is None else (
            model.fit(t.loc[train,cols],y).predict_proba(t.loc[test,cols])[:,1])
        rows.append([name,len(y),len(actual),actual.mean(),roc_auc_score(actual,prob),
                    brier_score_loss(actual,prob)])
    classification=pd.DataFrame(rows,columns=['model','train','test','rate','AUC','Brier']).set_index('model')
    # One observed business day ahead. Lagged features update after each day.
    x=pd.concat([daily[['visits','doctors','ticket','revenue']].shift(1),
                 daily.revenue.shift(1).rolling(5).mean().rename('ma5')],axis=1)
    train=(daily.period<=9)&x.notna().all(axis=1)
    test=daily.period>=10
    y=daily.revenue
    rows=[]
    for name,model in [('Last',None),('Mean5',None),('Ridge',make_pipeline(StandardScaler(),Ridge())),
                ('Forest',RandomForestRegressor(random_state=SEED,min_samples_leaf=5)),
                ('Boosting',GradientBoostingRegressor(random_state=SEED,max_depth=2,n_estimators=50))]:
        pred=x.loc[test,'revenue' if name=='Last' else 'ma5'] if model is None else (
           model.fit(x[train],y[train]).predict(x[test]))
        err=y[test]-pred
        rows.append([name,train.sum(),test.sum(),abs(err).mean(),np.sqrt((err**2).mean())])
    reg=pd.DataFrame(rows,columns=['model','train','test','MAE','RMSE']).set_index('model')
    return classification,reg

# 08
from statsmodels.tsa.holtwinters import Holt
from statsmodels.tsa.arima.model import ARIMA

def forecast(y,h):
    y=np.asarray(y,dtype=float)
    t=np.arange(len(y)+h).reshape(-1,1)
    reg=make_pipeline(StandardScaler(), Ridge(alpha=1.0)).fit(t[:len(y)],y)
    holt=Holt(y,damped_trend=True,initialization_method='known',
              initial_level=y[0],initial_trend=0).fit(smoothing_level=.65,
              smoothing_trend=.15,damping_trend=.8,optimized=False)
    drift=ARIMA(y,order=(0,1,0),trend='t').fit(method='statespace')
    return pd.DataFrame({'Last':y[-1], 'Mean3':y[-3:].mean(),
             'Ridge':reg.predict(t[len(y):]),'Holt':holt.forecast(h),
             'ARIMA_drift':drift.forecast(h)},index=range(1,h+1)).clip(lower=0)

def rolling(m):
    rows=[]
    for col in ['requests','revenue']:
        for end in range(6,len(m)):
            preds=forecast(m[col].iloc[:end],min(3,len(m)-end))
            for h,p in preds.iterrows():
                for model,estimate in p.items():
                    rows.append([col,end,h,model,estimate,m[col].iloc[end+h-1]])
    raw=pd.DataFrame(rows,columns=['series','origin','h','model','estimate','actual'])
    raw['error']=raw.estimate-raw.actual
    scores=raw.assign(a=raw.error.abs(),s=raw.error**2).groupby(['series','model','h']).agg(
             n=('a','size'),MAE=('a','mean'),MSE=('s','mean'))
    scores['RMSE']=np.sqrt(scores.pop('MSE'))
    # Weight horizons equally. Scores used for selection, not an independent final test.
    winner=scores.loc['requests'].MAE.groupby(level='model').mean().idxmin()
    paths=forecast(m.requests,6)
    return raw,scores,paths,winner

# 09
def plan(m,demand,days=20,slots=6):
    q=m.iloc[-3:]
    ticket=q.revenue.sum()/q.visits.sum()
    unit=q.materials.sum()/q.visits.sum()
    fixed=m.operations.iloc[-1]+m.payroll.iloc[-1]+m.marketing.iloc[-1]
    staff=int(m.doctors.iloc[-1])
    start=m.balance.iloc[-1]
    # Scenario, demand multiplier, shifts per doctor, staff, extra monthly overhead
    options=[('Base',1,days,staff,0),('Downside',.90,days,staff,5000),
             ('Marketing',1.18,days,staff,2000),('Scheduling',1,days+1,staff,1500),
             ('Expansion',1.18,days,staff+1,16700)]
    result=[]
    for name,factor,shifts,doctors,extra in options:
        requests=np.rint(np.asarray(demand)*factor).astype(int)
        capacity=shifts*doctors*slots
        visits=np.minimum(requests,capacity)
        revenue=visits*ticket
        cost=fixed+extra+visits*unit
        profit=revenue-cost
        result.append(pd.DataFrame(dict(scenario=name,month=pd.period_range('2026-01',periods=6,freq='M'),
            requests=requests,capacity=capacity,visits=visits,unserved=requests-visits,
            revenue=revenue,cost=cost,profit=profit,balance=start+profit.cumsum(),
            operating_BE=np.ceil((fixed+extra)/(ticket-unit)),
            recovery_BE=np.ceil((fixed+extra-start/6)/(ticket-unit)))))
    table=pd.concat(result,ignore_index=True)
    assert (table.visits<=table.capacity).all() and (table.visits<=table.requests).all()
    np.testing.assert_allclose(table.balance,start+table.groupby('scenario').profit.cumsum())
    return table

def totals(table):
    a=table.groupby('scenario',sort=False).agg(visits=('visits','sum'),unserved=('unserved','sum'),
        revenue=('revenue','sum'),cost=('cost','sum'),profit=('profit','sum'),balance=('balance','last'),
        monthly_BE=('operating_BE','first'),recover=('recovery_BE','first'))
    a['vs_base']=a.profit-a.loc['Base','profit']
    return a

# 10
def sensitivity(m,paths):
    records=[]
    for model in paths:
        for days in [18,19,20]:
            t=plan(m,paths[model],days=days)
            for name,row in totals(t).iterrows():
                records.append([model,days,name,row.profit,row.balance,row.visits])
    return pd.DataFrame(records,columns=['model','days','scenario','profit','balance','visits'])

def budget_check(m):
    """Fixed rule tested at six origins. Carry latest headcount and overhead forward."""
    rows=[]
    for p in range(6,len(m)):
        q=m.iloc[p-3:p]
        a=m.iloc[p]
        head=q.doctors.iloc[-1]
        visits=min(round(q.requests.mean()),head*20*6)
        price=q.revenue.sum()/q.visits.sum()
        cost=q.materials.sum()/q.visits.sum()
        fixed=(q.operations+q.marketing+q.payroll).iloc[-1]
        rows.append([p+1,head,a.doctors,visits,a.visits,price*visits,a.revenue,
                     (price-cost)*visits-fixed,a.profit])
    z=pd.DataFrame(rows,columns=['month','prior_staff','staff','visits_hat','visits',
                              'revenue_hat','revenue','profit_hat','profit'])
    for k in ['visits','revenue','profit']:
        z[k+'_abs_error']=(z[k+'_hat']-z[k]).abs()
    return z
