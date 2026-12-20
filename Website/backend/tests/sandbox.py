"""Disposable PostgreSQL temporary tables shadow personal data for API and browser tests."""
import contextlib
from unittest.mock import patch
from backend import db

@contextlib.contextmanager
def workspace():
    db.start()
    with db.connect() as conn:
        conn.autocommit=True
        for table in ('chats','decisions','visits','watch','documents','models'):
            conn.execute(f'CREATE TEMP TABLE {table} (LIKE public.{table} INCLUDING ALL)')
        with patch.object(db,'connect',lambda:contextlib.nullcontext(conn)),patch.object(db,'start',lambda:None):
            from backend.learning import learn
            learn()
            yield conn
