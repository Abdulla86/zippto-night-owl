"""Zippto Night Owl - public Streamlit demo.

Reads only the precomputed result files in outputs/, so it runs with no database
and no API key. The full order-level app (app.py) runs against MySQL; see README.
"""
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='Zippto Night Owl', layout='wide')
O = 'outputs'
METRICS = ['gmv', 'discount', 'refund', 'delivery_fee', 'revenue', 'rider_cost', 'pack', 'store_cost', 'cm', 'on_time']


@st.cache_data
def load(name):
    p = os.path.join(O, f'{name}.csv')
    return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()


def agg(df):
    """Order-weighted roll-up of precomputed mean-per-order rows."""
    if df is None or len(df) == 0:
        return None
    n = float(df.orders.sum())
    if n <= 0:
        return None
    out = {'orders': n}
    for c in METRICS:
        if c in df.columns:
            out[c] = float((df[c] * df.orders).sum() / n)
    g = float((df.gmv * df.orders).sum())
    out['refund_pct'] = float((df.refund * df.orders).sum() / g * 100) if g else 0.0
    return out


def money(x, d=0):
    return f"\u20b9{x:,.{d}f}"


nd = load('night_day')
city = load('city')
hour = load('hour')
store = load('store_night')

s = st.sidebar
s.title('Filters')
cities = s.multiselect('City', sorted(city.city.unique())) if len(city) else []
period = s.radio('Period', ['All', 'Night', 'Day'], horizontal=False)
hrs = s.slider('Hour of day (IST)', 0, 23, (0, 23))
s.caption('The hour filter applies to the hourly charts.')

sel = nd.copy()
if len(sel) and period != 'All':
    sel = sel[sel.night == (period == 'Night')]
if cities and len(city):
    cbase = city[city.city.isin(cities)]
    if period != 'All':
        cbase = cbase[cbase.night == (period == 'Night')]
    base = cbase
else:
    base = sel
k = agg(base)

st.title('Zippto Night Owl')
st.caption('Night delivery economics for a 10-minute grocery app: 4 cities, night window 28 Sep - 22 Nov 2026 '
           '(173,726 delivered orders; 316,981 in the full dataset). This demo reads the precomputed results in outputs/.')

page = s.radio('Page', ['Overview', 'Night vs Day', 'Profitability', 'Experiment', 'Data Quality', 'Forecast', 'Answers'])

if k is None:
    st.warning('No rows for this filter.')
    st.stop()

if page == 'Overview':
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Orders', f"{k['orders']:,.0f}")
    c2.metric('GMV', money(k['gmv']))
    c3.metric('Net GMV', money(k['gmv'] - k['refund']))
    c4.metric('AOV', money(k['gmv']))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Margin', money(k['cm'] * k['orders']))
    c2.metric('Margin per order', money(k['cm'], 2))
    ns = agg(nd[nd.night]) if len(nd) else None
    tot = agg(nd) if len(nd) else None
    c3.metric('Night share of orders', f"{ns['orders'] / tot['orders']:.1%}" if ns and tot else '-')
    c4.metric('On time', f"{k['on_time']:.1%}")
    if len(city):
        g = city.copy()
        g['period'] = g.night.map({True: 'Night', False: 'Day'})
        st.plotly_chart(px.bar(g, x='city', y='orders', color='period', barmode='group',
                               title='Orders by city'), width='stretch')
        st.plotly_chart(px.bar(g, x='city', y='cm', color='period', barmode='group',
                               title='Margin per order by city (INR)'), width='stretch')
    if len(hour):
        st.plotly_chart(px.line(hour, x='hour', y='orders', markers=True, title='Orders by hour of day (IST)'),
                        width='stretch')
        st.plotly_chart(px.line(hour, x='hour', y='cm', markers=True, title='Margin per order by hour (INR)'),
                        width='stretch')

elif page == 'Night vs Day':
    t = nd.copy()
    t['period'] = t.night.map({True: 'Night', False: 'Day'})
    show = pd.DataFrame({
        'Orders': t.orders,
        'GMV per order': t.gmv.round(2),
        'AOV after discount': (t.gmv - t.discount).round(2),
        'Refunds % of GMV': t.refund_pct.round(2),
        'On time %': (t.on_time * 100).round(1),
        'Margin per order': t.cm.round(2),
        'Margin after refunds': (t.cm - t.refund).round(2),
    })
    show.insert(0, 'Period', t.period.values)
    st.dataframe(show.set_index('Period'), width='stretch')
    st.caption('Night is 00:00-03:59 IST. Means are per order; refunds are netted on the parent order.')
    if len(city):
        g = city.copy()
        g['period'] = g.night.map({True: 'Night', False: 'Day'})
        for y, title in [('gmv', 'GMV per order by city'), ('cm', 'Margin per order by city'),
                         ('on_time', 'On-time rate by city')]:
            st.plotly_chart(px.bar(g, x='city', y=y, color='period', barmode='group', title=title),
                            width='stretch')
    if len(hour):
        st.plotly_chart(px.bar(hour, x='hour', y='orders', title='Orders by hour of day (IST)'), width='stretch')

elif page == 'Profitability':
    n = agg(nd[nd.night]) if len(nd) else None
    if n:
        st.subheader('Night order economics, per order')
        fig = go.Figure(go.Waterfall(
            x=['Revenue', 'Rider', 'Packaging', 'Store (fixed)', 'Contribution margin'],
            measure=['absolute', 'relative', 'relative', 'relative', 'total'],
            y=[n['revenue'], -n['rider_cost'], -n['pack'], -n['store_cost'], 0]))
        fig.update_layout(title='Night contribution margin build (INR per order)')
        st.plotly_chart(fig, width='stretch')
        st.caption('Store cost is the fixed night store cost allocated across each store\'s night orders over the 8 weeks.')
    if len(store):
        sn = store[store.night].sort_values('cm')
        st.subheader('Night margin by store')
        st.dataframe(sn[['store_id', 'orders', 'gmv', 'cm', 'on_time']].round(2).rename(
            columns={'store_id': 'Store', 'orders': 'Night orders', 'gmv': 'GMV/order',
                     'cm': 'Margin/order', 'on_time': 'On time'}), width='stretch', hide_index=True)
    if len(city):
        g = city[city.night].sort_values('cm')
        st.plotly_chart(px.bar(g, x='city', y='cm', title='Night margin per order by city (INR)'), width='stretch')

elif page == 'Experiment':
    st.caption('Free-delivery test on night orders: random half of users, 8 weeks. These tables use all data and ignore the sidebar filters.')
    a = load('experiment')
    if len(a):
        st.subheader('Test readout')
        st.dataframe(a.round(4), width='stretch', hide_index=True)
    b = load('balance')
    if len(b):
        st.subheader('Randomisation balance')
        st.dataframe(b, width='stretch', hide_index=True)
    w = load('weekly')
    if len(w):
        st.subheader('Weekly conversion by arm')
        m = w.melt(id_vars='week', value_vars=['conv_free_pct', 'conv_control_pct'],
                   var_name='arm', value_name='night_conversion_pct')
        m['arm'] = m.arm.map({'conv_free_pct': 'Free delivery', 'conv_control_pct': 'Control'})
        st.plotly_chart(px.line(m, x='week', y='night_conversion_pct', color='arm', markers=True,
                                title='Night conversion by week (%)'), width='stretch')
        st.dataframe(w.round(3), width='stretch', hide_index=True)
    tt = load('tests')
    if len(tt):
        st.subheader('Placebo and conversion tests')
        st.dataframe(tt.round(4), width='stretch', hide_index=True)
    d = load('daytime')
    if len(d):
        st.subheader('Daytime orders per customer (placebo check)')
        st.dataframe(d.round(3), width='stretch', hide_index=True)

elif page == 'Data Quality':
    st.caption('Whole dataset; the sidebar filters do not apply.')
    q = load('quality_counts')
    r = load('data_quality_report')
    if len(q):
        st.dataframe(q, width='stretch', hide_index=True)
    if len(r):
        st.dataframe(r, width='stretch', hide_index=True)

elif page == 'Forecast':
    st.caption('Whole dataset. 95% prediction interval.')
    f = load('forecast')
    if len(f):
        f['date'] = pd.to_datetime(f.date)
        fig = px.line(f, x='date', y='forecast', title='Night orders per day, 4-week forecast')
        fig.add_scatter(x=f.date, y=f.low, mode='lines', name='95% low', line=dict(dash='dot'))
        fig.add_scatter(x=f.date, y=f.high, mode='lines', name='95% high', line=dict(dash='dot'))
        st.plotly_chart(fig, width='stretch')
    b = load('backtest')
    if len(b):
        st.dataframe(b, width='stretch', hide_index=True)

elif page == 'Answers':
    st.caption('The 12 business questions, answered from the full order table.')
    a = load('business_answers')
    if len(a):
        for _, row in a.iterrows():
            st.markdown(f"**{row['question']}**")
            st.code(str(row['result']), language='json')
            st.code(str(row['sql']), language='sql')

st.divider()
st.caption('Built for the AccioJob India AI Open, Round 2. Code, SQL and the CFO memo are in the repo. '
           'This public demo reads the precomputed outputs; the order-level app (app.py) runs on MySQL.')
