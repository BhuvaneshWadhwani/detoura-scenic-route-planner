import os

import psycopg
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

DATABASE_URL = os.environ["DATABASE_URL"]

app = FastAPI(title="Detoura API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    with psycopg.connect(DATABASE_URL) as conn:
        postgis = conn.execute("SELECT postgis_version()").fetchone()[0]
    return {"status": "ok", "postgis": postgis}
