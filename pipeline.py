import sys, json, numpy as np, pandas as pd
from cleaning import norm_city, to_ist, store_cost
D=sys.argv[1] if len(sys.argv)>1 else 'data'
r=lambda f:pd.read_csv(f'{D}/{f}.csv')
o,stores,cust,exp=r('orders'),r('stores'),r('customers'),r('experiment_assignment')
cs=json.load(open(f'{D}/cost_sheet.json')); rider=r('cost_rider_by_hour').set_index('hour').rider_cost_per_order
utc=o.created_at.str.endswith('Z'); raw=len(o)
o['ts']=to_ist(o.created_at); o['city']=norm_city(o.city)
cols=['order_id','customer_id','store_id','status','gmv','discount','delivery_fee','ts','city']
u=o.drop_duplicates(cols); conflicts=int(u.order_id.duplicated().sum())
c=o.drop_duplicates('order_id'); dups=raw-len(c)
tests=int(c.is_test.sum()); c=c[~c.is_test]
ref=c[c.status=='REFUNDED']; ref=(-ref.set_index(ref.order_id.str.replace('-R$','',regex=True)).gmv).groupby(level=0).sum()
d=c[c.status=='DELIVERED'].copy(); d['refund']=d.order_id.map(ref).fillna(0)
d['night']=d.ts.dt.hour<4; d['hour']=d.ts.dt.hour
L=pd.Timestamp('2026-09-28'); s=d[d.ts>=L].copy()
nights=(s.ts.max().normalize()-L).days+1; ns=int(stores.night_enabled.sum())
fixed=nights*ns*cs['night_store_cost_per_store_per_night_inr']
s['revenue']=cs['gross_margin_on_goods']*(s.gmv-s.discount)+s.delivery_fee
s['rider_cost']=s.hour.map(rider); s['pack']=cs['packaging_cost_per_order']
s['store_cost']=store_cost(s,nights,cs['night_store_cost_per_store_per_night_inr'])
s['cm']=s.revenue-s.rider_cost-s['pack']-s.store_cost
s['on_time']=s.delivered_minutes<=s.promised_minutes
d.to_csv('outputs/clean_delivered.csv',index=False)
def summ(g): 
    a=g[['gmv','discount','refund','delivery_fee','revenue','rider_cost','pack','store_cost','cm','on_time']].mean(); a['orders']=len(g); a['refund_pct']=g.refund.sum()/g.gmv.sum()*100; return a
for n,key in [('night_day','night'),('city',['city','night']),('hour','hour'),('store_night',['store_id','night'])]:
    t_=s.groupby(key).apply(summ,include_groups=False).round(2); t_.to_csv(f'outputs/{n}.csv')
    if n!='store_night': print(f'\n== {n}\n',t_.T.to_string() if n=='night_day' else t_[['orders','gmv','cm']].to_string())
net=(s.groupby('city').gmv.sum()-s.groupby('city').refund.sum()).sort_values(ascending=False)
nc=s[s.night].groupby('customer_id').size()
print('\nQ1',len(d),'\nQ2',net.round(2).to_dict(),'\nQ3',s.night.mean()*100,'\nQ8',(nc>=2).mean()*100,len(nc),'\nQ10',dups,'exact',int(o.duplicated(o.columns.drop('ts')).sum()),'conflicts',conflicts,'\nQ11',int(utc.sum()))
print('raw',raw,'tests_after_dedup',tests,'refund_rows',len(ref),'orphan',int((~ref.index.isin(c.order_id)).sum()),'cancelled',int((c.status=='CANCELLED').sum()),'nights',nights,'stores',ns,'fixed',fixed,'last',s.ts.max())
print('CM with refunds deducted',(s.cm-s.refund).groupby(s.night).mean().round(2).to_dict())
# experiment
e=exp.merge(cust,on='customer_id',how='left').set_index('customer_id')
def per(x,name,val=None):
    g=x.groupby('customer_id'); e[name]=(g[val].sum() if val else g.size()).reindex(e.index).fillna(0)
per(d[d.ts<L],'pre_orders'); per(s[s.night],'night_orders'); per(s[~s.night],'day_orders'); per(s,'all_orders')
s['vcm']=s.revenue-s.rider_cost-s['pack']-s.refund
per(s,'var_margin','vcm'); per(s[s.night],'night_var_margin','vcm')
e['converted']=(e.night_orders>0).astype(float); e['repeat']=(e.night_orders>1).astype(float)
T=e[e.experiment_group=='free_delivery']; C=e[e.experiment_group=='control']; rng=np.random.default_rng(1); rows=[]
for m in ['pre_orders','converted','repeat','night_orders','day_orders','all_orders','var_margin','night_var_margin']:
    a,b=T[m].values,C[m].values; diff=a.mean()-b.mean()
    boot=[rng.choice(a,len(a)).mean()-rng.choice(b,len(b)).mean() for _ in range(2000)]
    se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    from math import erfc,sqrt
    rows.append([m,a.mean(),b.mean(),diff,diff/b.mean()*100,*np.percentile(boot,[2.5,97.5]),erfc(abs(diff/se)/sqrt(2))])
x=pd.DataFrame(rows,columns='metric free control diff lift_pct ci_low ci_high p'.split()); x.to_csv('outputs/experiment.csv',index=False)
print(len(T),len(C),'\n',x.round(4).to_string(index=False))
s=s.merge(exp,on='customer_id'); s['week']=(s.ts-L).dt.days//7+1
w=s[s.night].groupby(['week','experiment_group']).size().unstack(); w['lift_pct']=(w.free_delivery/len(T)/(w.control/len(C))-1)*100
w.to_csv('outputs/weekly.csv'); print(w.round(1).to_string())
print(s.groupby(['experiment_group','night'])[['gmv','delivery_fee','vcm']].mean().round(2))
