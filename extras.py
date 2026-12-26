from settings import DB_URL
import numpy as np, pandas as pd
from sqlalchemy import create_engine
e=create_engine(DB_URL)
s=pd.read_sql('SELECT v.*,a.experiment_group grp FROM v_orders v JOIN experiment_assignment a USING(customer_id)',e)
s['cm']=s.cm.astype(float); s['week']=(s.ts-pd.Timestamp('2026-09-28')).dt.days//7+1
s['band']=pd.cut(s.hr,[-1,3,11,17,23],labels=['night','morning','afternoon','evening'])
br={k:s.groupby(c,observed=True).cm.agg(orders='size',cm_per_order='mean',total='sum',positive_pct=lambda x:(x>0).mean()*100).round(2).reset_index() for k,c in {'night_day':'night','city':['city','night'],'hour':'hr','band':'band','week':['week','night'],'store':['store_id','night'],'group':['grp','night']}.items()}
a=pd.read_sql('SELECT a.experiment_group g,c.* FROM experiment_assignment a JOIN customers c USING(customer_id)',e)
old=pd.read_csv('outputs/clean_delivered.csv',parse_dates=['ts']); old=old[old.ts<'2026-09-28'].groupby('customer_id').agg(pre_orders=('gmv','size'),pre_spend=('gmv','sum'))
a=a.join(old,on='customer_id').fillna({'pre_orders':0,'pre_spend':0})
a['tenure_days']=(pd.Timestamp('2026-09-28')-pd.to_datetime(a.signup_date)).dt.days
a=pd.concat([a,pd.get_dummies(a.city,dtype=float)],axis=1)
m=a.groupby('g')[['pre_orders','pre_spend','tenure_days',*a.city.unique()]].agg(['mean','var']).T
bal=m.xs('mean',level=1).copy(); v=m.xs('var',level=1); bal['smd']=(bal.free_delivery-bal.control)/np.sqrt((v.free_delivery+v.control)/2)
bal=bal.round(4).reset_index(names='variable'); bal.to_csv('outputs/balance.csv',index=False)
x=pd.read_csv('outputs/experiment.csv'); o=x[x.metric!='pre_orders'].p.sort_values(); n=len(o)
x['p_holm']=pd.Series(np.minimum(np.maximum.accumulate(o.values*np.arange(n,0,-1)),1),index=o.index); x.to_csv('outputs/experiment.csv',index=False)
size=a.g.value_counts(); nt=s[s.night==1]
w=nt.groupby(['week','grp']).agg(users=('customer_id','nunique'),aov=('gmv','mean'),cm=('cm','sum')).unstack()
wk=pd.DataFrame({'conv_free_pct':w.users.free_delivery/size.free_delivery*100,'conv_control_pct':w.users.control/size.control*100,'aov_free':w.aov.free_delivery,'aov_control':w.aov.control,'cm_per_user_free':w.cm.free_delivery/size.free_delivery,'cm_per_user_control':w.cm.control/size.control}).astype(float).round(3).reset_index(); wk.to_csv('outputs/weekly.csv',index=False)
with pd.ExcelWriter('outputs/results.xlsx') as xl:
    for k,t in {'answers':pd.read_csv('outputs/business_answers.csv'),'balance':bal,'experiment':x,'weekly':wk,**br}.items(): t.to_excel(xl,sheet_name=k,index=False)
for k in ['city','hour','store']: print(br[k][br[k].get('night',1)==1].to_string(index=False) if k!='hour' else br[k].head(4).to_string(index=False))
print(bal.to_string(index=False)); print(x[['metric','p','p_holm']].round(4).to_string(index=False)); print(wk.to_string(index=False))
