import numpy as np, pandas as pd
ALIAS={'bombay':'Mumbai','bangalore':'Bengaluru','blr':'Bengaluru','gurgaon':'Gurugram','hyd':'Hyderabad'}
def norm_city(s):
    k=s.str.strip().str.lower(); return k.map(ALIAS).fillna(k.str.title())
def to_ist(s):
    utc=s.str.endswith('Z'); t=pd.to_datetime(s.str.rstrip('Z').str.replace('T',' '))
    return t+pd.to_timedelta(np.where(utc,330,0),unit='min')
def store_cost(df,nights,rate=2300):
    n=df.groupby('store_id').night.transform('sum')
    return pd.Series(np.where(df.night,rate*nights/n.where(n>0,1),0),index=df.index)
