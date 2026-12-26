import pandas as pd
from cleaning import norm_city, to_ist, store_cost
def test_city(): assert list(norm_city(pd.Series(['BLR','bengaluru ','Gurgaon','Hyd','mumbai'])))==['Bengaluru','Bengaluru','Gurugram','Hyderabad','Mumbai']
def test_utc_crosses_midnight(): assert str(to_ist(pd.Series(['2026-09-27T18:30:00Z']))[0])=='2026-09-28 00:00:00'
def test_ist_unchanged(): assert to_ist(pd.Series(['2026-09-28 03:59:59']))[0].hour==3
def test_store_cost_reconciles():
    d=pd.DataFrame({'store_id':list('AABB'),'night':[True,True,True,False]})
    assert store_cost(d,56).sum()==2*56*2300
def test_answers():
    d=pd.read_csv('outputs/clean_delivered.csv')
    assert len(d)==316981 and d.order_id.is_unique and (d.refund>=0).all()
