import uuid

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest, HttpResponseForbidden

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

        # Retrieve and validate the submission token.
        token_value = request.POST.get("submission_token")

        try:
            submission_token = uuid.UUID(token_value)
        except (ValueError, TypeError, AttributeError):
            return HttpResponseBadRequest(
                "Invalid or missing submission token."
            )

        # Collect the selected answers.
        selected_answers = {
            str(question.id): request.POST.get(
                f"question_{question.id}"
            )
            for question in questions
        }

        # Create or retrieve the attempt using its unique token.
        with transaction.atomic():

            attempt, created = AssessmentAttempt.objects.get_or_create(
                submission_token=submission_token,
                defaults={
                    "child": child,
                    "story": story,
                }
            )

            # Make sure the token belongs to this child and story.
            if attempt.child_id != child.id or attempt.story_id != story.id:
                return HttpResponseForbidden(
                    "This submission token is not valid for this assessment."
                )

            # Only evaluate a newly created attempt.
            if created:
                attempt = evaluate_assessment(
                    attempt,
                    selected_answers
                )

            # Do not process an incomplete existing attempt again.
            elif attempt.completed_at is None:
                return HttpResponseBadRequest(
                    "This assessment submission is still processing."
                )

        # Redirect to the existing or newly created result.
        return redirect(
            "assessment_result",
            attempt_id=attempt.id
        )

    # Generate a new token for every fresh quiz session.
    submission_token = uuid.uuid4()

    # Display the quiz.
    return render(
        request,
        "assessment/assessment_quiz.html",
        {
            "child": child,
            "story": story,
            "questions": questions,
            "preferences": preferences,
            "submission_token": submission_token,
        }
    )


@login_required
def assessment_result(request, attempt_id):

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

    # Retrieve the assessment attempt belonging to this child.
    attempt = get_object_or_404(
        AssessmentAttempt,
        id=attempt_id,
        child=child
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
            "story": attempt.story,
            "preferences": preferences,
            "attempt": attempt,
            "feedback": feedback,
        }
    )
