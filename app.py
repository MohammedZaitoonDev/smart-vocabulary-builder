import os
import json
from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import apology, login_required

# Configure application
app = Flask(__name__)

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///project.db")


@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
@login_required
def index():
    """Show the main page"""
    try:
        row = db.execute("SELECT level FROM user WHERE id = ?", session["user_id"])
        if len(row) == 0:
            session.clear()
            return redirect("/login")
        row2 = db.execute("SELECT COUNT(*) FROM faults WHERE user_id = ?", session["user_id"])
    except:
        return apology("Database Error", 500)

    level = row[0]['level']
    faults = row2[0]['COUNT(*)']
    return render_template("index.html", level=level, faults=faults)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")
    else:
        name = request.form.get("user_name")
        password = request.form.get("password")
        confirmation = request.form.get("password_confirm")

        if not name:
            return apology("Must enter a name", 400)
        elif not password:
            return apology("Must enter a password", 400)
        elif not confirmation:
            return apology("Must enter a confirmation", 400)
        elif password != confirmation:
            return apology("Passwords do not match", 400)

        try:
            rows = db.execute("SELECT * FROM user WHERE user_name = ?", name)
            if len(rows) > 0:
                return apology("Username already taken", 400)
        except:
            return apology("Database Error", 500)

        hash = generate_password_hash(password)
        user_id = db.execute("INSERT INTO user (user_name, hash) VALUES (?, ?)", name, hash)
        session["user_id"] = user_id

        return redirect("/")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    else:
        name = request.form.get("user_name")
        password = request.form.get("password")

        if not name:
            return apology("Must enter a name", 403)
        elif not password:
            return apology("Must enter a password", 403)

        try:
            user = db.execute("SELECT * FROM user WHERE user_name = ?", name)
        except:
            return apology("Database Error", 500)

        if len(user) != 1 or not check_password_hash(user[0]["hash"], password):
            return apology("Invalid username and/or password", 403)

        session["user_id"] = user[0]["id"]
        return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/learn", methods=["GET", "POST"])
@login_required
def learn():
    number_of_words = 5
    try:
        row = db.execute("SELECT level FROM user WHERE id = ?", session["user_id"])
        level = row[0]['level']
        words = db.execute("SELECT * FROM word LIMIT ? OFFSET ?", number_of_words, level)
    except:
        return apology("Database Error", 500)

    if request.method == "GET":
        return render_template("learn.html", words=words)
    else:
        if request.form.get("finish_flag"):
            try:
                db.execute("UPDATE user SET level = level + ? WHERE id = ?",
                           number_of_words, session["user_id"])
            except:
                return apology("Database Error", 500)

            wrongList = request.form.get("wrong_words_data")
            if wrongList:
                mistakes = json.loads(wrongList)
                for key, value in mistakes.items():
                    index = int(key)
                    if index >= 0 and index < len(words):
                        word_id = words[index]["id"]
                        user_id = session["user_id"]

                        try:
                            existing = db.execute(
                                "SELECT * FROM faults WHERE user_id = ? AND word_id = ?", user_id, word_id)
                        except:
                            return apology("Database Error", 500)

                        if len(existing) > 0:
                            try:
                                db.execute(
                                    "UPDATE faults SET mistake_count = mistake_count + ? WHERE user_id = ? AND word_id = ?", value, user_id, word_id)
                            except:
                                return apology("Database Error", 500)
                        else:
                            try:
                                db.execute(
                                    "INSERT INTO faults(user_id, word_id, mistake_count) VALUES (?, ?, ?)", user_id, word_id, value)
                            except:
                                return apology("Database Error", 500)
            return redirect("/")
        else:
            return render_template("quiz.html", url="/learn", words=words, numberOfQ=number_of_words, finalMessage="Click Finish To Level Up")


@app.route("/revise", methods=["GET", "POST"])
@login_required
def revise():
    try:
        row = db.execute("SELECT level FROM user WHERE id = ?", session["user_id"])
        level = row[0]['level']
        words = db.execute("SELECT * FROM word LIMIT ?", level)
    except:
        return apology("Database Error", 500)
    quiz_limit = level if level < 10 else 10

    if request.method == "GET":
        return render_template("quiz.html", url="/revise", words=words, numberOfQ=quiz_limit, finalMessage="Practice Makes Perfect")
    else:
        wrongList = request.form.get("wrong_words_data")
        corrected_words_ids = set()
        current_quiz_words = words[:quiz_limit]
        all_quiz_ids = {row["id"] for row in current_quiz_words}

        if wrongList:
            mistakes = json.loads(wrongList)
            faults_ids = set()
            for key, value in mistakes.items():
                index = int(key)
                if index >= 0 and index < len(words):
                    word_id = words[index]["id"]
                    user_id = session["user_id"]
                    faults_ids.add(word_id)
                    try:
                        existing = db.execute(
                            "SELECT * FROM faults WHERE user_id = ? AND word_id = ?", user_id, word_id)
                    except:
                        return apology("Database Error", 500)

                    if len(existing) > 0:
                        try:
                            db.execute(
                                "UPDATE faults SET mistake_count = mistake_count + ? WHERE user_id = ? AND word_id = ?", value, user_id, word_id)
                        except:
                            return apology("Database Error", 500)
                    else:
                        try:
                            db.execute(
                                "INSERT INTO faults(user_id, word_id, mistake_count) VALUES (?, ?, ?)", user_id, word_id, value)
                        except:
                            return apology("Database Error", 500)

            corrected_words_ids = all_quiz_ids - faults_ids
        else:
            corrected_words_ids = all_quiz_ids
        for i in corrected_words_ids:
            try:
                db.execute("DELETE FROM faults WHERE word_id = ? AND user_id = ?",
                           i, session["user_id"])
            except:
                pass
    return redirect("/")


@app.route("/faults", methods=["GET", "POST"])
@login_required
def faults():
    MAX_QUESTIONS = 10
    try:
        words = db.execute("""
    SELECT word.id, word.word, word.definition, faults.mistake_count
    FROM word
    JOIN faults ON word.id = faults.word_id
    WHERE faults.user_id = ?
    order by mistake_count DESC
    LIMIT ?
""", session["user_id"], MAX_QUESTIONS)
    except:
        return apology("Database Error", 500)

    quiz_limit = min(len(words), MAX_QUESTIONS)
    if request.method == "GET":
        return render_template("quiz.html", url="/faults", words=words, numberOfQ=quiz_limit, finalMessage="Practice Makes Perfect")
    else:
        wrongList = request.form.get("wrong_words_data")
        corrected_words_ids = set()
        current_quiz_words = words[:quiz_limit]
        all_quiz_ids = {row["id"] for row in current_quiz_words}
        if wrongList:
            mistakes = json.loads(wrongList)
            faults_ids = set()
            for key in mistakes:
                index = int(key)
                if index >= 0 and index < len(words):
                    faults_ids.add(words[index]["id"])
            corrected_words_ids = all_quiz_ids - faults_ids
        else:
            corrected_words_ids = all_quiz_ids

        for i in corrected_words_ids:
            try:
                db.execute("DELETE FROM faults WHERE word_id = ? AND user_id = ?",
                           i, session["user_id"])
            except:
                return apology("Database Error", 500)
    return redirect("/")
