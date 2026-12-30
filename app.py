from flask import Flask, request, jsonify, redirect
import sqlite3
import secrets
from urllib.parse import urlparse

app = Flask(__name__, static_folder="static")

DATABASE = "urls.db"


# Database connection
def get_db():
    return sqlite3.connect(DATABASE)


# Create database table
def create_table():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            short_code TEXT UNIQUE,
            original_url TEXT
        )
    """)

    conn.commit()
    conn.close()


# Home page
@app.route("/")
def home():
    return app.send_static_file("Shortener.html")


# Create Short URL
@app.route("/api/shorten", methods=["POST"])
def shorten_url():

    data = request.get_json(silent=True) or {}
    long_url = data.get("url", "").strip()

    parsed_url = urlparse(long_url)

    if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
        return jsonify({
            "error": "Please enter a valid HTTP or HTTPS URL"
        }), 400

    conn = get_db()

    # Generate unique short code
    while True:
        short_code = secrets.token_urlsafe(5)

        existing = conn.execute(
            "SELECT id FROM urls WHERE short_code = ?",
            (short_code,)
        ).fetchone()

        if not existing:
            break

    conn.execute(
        "INSERT INTO urls (short_code, original_url) VALUES (?, ?)",
        (short_code, long_url)
    )

    conn.commit()
    conn.close()

    short_url = request.host_url + short_code

    return jsonify({
        "original_url": long_url,
        "short_url": short_url,
        "short_code": short_code
    })


# Redirect to original URL
@app.route("/<short_code>")
def redirect_url(short_code):

    conn = get_db()

    result = conn.execute(
        "SELECT original_url FROM urls WHERE short_code = ?",
        (short_code,)
    ).fetchone()

    conn.close()

    if result:
        return redirect(result[0])

    return jsonify({
        "error": "Short URL not found"
    }), 404


if __name__ == "__main__":
    create_table()
    app.run(debug=True)