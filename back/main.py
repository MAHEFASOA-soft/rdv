"""API de l'invitation : reçoit la réponse de la personne invitée, permet à l'expéditeur de la consulter.
Configuration uniquement par variables d'environnement fournies par la plateforme :
DATABASE_URL, ADMIN_TOKEN (secret), CORS_ALLOW_ORIGIN (origines autorisées, séparées par des virgules)."""
import hmac
import os
from typing import Literal, Optional

import psycopg
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from limiter import Limiter

DATABASE_URL = os.environ.get("DATABASE_URL", "")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
ORIGINS = [o.strip() for o in os.environ.get("CORS_ALLOW_ORIGIN", "").split(",") if o.strip()]

post_limiter = Limiter(limit=30, window_s=60)    # 30 réponses par minute au total
auth_limiter = Limiter(limit=10, window_s=60)    # 10 tentatives de jeton par minute (anti force brute)

# Pas de documentation interactive en production : on n'expose que ce qui est nécessaire.
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type", "X-Admin-Token"], max_age=600)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    resp.headers["Cache-Control"] = "no-store"
    return resp


class AnswerIn(BaseModel):
    invitee: str = Field(default="", max_length=40)
    answer: Literal["yes", "no"]
    choice: Optional[str] = Field(default=None, max_length=60)
    message: Optional[str] = Field(default=None, max_length=500)


def _db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5)


@app.get("/health")
def health():
    """Santé : l'API répond ET la base est joignable (sinon 503 -> la plateforme refuse/annule le déploiement)."""
    try:
        with _db() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="base de données indisponible")
    return {"status": "ok"}


@app.post("/api/answers", status_code=201)
def create_answer(body: AnswerIn):
    if not post_limiter.allow():
        raise HTTPException(status_code=429, detail="Trop de réponses, réessayez dans une minute")
    with _db() as conn:
        conn.execute("INSERT INTO answers (invitee, answer, choice, message) VALUES (%s, %s, %s, %s)",
                     (body.invitee.strip(), body.answer, body.choice, body.message))
    return {"status": "saved"}


@app.get("/api/answers")
def list_answers(x_admin_token: Optional[str] = Header(default=None)):
    if not ADMIN_TOKEN:
        raise HTTPException(status_code=503, detail="accès administrateur non configuré")
    if not auth_limiter.allow():
        raise HTTPException(status_code=429, detail="Trop de tentatives, réessayez dans une minute")
    if not x_admin_token or not hmac.compare_digest(x_admin_token.encode(), ADMIN_TOKEN.encode()):
        raise HTTPException(status_code=401, detail="jeton invalide")
    with _db() as conn:
        rows = conn.execute("SELECT id, invitee, answer, choice, message, created_at FROM answers ORDER BY id DESC LIMIT 200").fetchall()
    for r in rows:
        r["created_at"] = r["created_at"].isoformat()
    return rows
