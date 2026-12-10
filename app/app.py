import os
from flask import Flask, render_template, request, redirect, url_for
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)


def get_db_connection():
    """Create and return a MySQL database connection using environment variables."""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "appuser"),
        password=os.getenv("DB_PASSWORD", "apppassword"),
        database=os.getenv("DB_NAME", "notesdb"),
    )


def init_db():
    """Create the notes table if it does not already exist."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                content VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


@app.route("/", methods=["GET"])
def index():
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, content, created_at FROM notes ORDER BY id DESC")
        notes = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()
    return render_template("index.html", notes=notes)


@app.route("/add", methods=["POST"])
def add_note():
    content = (request.form.get("content") or "").strip()
    if content:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO notes (content) VALUES (%s)", (content,))
            conn.commit()
        finally:
            cursor.close()
            conn.close()
    return redirect(url_for("index"))


@app.route("/health", methods=["GET"])
def health():
    try:
        conn = get_db_connection()
        conn.close()
        return {"status": "ok"}, 200
    except Error as exc:
        return {"status": "error", "detail": str(exc)}, 500


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
