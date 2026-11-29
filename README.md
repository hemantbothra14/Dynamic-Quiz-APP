# QuizForge — AI Academia Quiz

A beginner-friendly Flask and SQLite quiz game. Groq creates fresh questions, while Flask handles accounts, quiz scoring, saved history, and rankings.

## Project layout

```text
app.py                 Flask app and page routes
auth.py                Password hashing and JWT cookie helpers
database.py            SQLite schema and database queries
ai_engine.py           Groq question generation and response validation
quiz.py                Protected quiz API and backend scoring
templates/             Jinja pages
static/css/style.css   Shared responsive design
static/js/              Quiz creation and gameplay
quiz.db                 Created automatically on first run
.env                    Local secrets; never commit this file
```

## Run on Windows

Activate the existing virtual environment and install dependencies:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Add these settings to `.env` beside `app.py`:

```dotenv
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
JWT_SECRET=replace_with_a_long_random_secret
FLASK_SECRET_KEY=replace_with_another_long_random_secret
COOKIE_SECURE=false
FLASK_DEBUG=false
```

Use long random values for both secrets. Set `COOKIE_SECURE=true` when serving the site over HTTPS. The local development setting is `false` so cookies work on `http://127.0.0.1`.

Start the application:

```powershell
python app.py
```

Open http://127.0.0.1:5000. SQLite tables are initialized automatically when the app starts. The `quiz.db` file is created in the project directory and keeps accounts and quiz history between restarts.

## Scoring and security

Correct answers score 10 points on Easy, 20 on Medium, and 30 on Hard. Incorrect and unanswered questions score zero. The browser sends answer choices only; the server reads the saved answer key, calculates the score, and accepts each quiz attempt once. Login tokens are HS256 JWTs in HttpOnly, SameSite=Lax cookies. Passwords are stored as Werkzeug password hashes.

The original Groq API configuration and dynamic question generation are retained. The key is read only by Flask and is never sent to the browser.
