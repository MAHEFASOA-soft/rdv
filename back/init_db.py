"""Commande de RELEASE (fiche : release_command) : crée la table si absente. Idempotent, exécutée avant chaque démarrage."""
import os

import psycopg

SQL = """CREATE TABLE IF NOT EXISTS answers (
  id SERIAL PRIMARY KEY,
  invitee VARCHAR(40) NOT NULL DEFAULT '',
  answer VARCHAR(3) NOT NULL CHECK (answer IN ('yes', 'no')),
  choice VARCHAR(60),
  message VARCHAR(500),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now())"""

with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as conn:
    conn.execute(SQL)
print("table answers prête")
