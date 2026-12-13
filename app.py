"""Cola local de soporte con prioridad que aumenta con la espera."""
import secrets
import sqlite3
import time
from pathlib import Path

from flask import Flask, abort, g, redirect, render_template, request, session


def create_app(path=None, now=time.time):
    app = Flask(__name__)
    app.secret_key = secrets.token_bytes(32)
    app.config["MAX_CONTENT_LENGTH"] = 16384
    database = Path(path or Path(app.instance_path) / "queue.db")
    database.parent.mkdir(exist_ok=True, parents=True)

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(database)
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close(_error):
        if connection := g.pop("db", None):
            connection.close()

    with app.app_context(), db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ticket (
                id INTEGER PRIMARY KEY, summary TEXT NOT NULL,
                priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 3),
                opened INTEGER NOT NULL, closed INTEGER
            )
        """)

    @app.before_request
    def csrf():
        token = session.setdefault("token", secrets.token_hex(24))
        if request.method == "POST" and request.form.get("token") != token:
            abort(403)

    @app.get("/")
    def queue():
        current = int(now())
        tickets = db().execute("""
            SELECT *, (? - opened) / 3600 AS hours
            FROM ticket WHERE closed IS NULL
            ORDER BY priority * 4 + ((? - opened) / 3600) DESC, opened, id
        """, (current, current)).fetchall()
        recent = db().execute("""
            SELECT *, (closed - opened) / 60 AS minutes
            FROM ticket WHERE closed IS NOT NULL ORDER BY closed DESC, id DESC LIMIT 5
        """).fetchall()
        return render_template("queue.html", tickets=tickets, recent=recent)

    @app.post("/tickets")
    def add():
        summary = request.form.get("summary", "").strip()
        priority = request.form.get("priority")
        if not 1 <= len(summary) <= 120 or priority not in ("1", "2", "3"):
            abort(400)
        with db() as conn:
            conn.execute("INSERT INTO ticket(summary, priority, opened) VALUES (?, ?, ?)",
                         (summary, int(priority), int(now())))
        return redirect("/", 303)

    @app.post("/tickets/<int:ticket>/resolve")
    def resolve(ticket):
        with db() as conn:
            changed = conn.execute("UPDATE ticket SET closed=? WHERE id=? AND closed IS NULL",
                                   (int(now()), ticket))
            if not changed.rowcount:
                abort(409)
        return redirect("/", 303)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5055)
