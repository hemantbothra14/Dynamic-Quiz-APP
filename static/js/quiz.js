const game = document.getElementById("game");
const quiz = JSON.parse(game.dataset.quiz);
let currentQuestion = 0;
const selectedAnswers = Array(quiz.questions.length).fill(null);
let timerId;
let secondsLeft = quiz.time_per_question;
let submitting = false;
let timeExpired = false;

const questionText = document.getElementById("question-text");
const optionList = document.getElementById("options");
const feedback = document.getElementById("feedback");
const nextButton = document.getElementById("next-button");

function drawQuestion() {
  clearInterval(timerId);
  const question = quiz.questions[currentQuestion];
  questionText.textContent = question.question;
  document.getElementById("question-progress").textContent = `Question ${currentQuestion + 1} of ${quiz.questions.length}`;
  document.getElementById("question-progress-fill").style.width = `${((currentQuestion + 1) / quiz.questions.length) * 100}%`;
  document.getElementById("previous-button").disabled = currentQuestion === 0;
  document.getElementById("previous-button").classList.toggle("invisible", currentQuestion === 0);
  nextButton.textContent = currentQuestion === quiz.questions.length - 1 ? "Finish round →" : "Next →";
  nextButton.disabled = selectedAnswers[currentQuestion] === null;
  feedback.classList.add("hidden");
  document.getElementById("selection-hint").textContent = selectedAnswers[currentQuestion] === null ? "Choose one answer" : "Answer saved";
  optionList.replaceChildren();
  timeExpired = false;
  question.options.forEach((option, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `answer-option${selectedAnswers[currentQuestion] === index ? " chosen" : ""}`;
    button.innerHTML = `<span class="option-letter">${String.fromCharCode(65 + index)}</span><span></span>`;
    button.querySelector("span:last-child").textContent = option;
    button.setAttribute("aria-pressed", selectedAnswers[currentQuestion] === index ? "true" : "false");
    button.addEventListener("click", () => {
      if (timeExpired) return;
      selectedAnswers[currentQuestion] = index;
      [...optionList.children].forEach((item) => { item.classList.remove("chosen"); item.setAttribute("aria-pressed", "false"); });
      button.classList.add("chosen"); button.setAttribute("aria-pressed", "true");
      nextButton.disabled = false;
      document.getElementById("selection-hint").textContent = "Answer saved";
    });
    optionList.append(button);
  });
  secondsLeft = quiz.time_per_question;
  updateTimer();
  timerId = setInterval(() => {
    secondsLeft -= 1;
    updateTimer();
    if (secondsLeft <= 0) {
      clearInterval(timerId);
      timeExpired = true;
      selectedAnswers[currentQuestion] = null;
      [...optionList.children].forEach((button) => { button.disabled = true; });
      nextButton.disabled = false;
      document.getElementById("selection-hint").textContent = "Time is up for this question";
    }
  }, 1000);
}

function updateTimer() {
  const timer = document.getElementById("timer");
  timer.textContent = secondsLeft;
  timer.classList.toggle("low", secondsLeft <= 5);
}

document.getElementById("previous-button").addEventListener("click", () => {
  if (currentQuestion > 0) { currentQuestion -= 1; drawQuestion(); }
});

nextButton.addEventListener("click", async () => {
  if (currentQuestion < quiz.questions.length - 1) {
    currentQuestion += 1;
    drawQuestion();
    return;
  }
  if (submitting) return;
  submitting = true;
  clearInterval(timerId);
  document.getElementById("question-area").classList.add("hidden");
  document.getElementById("game-loading").classList.remove("hidden");
  try {
    const response = await fetch(`/api/quiz/${encodeURIComponent(quiz.quiz_id)}/submit`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers: selectedAnswers }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not save your result.");
    showResult(result);
  } catch (error) {
    document.getElementById("game-loading").classList.add("hidden");
    document.getElementById("question-area").classList.remove("hidden");
    document.getElementById("game-error").textContent = error.message;
    submitting = false;
  }
});

function showResult(result) {
  document.getElementById("game-loading").classList.add("hidden");
  document.getElementById("question-area").classList.add("hidden");
  document.getElementById("game-error").textContent = "";
  document.getElementById("result-area").classList.remove("hidden");
  document.getElementById("result-score").textContent = result.score;
  document.getElementById("result-caption").textContent = `${result.topic} · ${result.difficulty[0].toUpperCase()}${result.difficulty.slice(1)} round`;
  document.getElementById("result-stats").innerHTML = `<div><strong>${result.correct}</strong><span>Correct</span></div><div><strong>${result.incorrect}</strong><span>Incorrect</span></div><div><strong>${result.accuracy}%</strong><span>Accuracy</span></div><div><strong>${result.maximum_score}</strong><span>Max points</span></div>`;
  const review = document.getElementById("answer-review");
  result.details.forEach((item, index) => {
    const row = document.createElement("article");
    row.className = `review-item ${item.correct ? "review-correct" : "review-wrong"}`;
    const heading = document.createElement("h3"); heading.textContent = `${index + 1}. ${item.question}`;
    const answer = document.createElement("p");
    answer.textContent = item.choice === null ? `No answer · Correct answer: ${item.options[item.correct_index]}` : item.correct ? `Correct · ${item.points} points` : `Your answer: ${item.options[item.choice]} · Correct answer: ${item.options[item.correct_index]}`;
    const explanation = document.createElement("p"); explanation.className = "review-explanation"; explanation.textContent = item.explanation;
    row.append(heading, answer, explanation); review.append(row);
  });
  const retry = document.getElementById("retry-button");
  retry.href = `/create?topic=${encodeURIComponent(result.topic)}&difficulty=${encodeURIComponent(result.difficulty)}&count=${result.total_questions}`;
}

drawQuestion();
