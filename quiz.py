"""Quiz API routes: generation, question display, and trusted server grading."""
import uuid
from flask import Blueprint, current_app, jsonify, request
import database
from auth import current_user, login_required
from ai_engine import generate_questions

quiz_api = Blueprint("quiz_api", __name__, url_prefix="/api")
DIFFICULTY = {"easy": {"time": 30, "points": 10}, "medium": {"time": 20, "points": 20}, "hard": {"time": 15, "points": 30}}


def json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@quiz_api.post("/quiz")
@login_required
def create_quiz():
    data = json_body()
    topic = data.get("topic")
    difficulty = data.get("difficulty")
    try:
        count = int(data.get("count", 5))
    except (TypeError, ValueError):
        return jsonify(error="Question count must be a number."), 400
    if not isinstance(topic, str) or not topic.strip() or len(topic.strip()) > 80:
        return jsonify(error="Enter a topic between 1 and 80 characters."), 400
    if not isinstance(difficulty, str) or difficulty not in DIFFICULTY:
        return jsonify(error="Choose easy, medium, or hard."), 400
    if count < 3 or count > 15:
        return jsonify(error="Choose between 3 and 15 questions."), 400
    topic = topic.strip()
    try:
        questions = generate_questions(current_app.config["GROQ_API_KEY"], current_app.config["GROQ_MODEL"], topic, difficulty, count)
        quiz_id = uuid.uuid4().hex
        time_limit = DIFFICULTY[difficulty]["time"]
        database.save_quiz(quiz_id, current_user()["id"], topic, difficulty, time_limit, questions)
    except Exception as error:
        current_app.logger.exception("Question generation failed")
        return jsonify(error="Could not generate the quiz. Check the AI service configuration and try again."), 502
    return jsonify(quiz_id=quiz_id, topic=topic, difficulty=difficulty,
                   time_per_question=time_limit,
                   questions=[{"question": q["question"], "options": q["options"]} for q in questions])


@quiz_api.post("/quiz/<quiz_id>/submit")
@login_required
def submit_quiz(quiz_id):
    data = json_body()
    quiz = database.get_quiz(quiz_id, current_user()["id"])
    if quiz is None:
        return jsonify(error="Quiz not found."), 404
    if database.quiz_attempted(current_user()["id"], quiz_id):
        return jsonify(error="This quiz has already been submitted."), 409
    answers = data.get("answers")
    if not isinstance(answers, list) or len(answers) != quiz["question_count"]:
        return jsonify(error="Submit one answer for every question."), 400
    score = correct_count = 0
    details = []
    points_per_answer = DIFFICULTY[quiz["difficulty"]]["points"]
    for index, (choice, question) in enumerate(zip(answers, quiz["questions"])):
        if choice is not None and (not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice < 4):
            return jsonify(error="An answer selection is invalid."), 400
        correct = choice == question["answer_index"]
        points = points_per_answer if correct else 0
        score += points
        correct_count += int(correct)
        details.append({"question": question["question"], "options": question["options"],
                        "choice": choice, "correct_index": question["answer_index"],
                        "correct": correct, "points": points, "explanation": question["explanation"]})
    try:
        database.save_attempt(current_user()["id"], quiz_id, score, correct_count, len(answers), answers)
    except Exception:
        return jsonify(error="This quiz has already been submitted."), 409
    total = len(answers)
    maximum = total * points_per_answer
    return jsonify(topic=quiz["topic"], difficulty=quiz["difficulty"], total_questions=total,
                   correct=correct_count, incorrect=total-correct_count, score=score,
                   maximum_score=maximum, accuracy=round(correct_count / total * 100),
                   details=details)
