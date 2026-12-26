import os
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from sqlalchemy import create_engine, text, bindparam

st.set_page_config(page_title='Zippto Night Owl', layout='wide')
LAUNCH = '2026-09-28'
VIEW_SQL = ("SELECT v.order_id, v.customer_id, v.city, v.store_id, v.ts, v.hr, v.night, "
            "FLOOR(DATEDIFF(v.ts,'" + LAUNCH + "')/7)+1 AS week, a.experiment_group AS grp, "
            "v.gmv, v.refund, v.revenue, v.rider_cost, v.store_cost, v.cm, "
            "v.delivered_minutes, v.promised_minutes "
            "FROM v_orders v JOIN experiment_assignment a USING(customer_id)")


def db_url():
    for get in (lambda: st.secrets.get('DB_URL'), lambda: os.environ.get('DB_URL')):
        try:
            url = get()
        except Exception:
            url = None
        if url:
            return url
    return None


@st.cache_resource
def engine():
    url = db_url()
    if not url:
        st.error('No database configured: set DB_URL in the app secrets.')
        st.stop()
    return create_engine(url, pool_pre_ping=True, pool_recycle=600)


@st.cache_data(ttl=900, show_spinner='Querying the database...')
def run_query(sql, params_tuple):
    params = {k: (list(v) if isinstance(v, tuple) else v) for k, v in params_tuple}
    q = text(sql)
    for k, v in params.items():
        if isinstance(v, list):
            q = q.bindparams(bindparam(k, expanding=True))
    with engine().connect() as conn:
        return pd.read_sql(q, conn, params=params)


def filtered_sql(city, store, period, grp, hours, dates):
    sql, params = VIEW_SQL + ' WHERE 1=1', {}
    if city:
        sql += ' AND v.city IN :city'; params['city'] = tuple(city)
    if store:
        sql += ' AND v.store_id IN :store'; params['store'] = tuple(store)
    if period:
        sql += ' AND v.night IN :night'; params['night'] = tuple(1 if p == 'Night' else 0 for p in period)
    if grp:
        sql += ' AND a.experiment_group IN :grp'; params['grp'] = tuple(grp)
    lo, hi = hours
    if (lo, hi) != (0, 23):
        sql += ' AND v.hr BETWEEN :hlo AND :hhi'; params['hlo'], params['hhi'] = lo, hi
    if dates and len(dates) == 2:
        sql += ' AND DATE(v.ts) BETWEEN :d0 AND :d1'
        params['d0'], params['d1'] = str(dates[0]), str(dates[1])
    return sql + ' ORDER BY v.ts', tuple(params.items())


def show_sql(sql, params_tuple, rows):
    with st.expander('SQL behind this view (runs on TiDB Cloud, MySQL compatible)'):
        st.code(sql, language='sql')
        if params_tuple:
            st.caption('Bind parameters: ' + ', '.join(f'{k}={list(v) if isinstance(v, tuple) else v}'
                                                       for k, v in params_tuple))
        st.caption(f'{rows:,} rows returned to the app')


def group_sql(sql, params_tuple=()):
    return run_query(sql, params_tuple)


s = st.sidebar
dims = run_query('SELECT store_id, city FROM stores ORDER BY store_id', ())
city = s.multiselect('City', sorted(dims.city.unique()))
store = s.multiselect('Store', sorted(dims.store_id))
period = s.multiselect('Night/Day', ['Night', 'Day'])
grp = s.multiselect('Experiment group', ['free_delivery', 'control'])
hours = s.slider('Hour (IST)', 0, 23, (0, 23))
dates = s.date_input('Dates', (pd.Timestamp('2026-09-28'), pd.Timestamp('2026-11-22')))
page = s.radio('Page', ['Overview', 'Night vs Day', 'Profitability', 'Experiment', 'Customers',
                        'Data Quality', 'Forecast', 'Ask the Data'])

sql, params = filtered_sql(city, store, period, grp, hours, dates)
d = run_query(sql, params)
d['period'] = d.night.map({1: 'Night', 0: 'Day'})
d['on_time'] = (d.delivered_minutes <= d.promised_minutes) * 100
d['ts'] = pd.to_datetime(d.ts)

st.title(page)
st.caption('Live queries against the cleaned orders table in TiDB Cloud (MySQL compatible). '
           'Filters are applied in SQL, not in the browser.')
show_sql(sql, params, len(d))

if d.empty:
    st.warning('No orders match these filters.')
    st.stop()


def bar(x, y, agg='mean', color='period'):
    g = d.groupby([x, color])[y].agg(agg).reset_index()
    st.plotly_chart(px.bar(g, x=x, y=y, color=color, barmode='group', title=f'{y} by {x}'),
                    width='stretch')


if page == 'Overview':
    nc = d[d.night == 1].groupby('customer_id').size()
    k = {'Orders': f'{len(d):,}', 'GMV ₹': f'{d.gmv.sum():,.0f}',
         'Net GMV ₹': f'{(d.gmv - d.refund).sum():,.0f}', 'AOV ₹': f'{d.gmv.mean():.0f}',
         'Margin ₹': f'{d.cm.sum():,.0f}', 'Margin/order ₹': f'{d.cm.mean():.2f}',
         'Night share': f'{d.night.mean():.1%}',
         'Night repeat': f'{(nc >= 2).mean():.1%}' if len(nc) else '–',
         'On time': f'{d.on_time.mean():.1f}%'}
    for i, (a, b) in enumerate(k.items()):
        if i % 3 == 0:
            cols = st.columns(3)
        cols[i % 3].metric(a, b)
    bar('week', 'order_id', 'count'); bar('week', 'cm', 'sum'); bar('week', 'gmv', 'sum'); bar('city', 'cm')
elif page == 'Night vs Day':
    bar('hr', 'order_id', 'count')
    for y in ['gmv', 'delivered_minutes', 'refund', 'on_time']:
        bar('city', y)
elif page == 'Profitability':
    m = d[['revenue', 'rider_cost', 'store_cost', 'cm']].mean()
    st.plotly_chart(go.Figure(go.Waterfall(
        x=['Revenue', 'Rider', 'Packaging', 'Store', 'Margin'],
        measure=['absolute', 'relative', 'relative', 'relative', 'total'],
        y=[m.revenue, -m.rider_cost, -7, -m.store_cost, 0])), width='stretch')
    bar('city', 'cm'); bar('hr', 'cm'); bar('store_id', 'cm')
    st.dataframe(d.groupby(['store_id', 'city', 'period']).cm.agg(['count', 'mean', 'sum']).sort_values('mean'))
    st.caption('Store cost is allocated per store over the whole period since launch.')
elif page == 'Experiment':
    live = ('SELECT a.experiment_group AS grp, COUNT(DISTINCT v.customer_id) AS users, '
            'COUNT(*) AS night_orders, ROUND(COUNT(*)/COUNT(DISTINCT v.customer_id),3) AS night_orders_per_user '
            "FROM v_orders v JOIN experiment_assignment a USING(customer_id) WHERE v.night=1 "
            'GROUP BY a.experiment_group')
    e = group_sql(live)
    st.subheader('Night orders per assigned user, since launch')
    st.dataframe(e, hide_index=True)
    if len(e) == 2:
        f = e.set_index('grp').night_orders_per_user
        lift = (f.get('free_delivery', 0) / f.get('control', 1) - 1) * 100
        st.metric('Lift in night orders per user', f'{lift:.1f}%')
    with st.expander('SQL behind the experiment table'):
        st.code(live, language='sql')
    wk = ("SELECT FLOOR(DATEDIFF(v.ts,'" + LAUNCH + "')/7)+1 AS week, a.experiment_group AS grp, "
          'COUNT(*)/COUNT(DISTINCT v.customer_id) AS night_orders_per_user '
          "FROM v_orders v JOIN experiment_assignment a USING(customer_id) WHERE v.night=1 "
          'GROUP BY week, grp ORDER BY week')
    w = group_sql(wk)
    st.plotly_chart(px.line(w, x='week', y='night_orders_per_user', color='grp', markers=True,
                            title='Night orders per user by week'), width='stretch')
    st.caption('Precomputed statistics from the analysis (bootstrap confidence intervals, balance checks):')
    for n in ['balance', 'experiment', 'weekly']:
        st.dataframe(pd.read_csv(f'outputs/{n}.csv'), hide_index=True)
    st.dataframe(pd.read_csv('outputs/tests.csv'), hide_index=True)
elif page == 'Customers':
    n = d.groupby(['customer_id', 'period']).size().reset_index(name='orders')
    st.plotly_chart(px.histogram(n, x='orders', color='period', barmode='group'), width='stretch')
    bar('city', 'customer_id', 'nunique')
    first = d.groupby('customer_id').size()
    st.metric('Customers with 2+ orders in selection', f'{(first > 1).mean():.1%}')
    st.caption('Daytime orders per customer, all data (selection bias: frequent buyers are more likely to try night).')
    st.dataframe(pd.read_csv('outputs/daytime.csv'), hide_index=True)
elif page == 'Data Quality':
    st.caption('Cleaning counts from the pipeline; these do not change with the filters.')
    st.table(pd.read_csv('outputs/quality_counts.csv'))
elif page == 'Forecast':
    f = pd.read_csv('outputs/forecast.csv')
    st.caption('Whole dataset. 95% prediction interval.')
    st.plotly_chart(px.line(f, x='date', y=['forecast', 'low', 'high']), width='stretch')
    st.dataframe(pd.read_csv('outputs/backtest.csv'), hide_index=True)
elif page == 'Ask the Data':
    key = None
    try:
        key = st.secrets.get('GROQ_API_KEY')
    except Exception:
        key = None
    key = key or os.environ.get('GROQ_API_KEY')
    st.caption('Natural-language questions are translated to SQL over the read-only view v_ai, '
               'then validated with sqlglot before they run.')
    if not key:
        st.info('This page needs a GROQ_API_KEY. It is not configured in this deployment, so the '
                'text-to-SQL demo is switched off. Every other page runs live SQL against the database.')
        st.code('SELECT city, COUNT(*) AS night_orders, ROUND(AVG(cm), 2) AS margin_per_order\n'
                'FROM v_ai\nWHERE night = 1\nGROUP BY city\nORDER BY margin_per_order;', language='sql')
    else:
        from ask import ask
        q = st.text_input('Question about night and day economics')
        if q:
            try:
                qsql, df, answer = ask(q)
                st.code(qsql, language='sql'); st.dataframe(df); st.write(answer)
            except Exception as err:
                st.error(f'Could not answer: {type(err).__name__}: {err}')

if st.checkbox('Show supporting records'):
    st.dataframe(d.drop(columns=['customer_id']).head(500), hide_index=True)
