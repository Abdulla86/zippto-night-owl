from settings import DB_URL
import os, re, pandas as pd
from sqlalchemy import create_engine, text
E_=create_engine(DB_URL)
run=lambda c,f:[c.execute(text(q.replace('%','%%') if False else q)) for q in open(f).read().split(';') if q.strip()]
with E_.begin() as c:
    for t in ['orders','experiment_assignment','customers','stores']: c.execute(text(f'DROP TABLE IF EXISTS {t}'))
    run(c,'sql/schema.sql')
pd.read_csv('data/orders.csv').to_sql('orders_raw',E_,if_exists='replace',index=False,chunksize=5000,method='multi')
for t in ['stores','customers','experiment_assignment']: pd.read_csv(f'data/{t}.csv').to_sql(t,E_,if_exists='append',index=False,chunksize=5000,method='multi')
d=pd.read_csv('outputs/clean_delivered.csv')
d['rider_cost']=d.hour.map(pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order)
cols='order_id customer_id store_id city ts gmv discount delivery_fee refund promised_minutes delivered_minutes rider_cost'.split()
d[cols].to_sql('orders',E_,if_exists='append',index=False,chunksize=5000,method='multi')
with E_.begin() as c: run(c,'sql/views.sql')
ans=[]
with E_.connect() as c:
    for block in open('sql/12_business_questions.sql').read().split('-- ')[1:]:
        q,sql=block.split('\n',1)
        res=pd.read_sql(text(sql.strip().rstrip(';')),c); print(q,res.round(3).to_dict('records'))
        ans.append({'question':q,'result':res.round(3).to_json(orient='records'),'sql':sql.strip()})
    v=pd.read_sql(text("SELECT night, COUNT(DISTINCT store_id) stores, SUM(cm) total FROM v_orders GROUP BY night"),c); print(v)
    w=pd.read_sql(text("SELECT store_id, AVG(cm) cm FROM v_orders WHERE night GROUP BY store_id ORDER BY cm"),c); print(len(w),w.cm.min(),w.cm.max())
pd.DataFrame(ans).to_csv('outputs/business_answers.csv',index=False)
