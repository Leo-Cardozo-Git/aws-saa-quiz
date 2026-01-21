from flask import Flask, render_template, request, redirect, session
import sqlite3
import time

app = Flask(__name__)
app.secret_key = "aws-saa-secret"
DB = "database.db"


def get_db():
    return sqlite3.connect(DB)


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT,
        option_a TEXT,
        option_b TEXT,
        option_c TEXT,
        option_d TEXT,
        correct TEXT,
        explanation TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        score INTEGER,
        total INTEGER,
        percentage REAL,
        time_spent TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


# ================== SIMULADO ==================

@app.route("/start")
def start():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id FROM questions ORDER BY RANDOM() LIMIT 70")
    questions = [q[0] for q in c.fetchall()]
    conn.close()

    session["questions"] = questions
    session["current"] = 0
    session["answers"] = {}
    session["start_time"] = time.time()

    return redirect("/quiz")


@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    if "questions" not in session:
        return redirect("/")

    if request.method == "POST":
        qid = session["questions"][session["current"]]
        session["answers"][str(qid)] = request.form.get("answer")
        session["current"] += 1

        if session["current"] >= len(session["questions"]):
            return redirect("/result")

    qid = session["questions"][session["current"]]

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM questions WHERE id=?", (qid,))
    q = c.fetchone()
    conn.close()

    progress = int((session["current"] / len(session["questions"])) * 100)

    return render_template(
        "quiz.html",
        q=q,
        current=session["current"] + 1,
        total=len(session["questions"]),
        progress=progress
    )


@app.route("/result")
def result():
    conn = get_db()
    c = conn.cursor()

    score = 0
    results = []

    for qid, user_answer in session["answers"].items():
        c.execute(
            "SELECT question, correct, explanation FROM questions WHERE id=?",
            (qid,)
        )
        q = c.fetchone()

        correct = q[1]
        is_correct = user_answer == correct
        if is_correct:
            score += 1

        results.append({
            "question": q[0],
            "correct": correct,
            "user": user_answer,
            "explanation": q[2],
            "status": is_correct
        })

    elapsed = int(time.time() - session["start_time"])
    minutes = elapsed // 60
    seconds = elapsed % 60
    time_spent = f"{minutes:02d}:{seconds:02d}"

    percentage = round((score / len(results)) * 100, 2)

    c.execute("""
        INSERT INTO history (score, total, percentage, time_spent)
        VALUES (?, ?, ?, ?)
    """, (score, len(results), percentage, time_spent))

    conn.commit()
    conn.close()

    return render_template(
        "result.html",
        score=score,
        total=len(results),
        percentage=percentage,
        time_spent=time_spent,
        results=results
    )


# ================== ADMIN ==================

@app.route("/admin")
def admin():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id, question FROM questions")
    questions = c.fetchall()
    conn.close()
    return render_template("admin.html", questions=questions)


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        data = request.form
        conn = get_db()
        c = conn.cursor()
        c.execute("""
            INSERT INTO questions
            (question, option_a, option_b, option_c, option_d, correct, explanation)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            data["question"], data["a"], data["b"],
            data["c"], data["d"], data["correct"], data["explanation"]
        ))
        conn.commit()
        conn.close()
        return redirect("/admin")

    return render_template("add.html")


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    conn = get_db()
    c = conn.cursor()

    if request.method == "POST":
        data = request.form
        c.execute("""
            UPDATE questions SET
            question=?, option_a=?, option_b=?, option_c=?, option_d=?,
            correct=?, explanation=?
            WHERE id=?
        """, (
            data["question"], data["a"], data["b"],
            data["c"], data["d"], data["correct"],
            data["explanation"], id
        ))
        conn.commit()
        conn.close()
        return redirect("/admin")

    c.execute("SELECT * FROM questions WHERE id=?", (id,))
    q = c.fetchone()
    conn.close()
    return render_template("edit.html", q=q)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)