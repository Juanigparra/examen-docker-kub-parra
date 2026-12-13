import os
import psycopg
from flask import Flask, jsonify, request

app = Flask(__name__)
VERSION = os.getenv("APP_VERSION", "1.0.0")


def read_password():
    """Lee la password desde un archivo (Docker/K8s secret) o, como fallback, desde env."""
    path = os.getenv("DB_PASSWORD_FILE")
    if path and os.path.exists(path):
        with open(path) as f:
            return f.read().strip()
    return os.getenv("DB_PASSWORD", "")


def get_conn():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "db"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "appdb"),
        user=os.getenv("DB_USER", "appuser"),
        password=read_password(),
        connect_timeout=3,
    )


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/version")
def version():
    return jsonify(version=VERSION)


@app.get("/api/notes")
def list_notes():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, text, created_at FROM notes ORDER BY id DESC LIMIT 50")
        rows = [{"id": r[0], "text": r[1], "created_at": r[2].isoformat()} for r in cur.fetchall()]
    return jsonify(rows)


@app.post("/api/notes")
def create_note():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()[:200]
    if not text:
        return jsonify(error="text requerido"), 400
    with get_conn() as conn, conn.cursor() as cur:
        # Query parametrizada: evita SQL injection
        cur.execute("INSERT INTO notes (text) VALUES (%s) RETURNING id", (text,))
        new_id = cur.fetchone()[0]
    return jsonify(id=new_id, text=text), 201


if __name__ == "__main__":
    # Solo para desarrollo local. En el container se usa gunicorn.
    app.run(host="0.0.0.0", port=8000)
