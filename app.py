from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import random

app = Flask(__name__)
DB_NAME = "database.db"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            correct TEXT
        )
    """)
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/add", methods=["GET", "POST"])
def add_question():
    if request.method == "POST":
        data = request.form
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("""
            INSERT INTO questions 
            (question, option_a, option_b, option_c, option_d, correct)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data["question"],
            data["a"],
            data["b"],
            data["c"],
            data["d"],
            data["correct"]
        ))
        conn.commit()
        conn.close()
        return redirect("/")

    return render_template("add.html")


@app.route("/quiz")
def quiz():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM questions ORDER BY RANDOM() LIMIT 5")
    questions = c.fetchall()
    conn.close()
    return render_template("quiz.html", questions=questions)


@app.route("/result", methods=["POST"])
def result():
    score = 0
    total = len(request.form) - 1

    for key, value in request.form.items():
        if key.startswith("q_"):
            correct = request.form.get(f"c_{key}")
            if value == correct:
                score += 1

    return render_template("result.html", score=score, total=total)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)

