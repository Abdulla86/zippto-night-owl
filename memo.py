from settings import DB_URL
import pandas as pd
from sqlalchemy import create_engine
from reportlab.platypus import SimpleDocTemplate,Paragraph
from reportlab.lib.styles import getSampleStyleSheet
e=create_engine(DB_URL)
d=pd.read_sql('SELECT v.*,a.experiment_group grp FROM v_orders v JOIN experiment_assignment a USING(customer_id) WHERE night',e)
users=pd.read_sql('SELECT experiment_group g,COUNT(*) n FROM experiment_assignment GROUP BY g',e).set_index('g').n
st_=pd.read_sql('SELECT city,SUM(night_enabled) k FROM stores GROUP BY city',e).set_index('city').k.astype(float)
c=d[d.grp=='control']; pre=(c.revenue-c.rider_cost-7).astype(float)
fixed=st_*56*2300; act=d.groupby('city').cm.sum().astype(float)
est=c.groupby('city').size()*users.sum()/users['control']*pre.groupby(c.city).mean()-fixed
t=pd.DataFrame({'night_stores':st_,'actual_cm':act,'est_no_free_delivery':est}).round(0); print(t)
S=getSampleStyleSheet(); P=lambda x,s='BodyText':Paragraph(x,S[s])
body=[P('Zippto night delivery: CFO decision memo','Title'),
P('<b>Decision:</b> End night free delivery. Keep Bengaluru and Mumbai on a time-limited trial at the standard fee. Pause night operations in Hyderabad and Gurugram unless their fixed cost can be cut.'),
P('Evidence (28 Sep to 22 Nov 2026)','Heading2'),
P('1. Night margin is Rs -21.52 per order (Rs -6.32 lakh in total); day is Rs 97.17. With refunds deducted: Rs -34.44 and Rs 86.76.'),
P('2. Night store cost is Rs 70.23 per order and riders cost Rs 58. Average order value is Rs 475 at night, Rs 575 by day.'),
P('3. Free delivery raised night orders per user 14.9%, but the lift fell from 37% in week 1 to 0% in week 8. Margin per user (after refunds, before store cost) fell by Rs 8.77.'),
P('City view','Heading2')]+[P(f'{i}: actual Rs {r.actual_cm:,.0f}; estimate without free delivery Rs {r.est_no_free_delivery:,.0f}.') for i,r in t.iterrows()]+[
P('Risks','Heading2'),P('The estimates scale control-group behaviour to all users, exclude refunds and assume store costs are fully avoidable on closure. With refunds deducted, no city breaks even even without free delivery (Bengaluru Rs -57,647; Mumbai Rs -119,538), so the trial is a test, not a proven profit. Effects of closing on day orders and retention were not measured.'),
P('Next actions','Heading2'),P('Remove free delivery now. Review city margin weekly for four weeks. Set a stop rule: close a city that stays below break-even. Test closures in a few stores before wider changes.')]
SimpleDocTemplate('reports/CFO_Decision_Memo.pdf').build(body)
