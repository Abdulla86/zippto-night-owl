"""Streamlit Community Cloud entry point.

Community Cloud deploys this file. The dashboard itself is app.py, which queries
the TiDB Cloud (MySQL compatible) database configured in the app secrets as
DB_URL. app_offline.py is the no-database fallback that reads outputs/*.csv.
"""
import runpy

runpy.run_path('app.py', run_name='__main__')
