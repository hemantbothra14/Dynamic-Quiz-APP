const form = document.getElementById("create-form");
const difficultyButtons = [...document.querySelectorAll(".difficulty-card")];
let selectedDifficulty = document.querySelector(".difficulty-card.selected")?.dataset.value || "easy";

difficultyButtons.forEach((button) => button.addEventListener("click", () => {
  difficultyButtons.forEach((item) => item.classList.remove("selected"));
  button.classList.add("selected");
  selectedDifficulty = button.dataset.value;
}));

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.getElementById("create-error");
  const loading = document.getElementById("create-loading");
  const submitButton = document.getElementById("create-button");
  error.textContent = "";
  loading.classList.remove("hidden");
  submitButton.disabled = true;
  try {
    const response = await fetch("/api/quiz", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic: document.getElementById("topic").value,
        difficulty: selectedDifficulty, count: Number(document.getElementById("count").value) }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not create the quiz.");
    window.location.assign(`/play/${encodeURIComponent(result.quiz_id)}`);
  } catch (errorValue) {
    error.textContent = errorValue.message || "The quiz could not be generated. Try again.";
    loading.classList.add("hidden");
    submitButton.disabled = false;
  }
});
