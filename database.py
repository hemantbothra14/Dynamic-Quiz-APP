"""Small SQLite helpers for users, generated quizzes, and saved attempts."""
import os
import sqlite3
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "quiz.db")


@contextmanager
def get_db():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS quizzes (
                id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL CHECK(difficulty IN ('easy','medium','hard')),
                question_count INTEGER NOT NULL,
                time_per_question INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quiz_id TEXT NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
                position INTEGER NOT NULL,
                prompt TEXT NOT NULL,
                options_json TEXT NOT NULL,
                answer_index INTEGER NOT NULL CHECK(answer_index BETWEEN 0 AND 3),
                explanation TEXT NOT NULL,
                UNIQUE(quiz_id, position)
            );
            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                quiz_id TEXT NOT NULL REFERENCES quizzes(id),
                score INTEGER NOT NULL,
                correct_count INTEGER NOT NULL,
                total_questions INTEGER NOT NULL,
                answers_json TEXT NOT NULL,
                completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, quiz_id)
            );
        """)


def add_user(username, password_hash):
    with get_db() as db:
        cursor = db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                            (username, password_hash))
        return cursor.lastrowid


def find_user_by_username(username):
    with get_db() as db:
        return db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def find_user_by_id(user_id):
    with get_db() as db:
        return db.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()


def save_quiz(quiz_id, user_id, topic, difficulty, time_per_question, questions):
    import json
    with get_db() as db:
        db.execute("INSERT INTO quizzes (id,user_id,topic,difficulty,question_count,time_per_question) VALUES (?,?,?,?,?,?)",
                   (quiz_id, user_id, topic, difficulty, len(questions), time_per_question))
        db.executemany("INSERT INTO questions (quiz_id,position,prompt,options_json,answer_index,explanation) VALUES (?,?,?,?,?,?)",
                       [(quiz_id, i, q["question"], json.dumps(q["options"]), q["answer_index"], q["explanation"])
                        for i, q in enumerate(questions)])


def get_quiz(quiz_id, user_id):
    import json
    with get_db() as db:
        quiz = db.execute("SELECT * FROM quizzes WHERE id = ? AND user_id = ?", (quiz_id, user_id)).fetchone()
        if quiz is None:
            return None
        questions = db.execute("SELECT * FROM questions WHERE quiz_id = ? ORDER BY position", (quiz_id,)).fetchall()
    return {**dict(quiz), "questions": [
        {"question": q["prompt"], "options": json.loads(q["options_json"]),
         "answer_index": q["answer_index"], "explanation": q["explanation"]} for q in questions
    ]}


def save_attempt(user_id, quiz_id, score, correct_count, total_questions, answers):
    import json
    with get_db() as db:
        db.execute("INSERT INTO attempts (user_id,quiz_id,score,correct_count,total_questions,answers_json) VALUES (?,?,?,?,?,?)",
                   (user_id, quiz_id, score, correct_count, total_questions, json.dumps(answers)))


def user_stats(user_id):
    with get_db() as db:
        row = db.execute("SELECT COUNT(*) AS attempts, COALESCE(SUM(score),0) AS points, COALESCE(MAX(score),0) AS best FROM attempts WHERE user_id=?", (user_id,)).fetchone()
        return dict(row)


def recent_attempts(user_id, limit=5):
    with get_db() as db:
        return db.execute("SELECT q.topic,q.difficulty,a.score,a.correct_count,a.total_questions,a.completed_at FROM attempts a JOIN quizzes q ON q.id=a.quiz_id WHERE a.user_id=? ORDER BY a.id DESC LIMIT ?", (user_id, limit)).fetchall()


def leaderboard_rows():
    with get_db() as db:
        return db.execute("SELECT u.id,u.username,COALESCE(SUM(a.score),0) AS total_score,COUNT(a.id) AS quizzes,COALESCE(MAX(a.score),0) AS best_score FROM users u LEFT JOIN attempts a ON a.user_id=u.id GROUP BY u.id ORDER BY total_score DESC,best_score DESC,u.username COLLATE NOCASE").fetchall()


def quiz_attempted(user_id, quiz_id):
    with get_db() as db:
        return db.execute("SELECT 1 FROM attempts WHERE user_id=? AND quiz_id=?", (user_id, quiz_id)).fetchone() is not None
