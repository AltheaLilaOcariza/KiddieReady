from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required

from accounts.models import Child, ChildPreferences
from stories.models import Story

from .models import ComprehensionQuestion, AssessmentAttempt
from .services import evaluate_assessment, get_assessment_feedback


@login_required
def assessment_quiz(request, story_id):

    # Get the currently selected child.
    selected_child_id = request.session.get("selected_child_id")

    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Get the child's saved preferences.
    preferences, created = ChildPreferences.objects.get_or_create(
        child=child
    )

    # Only published stories can have assessments accessed.
    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

    # Retrieve the questions and their answer choices.
    questions = ComprehensionQuestion.objects.filter(
        story=story
    ).prefetch_related("choices")

    # Process submitted answers.
    if request.method == "POST" and questions.exists():

        # Collect the selected answers.
        selected_answers = {
            str(question.id): request.POST.get(
                f"question_{question.id}"
            )
            for question in questions
        }

        # Create a new assessment attempt.
        attempt = AssessmentAttempt.objects.create(
            child=child,
            story=story
        )

        # Check answers and calculate the score.
        attempt = evaluate_assessment(
            attempt,
            selected_answers
        )

        # Generate encouraging feedback.
        feedback = get_assessment_feedback(
            attempt.score,
            attempt.total_questions
        )

        # Display the assessment result.
        return render(
            request,
            "assessment/assessment_result.html",
            {
                "child": child,
                "story": story,
                "preferences": preferences,
                "attempt": attempt,
                "feedback": feedback,
            }
        )

    # Display the quiz.
    return render(
        request,
        "assessment/assessment_quiz.html",
        {
            "child": child,
            "story": story,
            "questions": questions,
            "preferences": preferences,
        }
    )
