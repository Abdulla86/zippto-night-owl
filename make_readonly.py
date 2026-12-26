import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from settings import DB_URL
pw=make_url(os.environ['READONLY_DB_URL']).password
sql=open('sql/readonly_user.sql').read().replace("'change_me'",':pw')
with create_engine(DB_URL).begin() as c:
    for q in sql.split(';'):
        if q.strip(): c.execute(text(q),{'pw':pw} if ':pw' in q else {})
print('Read-only user ready')
