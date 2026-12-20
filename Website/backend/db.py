"""Local password-protected PostgreSQL, or a user-provided PostgreSQL DSN."""
import hashlib
import os
from pathlib import Path
import secrets
import subprocess

import psycopg
from psycopg.rows import dict_row
from .common import DATA, ROOT, save

DSN = os.getenv('DATABASE_URL', '')
PORT = int(os.getenv('BUFFETT_PG_PORT', '55137'))
PGDATA = DATA/'postgres'
KEY = DATA/'private/db.key'


def local_bin():
    import pgembed
    root = Path(pgembed.__file__).parent/'pginstall'
    if os.name == 'nt' and not str(root).isascii():
        # Windows initdb writes its installation path into UTF-8 SQL in the local codepage.
        # Only the packaged binaries need a short ASCII path. The database stays in data/.
        import _winapi
        alias = Path(root.anchor)/('BuffettAI-PG-'+hashlib.sha256(str(root).encode()).hexdigest()[:10])
        if not alias.exists():
            _winapi.CreateJunction(str(root),str(alias))
        if not root.samefile(alias):
            raise RuntimeError('数据库程序路径冲突')
        root = alias
    return root/'bin'


def connect():
    if DSN:
        return psycopg.connect(DSN,connect_timeout=5,row_factory=dict_row)
    return psycopg.connect(host='127.0.0.1',port=PORT,user='postgres',dbname='postgres',
                           password=KEY.read_text().strip(),connect_timeout=3,row_factory=dict_row)


def start():
    if not DSN:
        bindir=local_bin()
        if not (PGDATA/'PG_VERSION').is_file():
            if not KEY.is_file():
                save(KEY,secrets.token_hex(24).encode())
            subprocess.run([bindir/'initdb','-D',PGDATA,'-E','UTF8','--locale=C','-U','postgres',
                            '--auth=scram-sha-256','--pwfile='+str(KEY)],check=True)
        ctl=[bindir/'pg_ctl','-D',PGDATA]
        if subprocess.run(ctl+['status'],capture_output=True).returncode:
            (ROOT/'logs').mkdir(exist_ok=True)
            subprocess.run(ctl+['-w','-l',ROOT/'logs/postgres.log','-o',
                         f'-h 127.0.0.1 -p {PORT} -c shared_buffers=48MB -c max_connections=30','start'],check=True)
    with connect() as db:
        db.execute(SCHEMA)


def stop():
    if not DSN and (PGDATA/'postmaster.pid').exists():
        subprocess.run([local_bin()/'pg_ctl','-D',PGDATA,'-m','fast','-w','stop'],check=True)


SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS passages(
    id text PRIMARY KEY, kind text NOT NULL, title text NOT NULL, year integer NOT NULL,
    available date NOT NULL, author text NOT NULL, url text NOT NULL, location text NOT NULL,
    body text NOT NULL, embedding vector(1024),
    words tsvector GENERATED ALWAYS AS (to_tsvector('english', title || ' ' || body)) STORED
);
CREATE INDEX IF NOT EXISTS passage_terms ON passages USING gin(words);
CREATE INDEX IF NOT EXISTS passage_date ON passages(available);
CREATE TABLE IF NOT EXISTS watch(
    ticker text PRIMARY KEY, created timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS documents(
    id text PRIMARY KEY, name text NOT NULL, created timestamptz NOT NULL DEFAULT now(),
    ticker text NOT NULL, pages jsonb NOT NULL
);
CREATE TABLE IF NOT EXISTS visits(
    ticker text PRIMARY KEY, visited timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS decisions(
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ticker text NOT NULL,
    asof date NOT NULL, created timestamptz NOT NULL DEFAULT now(),
    report jsonb NOT NULL, note text NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS models(
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, stamp timestamptz DEFAULT now(),
    signature text UNIQUE NOT NULL, state jsonb NOT NULL, active boolean NOT NULL DEFAULT false
);
CREATE UNIQUE INDEX IF NOT EXISTS one_model ON models(active) WHERE active;
CREATE TABLE IF NOT EXISTS chats(
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ticker text NOT NULL, asof date NOT NULL,
    created timestamptz DEFAULT now(), question text NOT NULL, result jsonb NOT NULL
);
"""
