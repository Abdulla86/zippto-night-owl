from dotenv import load_dotenv
load_dotenv()
import os, requests, sqlglot, pandas as pd
from sqlglot import exp
from sqlalchemy import create_engine, text
def validate(sql):
    st=sqlglot.parse(sql,read='mysql')
    if len(st)!=1 or not isinstance(st[0],exp.Select): raise ValueError('Only one SELECT is allowed')
    if {t.sql().lower() for t in st[0].find_all(exp.Table)}!={'v_ai'}: raise ValueError('Only v_ai may be queried')
    if any(f.name.lower() in ('sleep','benchmark','load_file','get_lock') for f in st[0].find_all(exp.Anonymous)): raise ValueError('Function not allowed')
    return st[0].limit(200).sql('mysql') if not st[0].args.get('limit') else st[0].sql('mysql')
def llm(p):
    r=requests.post('https://api.groq.com/openai/v1/chat/completions',timeout=60,headers={'Authorization':f"Bearer {os.environ['GROQ_API_KEY']}"},json={'model':os.getenv('LLM_MODEL','openai/gpt-oss-120b'),'max_completion_tokens':2000,'messages':[{'role':'user','content':p}]})
    r.raise_for_status(); return r.json()['choices'][0]['message']['content']
def ask(question):
    sql=llm('Write one MySQL SELECT on view v_ai(city, store_id, ts, hr, night, week, grp, gmv, refund, revenue, rider_cost, store_cost, cm, on_time). One row per delivered order since launch; night is 0/1; cm is margin in INR. Reply with SQL only. Question: '+question)
    sql=validate(sql.strip().strip('`').removeprefix('sql').strip().rstrip(';'))
    with create_engine(os.environ['READONLY_DB_URL']).connect() as c:
        c.execute(text('SET SESSION MAX_EXECUTION_TIME=10000')); df=pd.read_sql(text(sql),c)
    return sql,df,llm(f'Question: {question}\nResult:\n{df.head(30).to_csv(index=False)}\nAnswer in two sentences using only these numbers. Do not claim causes the data does not show.')
