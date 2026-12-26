import numpy as np, pandas as pd, statsmodels.api as sm
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep
from cleaning import norm_city, to_ist
o=pd.read_csv('data/orders.csv'); e=pd.read_csv('data/experiment_assignment.csv')
# data quality, computed from raw rows
u=o.drop_duplicates('order_id'); real=u[~u.is_test]; rf=real[real.status=='REFUNDED']; base=rf.order_id.str.replace('-R$','',regex=True)
gross=real.set_index('order_id').gmv.reindex(base).values
q={'Raw rows':len(o),'Exact duplicate rows':o.duplicated().sum(),'Duplicate rows removed':len(o)-len(u),'UTC rows':o.created_at.str.endswith('Z').sum(),'City rows corrected':(o.city!=norm_city(o.city)).sum(),'Test orders':u.is_test.sum(),'Refund rows':len(rf),'Orders with multiple refunds':base.duplicated().sum(),'Partial refunds':(-rf.gmv.values<gross-0.01).sum(),'Cancelled orders':(real.status=='CANCELLED').sum(),'Delivered orders':(real.status=='DELIVERED').sum(),'Missing delivery minutes':o.delivered_minutes.isna().sum()}
pd.DataFrame(q.items(),columns=['check','count']).to_csv('outputs/quality_counts.csv',index=False)
d=pd.read_csv('outputs/clean_delivered.csv',parse_dates=['ts']); s=d[d.ts>='2026-09-28']
nt=s[s.night]; per=nt.groupby('customer_id').size(); e['n']=e.customer_id.map(per).fillna(0); t=e.experiment_group=='free_delivery'
rows=[]
for name,col in [('conversion',e.n>0),('repeat among all users',e.n>1)]:
    k=[col[t].sum(),col[~t].sum()]; n=[t.sum(),(~t).sum()]
    lo,hi=confint_proportions_2indep(k[0],n[0],k[1],n[1])
    rows.append([name,'two-proportion z',k[0]/n[0]-k[1]/n[1],lo,hi,proportions_ztest(k,n)[1]])
m=sm.GLM(e.n,sm.add_constant(t.astype(float)),family=sm.families.NegativeBinomial(alpha=1.0)).fit(cov_type='HC1')
ci=np.exp(m.conf_int().iloc[1]); rows.append(['night orders rate ratio','negative binomial, robust SE',np.exp(m.params.iloc[1]),ci.iloc[0],ci.iloc[1],m.pvalues.iloc[1]])
pd.DataFrame(rows,columns='metric test effect ci_low ci_high p'.split()).to_csv('outputs/tests.csv',index=False)
# A: daytime behaviour of night customers, before launch (less affected by night access)
night_ids=set(per.index); a=pd.read_csv('data/customers.csv'); a['night_customer']=a.customer_id.isin(night_ids)
for label,x in [('pre_day_orders',d[(d.ts<'2026-09-28')&~d.night]),('post_day_orders',s[~s.night])]: a[label]=a.customer_id.map(x.groupby('customer_id').size()).fillna(0)
A=a.groupby('night_customer')[['pre_day_orders','post_day_orders']].mean(); A.to_csv('outputs/daytime.csv')
# B: 4-week forecast with 14-day backtest
y=nt.set_index('ts').resample('D').size().astype(float)
def X(idx,trend):
    x=pd.get_dummies(idx.dayofweek).reindex(columns=range(7),fill_value=False).astype(float)
    if trend: x['t']=(idx-y.index[0]).days
    return x.values
tr,te=y[:-14],y[-14:]
err={k:np.mean(np.abs(te.values-sm.OLS(tr,X(tr.index,k)).fit().predict(X(te.index,k)))) for k in [False,True]}
best=min(err,key=err.get); f=pd.date_range(y.index[-1]+pd.Timedelta(days=1),periods=28)
pr=sm.OLS(y,X(y.index,best)).fit().get_prediction(X(f,best)).summary_frame(alpha=.05)
pd.DataFrame({'date':f,'forecast':pr['mean'].values,'low':pr.obs_ci_lower.values,'high':pr.obs_ci_upper.values}).round(1).to_csv('outputs/forecast.csv',index=False)
bt={'model':'weekday + trend' if best else 'weekday mean','mae':round(err[best],1),'mape_pct':round(float(np.mean(np.abs(te.values-sm.OLS(tr,X(tr.index,best)).fit().predict(X(te.index,best)))/te.values)*100),1),'naive_mae':round(float(np.mean(np.abs(te.values-np.tile(tr.values[-7:],2)))),1)}
pd.DataFrame([bt]).to_csv('outputs/backtest.csv',index=False)
for n in ['quality_counts','tests','daytime','backtest','forecast']: print(pd.read_csv(f'outputs/{n}.csv').head(12).to_string(index=False))
# Use the seasonal naive forecast when it backtests better than the regression
if bt['naive_mae']<bt['mae']:
    last=y[-7:].values; sd=np.std((y-y.shift(7)).dropna()); week=np.arange(28)//7+1
    point=np.tile(last,4); half=1.96*sd*np.sqrt(week)
    pd.DataFrame({'date':f,'forecast':point,'low':point-half,'high':point+half}).round({'low':1,'high':1}).to_csv('outputs/forecast.csv',index=False)
    pd.DataFrame([{'model':'seasonal naive (repeat last week)','mae':bt['naive_mae'],'mape_pct':round(float(np.mean(np.abs(te.values-np.tile(tr.values[-7:],2))/te.values)*100),1),'rejected_model_mae':bt['mae']}]).to_csv('outputs/backtest.csv',index=False)
