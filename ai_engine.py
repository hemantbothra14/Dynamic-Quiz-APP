"""Question generation using the project's existing Groq configuration."""
import json
import random
import uuid
from groq import Groq

ANGLES = ["real-world applications", "history and origins", "common misconceptions", "key terminology",
          "cause and effect", "comparisons", "practical scenarios", "lesser-known details"]


def generate_questions(api_key, model, topic, difficulty, count):
    client = Groq(api_key=api_key)
    angles = ", ".join(random.sample(ANGLES, 3))
    prompt = f'''Create exactly {count} unique multiple-choice questions about "{topic}".
Difficulty: {difficulty}. Session seed: {uuid.uuid4().hex[:8]}.
Focus on: {angles}. Each question needs exactly four concise options, one correct answer,
and a one-sentence explanation. Randomize correct answer positions.
Return only JSON: {{"questions":[{{"question":"...","options":["A","B","C","D"],"answer_index":0,"explanation":"..."}}]}}'''
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": "Return strict JSON quiz data only."},
                  {"role": "user", "content": prompt}],
        temperature=1.0,
        response_format={"type": "json_object"},
    )
    data = json.loads(response.choices[0].message.content)
    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list):
        raise ValueError("AI response did not contain a questions list")
    questions = []
    for q in raw_questions:
        if not isinstance(q, dict):
            continue
        opts = q.get("options")
        answer = q.get("answer_index")
        if (isinstance(q.get("question"), str) and q["question"].strip()
                and isinstance(opts, list) and len(opts) == 4
                and all(isinstance(option, str) and option.strip() for option in opts)
                and isinstance(answer, int) and not isinstance(answer, bool) and 0 <= answer < 4
                and isinstance(q.get("explanation"), str)):
            questions.append({"question": q["question"].strip(), "options": [o.strip() for o in opts],
                              "answer_index": answer, "explanation": q["explanation"].strip()})
        if len(questions) == count:
            break
    if len(questions) != count:
        raise ValueError(f"AI returned {len(questions)} valid questions; expected {count}")
    return questions
