"""Flask application and page routes for the AI quiz game."""
import os
import re
import secrets
from dotenv import load_dotenv
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
import database
from auth import (clear_auth_cookie, current_user, hash_password, login_required,
                  set_auth_cookie, verify_password)
from quiz import quiz_api

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32),
    JWT_SECRET=os.getenv("JWT_SECRET") or secrets.token_hex(32),
    COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
    GROQ_API_KEY=os.getenv("GROQ_API_KEY", ""),
    GROQ_MODEL=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
)
app.register_blueprint(quiz_api)
database.init_db()


@app.context_processor
def template_user():
    return {"current_user": current_user()}


@app.get("/")
def index():
    return redirect(url_for("dashboard")) if current_user() else render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,24}", username):
            flash("Username must be 3–24 letters, numbers, or underscores.", "error")
        elif len(password) < 8 or len(password) > 128:
            flash("Password must be between 8 and 128 characters.", "error")
        elif database.find_user_by_username(username):
            flash("That username is already taken.", "error")
        else:
            try:
                user_id = database.add_user(username, hash_password(password))
                response = redirect(url_for("dashboard"))
                return set_auth_cookie(response, user_id)
            except Exception:
                flash("Could not create your account. Please try another username.", "error")
    return render_template("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = database.find_user_by_username(username)
        if not user or not verify_password(user["password_hash"], password):
            flash("Username or password is incorrect.", "error")
        else:
            return set_auth_cookie(redirect(url_for("dashboard")), user["id"])
    return render_template("auth.html", mode="login")


@app.post("/logout")
def logout():
    return clear_auth_cookie(redirect(url_for("index")))


@app.get("/dashboard")
@login_required
def dashboard():
    user = current_user()
    return render_template("dashboard.html", stats=database.user_stats(user["id"]),
                           recent=database.recent_attempts(user["id"]))


@app.get("/create")
@login_required
def create_page():
    return render_template("create_quiz.html", retry=request.args)


@app.get("/play/<quiz_id>")
@login_required
def play_page(quiz_id):
    quiz = database.get_quiz(quiz_id, current_user()["id"])
    if not quiz:
        flash("Quiz not found.", "error")
        return redirect(url_for("create_page"))
    if database.quiz_attempted(current_user()["id"], quiz_id):
        flash("That quiz has already been submitted.", "error")
        return redirect(url_for("dashboard"))
    public_quiz = {"quiz_id": quiz_id, "topic": quiz["topic"], "difficulty": quiz["difficulty"],
                   "time_per_question": quiz["time_per_question"],
                   "questions": [{"question": q["question"], "options": q["options"]} for q in quiz["questions"]]}
    return render_template("quiz.html", quiz=public_quiz)


@app.get("/leaderboard")
@login_required
def leaderboard():
    rows = database.leaderboard_rows()
    user_id = current_user()["id"]
    rank = next((i for i, row in enumerate(rows, 1) if row["id"] == user_id), None)
    return render_template("leaderboard.html", rows=rows, my_rank=rank)


@app.get("/api/me")
@login_required
def api_me():
    return jsonify(username=current_user()["username"])


if __name__ == "__main__":
    database.init_db()
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
