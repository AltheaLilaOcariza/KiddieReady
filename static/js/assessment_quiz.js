document.addEventListener("DOMContentLoaded", function () {

    const questions = document.querySelectorAll(".quiz-card");

    const previousButton = document.getElementById("previous-button");
    const nextButton = document.getElementById("next-button");
    const submitButton = document.getElementById("submit-button");

    const questionCounter = document.getElementById("question-counter");
    const progressFill = document.getElementById("progress-fill");

    const validationMessage = document.getElementById("validation-message");
    const assessmentForm = document.getElementById("assessment-form");

    // Stop if there are no quiz questions or no quiz form.
    if (!questions.length || !assessmentForm) {
        return;
    }

    let currentQuestion = 0;

    const totalQuestions = questions.length;


    // Check whether the current question has an answer.
    function hasSelectedAnswer() {

        const selectedAnswer = questions[currentQuestion]
            .querySelector('input[type="radio"]:checked');

        return selectedAnswer !== null;

    }


    // Display a question and update the progress.
    function showQuestion(index) {

        questions.forEach(function (question, questionIndex) {

            question.classList.toggle(
                "active",
                questionIndex === index
            );

        });

        currentQuestion = index;

        // Update question counter.
        questionCounter.textContent =
            `Question ${currentQuestion + 1} of ${totalQuestions}`;

        // Update progress bar.
        const progress =
            ((currentQuestion + 1) / totalQuestions) * 100;

        progressFill.style.width = progress + "%";

        // Update Previous button.
        previousButton.disabled = currentQuestion === 0;

        // Show Next or Submit button.
        const isLastQuestion = currentQuestion === totalQuestions - 1;

        nextButton.hidden = isLastQuestion;
        submitButton.hidden = !isLastQuestion;

        // Hide validation message.
        validationMessage.hidden = true;

    }


    // Go to the previous question.
    previousButton.addEventListener("click", function () {

        if (currentQuestion > 0) {
            showQuestion(currentQuestion - 1);
        }

    });


    // Go to the next question after answer validation.
    nextButton.addEventListener("click", function () {

        if (!hasSelectedAnswer()) {

            validationMessage.hidden = false;

            return;

        }

        if (currentQuestion < totalQuestions - 1) {
            showQuestion(currentQuestion + 1);
        }

    });


    // Hide validation message when an answer is selected.
    assessmentForm.addEventListener("change", function (event) {

        if (event.target.matches('input[type="radio"]')) {
            validationMessage.hidden = true;
        }

    });


    // Validate and submit the assessment.
    assessmentForm.addEventListener("submit", function (event) {

        if (!hasSelectedAnswer()) {

            event.preventDefault();

            validationMessage.hidden = false;

            return;

        }

        // Prevent repeated submissions while processing.
        submitButton.disabled = true;
        submitButton.textContent = "Submitting...";

    });


    // Initialize the quiz.
    showQuestion(0);

    // Restore the quiz button if the browser returns to this page.
    window.addEventListener("pageshow", function () {

        submitButton.disabled = false;
        submitButton.textContent = "Submit Assessment";

    });

});


