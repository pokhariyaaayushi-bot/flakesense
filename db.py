import os

import psycopg
from psycopg.types.json import Jsonb

URL = os.getenv("DATABASE_URL",
                "postgresql://postgres:devpass@127.0.0.1:5432/postgres")


def connect():
    return psycopg.connect(URL)


def init():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                repo TEXT PRIMARY KEY,
                total INTEGER NOT NULL,
                results JSONB NOT NULL,
                scanned_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )""")


def load(repo):
    with connect() as conn:
        return conn.execute(
            "SELECT total, results FROM scans WHERE repo = %s", (repo,)
        ).fetchone()


def save(repo, total, results):
    with connect() as conn:
        conn.execute("""
            INSERT INTO scans (repo, total, results) VALUES (%s, %s, %s)
            ON CONFLICT (repo) DO UPDATE SET total = EXCLUDED.total,
                results = EXCLUDED.results, scanned_at = now()""",
            (repo, total, Jsonb(results)))