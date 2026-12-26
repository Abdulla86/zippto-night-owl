from settings import DB_URL
import os, pandas as pd, streamlit as st, plotly.express as px, plotly.graph_objects as go
from sqlalchemy import create_engine
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
@st.cache_data
def load():
    e=create_engine(DB_URL)
    d=pd.read_sql('SELECT v.*, a.experiment_group grp FROM v_orders v JOIN experiment_assignment a USING(customer_id)',e)
    d['week']=(d.ts-pd.Timestamp('2026-09-28')).dt.days//7+1; d['period']=d.night.map({1:'Night',0:'Day'})
    d['on_time']=(d.delivered_minutes<=d.promised_minutes)*100
    return d
d=load(); s=st.sidebar
page=s.radio('Page',['Overview','Night vs Day','Profitability','Experiment','Customers','Data Quality','Forecast','Ask the Data'])
for col,label in [('city','City'),('store_id','Store'),('period','Night/Day'),('grp','Experiment group'),('week','Week')]:
    pick=s.multiselect(label,sorted(d[col].unique()))
    if pick: d=d[d[col].isin(pick)]
lo,hi=s.slider('Hour (IST)',0,23,(0,23)); d=d[d.hr.between(lo,hi)]
dates=s.date_input('Dates',(d.ts.min(),d.ts.max())) if len(d) else []
if len(dates)==2: d=d[d.ts.dt.date.between(*dates)]
if d.empty: st.warning('No orders match these filters.'); st.stop()
st.title(page)
def bar(x,y,agg='mean',color='period'):
    g=d.groupby([x,color])[y].agg(agg).reset_index(); st.plotly_chart(px.bar(g,x=x,y=y,color=color,barmode='group',title=f'{y} by {x}'),width='stretch')
if page=='Overview':
    nc=d[d.night==1].groupby('customer_id').size()
    k={'Orders':f'{len(d):,}','GMV ₹':f'{d.gmv.sum():,.0f}','Net GMV ₹':f'{(d.gmv-d.refund).sum():,.0f}','AOV ₹':f'{d.gmv.mean():.0f}','Margin ₹':f'{d.cm.sum():,.0f}','Margin/order ₹':f'{d.cm.mean():.2f}','Night share':f'{d.night.mean():.1%}','Night repeat':f'{(nc>=2).mean():.1%}' if len(nc) else '–','On time':f'{d.on_time.mean():.1f}%'}
    for i,(a,b) in enumerate(k.items()):
        if i%3==0: cols=st.columns(3)
        cols[i%3].metric(a,b)
    bar('week','order_id','count'); bar('week','cm','sum'); bar('week','gmv','sum'); bar('city','cm')
elif page=='Night vs Day':
    bar('hr','order_id','count'); 
    for y in ['gmv','delivered_minutes','refund','on_time']: bar('city',y)
elif page=='Profitability':
    m=d[['revenue','rider_cost','store_cost','cm']].mean()
    st.plotly_chart(go.Figure(go.Waterfall(x=['Revenue','Rider','Packaging','Store','Margin'],measure=['absolute','relative','relative','relative','total'],y=[m.revenue,-m.rider_cost,-7,-m.store_cost,0])),width='stretch')
    bar('city','cm'); bar('hr','cm'); bar('store_id','cm')
    st.dataframe(d.groupby(['store_id','city','period']).cm.agg(['count','mean','sum']).sort_values('mean'))
    st.caption('Store cost is allocated per store over the whole period since launch.')
elif page=='Experiment':
    st.caption('Test results use all data and ignore the filters.')
    [st.dataframe(pd.read_csv(f'outputs/{n}.csv')) for n in ['balance','experiment','weekly']]
    bar('week','order_id','count','grp'); bar('week','gmv','mean','grp'); bar('week','cm','sum','grp')
elif page=='Customers':
    n=d.groupby(['customer_id','period']).size().reset_index(name='orders')
    st.plotly_chart(px.histogram(n,x='orders',color='period',barmode='group'),width='stretch'); bar('city','customer_id','nunique')
elif page=='Data Quality':
    st.caption('Whole dataset; filters do not apply.')
    st.table(pd.read_csv('outputs/quality_counts.csv'))
if page=='Forecast':
    f=pd.read_csv('outputs/forecast.csv'); st.caption('Whole dataset. 95% prediction interval.')
    st.plotly_chart(px.line(f,x='date',y=['forecast','low','high'])); st.dataframe(pd.read_csv('outputs/backtest.csv'))
if page=='Experiment': st.dataframe(pd.read_csv('outputs/tests.csv'))
if page=='Customers':
    first=d.groupby('customer_id').size()
    st.metric('Customers with 2+ orders in selection',f'{(first>1).mean():.1%}')
    st.caption('Daytime orders per customer, all data (selection bias: frequent buyers are more likely to try night).'); st.dataframe(pd.read_csv('outputs/daytime.csv'))
if page=='Ask the Data':
    from ask import ask
    q=st.text_input('Question about night and day economics')
    if q:
        try:
            sql,df,answer=ask(q); st.code(sql,language='sql'); st.dataframe(df); st.write(answer)
        except Exception as err: st.error(f'Could not answer: {type(err).__name__}: {err}')
if st.checkbox('Show supporting records'): st.dataframe(d.drop(columns='customer_id').head(500))
