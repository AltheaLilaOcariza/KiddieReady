import uuid

from django.db.models import Max, Count
from django import forms
from django.core.exceptions import ValidationError
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponseBadRequest, HttpResponseForbidden

from accounts.models import Child, ChildPreferences
from stories.models import Story
from reading.models import ReadingSession

from .models import (
    ComprehensionQuestion,
    AnswerChoice,
    AssessmentAttempt,
)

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

    # Retrieve the optional reading session ID.
    if request.method == "POST":
        reading_session_id = request.POST.get("reading_session_id")
    else:
        reading_session_id = request.GET.get("reading_session_id")

    reading_session = None

    # Validate the reading session if an ID was supplied.
    if reading_session_id:

        try:
            reading_session_id = int(reading_session_id)
        except (ValueError, TypeError):
            return HttpResponseBadRequest(
                "Invalid reading session ID."
            )

        reading_session = get_object_or_404(
            ReadingSession,
            id=reading_session_id,
            child=child,
            story=story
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
                    "reading_session": reading_session,
                }
            )

            # Make sure the token belongs to this child and story.
            if attempt.child_id != child.id or attempt.story_id != story.id:
                return HttpResponseForbidden(
                    "This submission token is not valid for this assessment."
                )

            # Make sure the token uses the same reading session.
            if attempt.reading_session_id != (
                reading_session.id if reading_session else None
            ):
                return HttpResponseForbidden(
                    "This submission token is not valid for this reading session."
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
            "reading_session": reading_session,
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


# ==========================================================
# NEW: ADMIN COMPREHENSION QUESTION MANAGEMENT
# ==========================================================
# Existing child assessment views above remain unchanged.


# Admin View 1: Display stories for comprehension management.
@staff_member_required
def admin_comprehension_list(request):

    stories = Story.objects.annotate(
        question_count=Count("comprehension_questions")
    ).order_by("title")

    context = {
        "stories": stories,
    }

    return render(
        request,
        "adminPanel/comprehension/story_list.html",
        context
    )


# Admin View 2: Display questions belonging to a selected story.
@staff_member_required
def admin_comprehension_story(request, story_id):

    story = get_object_or_404(
        Story,
        id=story_id
    )

    questions = ComprehensionQuestion.objects.filter(
        story=story
    ).prefetch_related(
        "choices"
    ).order_by(
        "question_number"
    )

    context = {
        "story": story,
        "questions": questions,
    }

    return render(
        request,
        "adminPanel/comprehension/question_list.html",
        context
    )


# Helper: Validate optional uploaded images.
def validate_uploaded_image(uploaded_file):

    if not uploaded_file:
        return None, None

    try:
        image = forms.ImageField().clean(uploaded_file)
        return image, None

    except ValidationError as error:
        return None, "; ".join(error.messages)


# Admin View 3: Add a comprehension question to a story.
@staff_member_required
def admin_comprehension_add(request, story_id):

    story = get_object_or_404(
        Story,
        id=story_id
    )

    if request.method == "POST":

        question_text = request.POST.get(
            "question_text", ""
        ).strip()

        choice_texts = request.POST.getlist("choice_text")
        correct_choice = request.POST.get("correct_choice")

        # Validate optional question image.
        question_image, image_error = validate_uploaded_image(
            request.FILES.get("question_image")
        )

        # Remove extra whitespace while preserving choice positions.
        choice_texts = [
            choice.strip() for choice in choice_texts
        ]

        # Collect valid answer choices and their images.
        valid_choices = []
        choice_image_error = None

        for index, choice_text in enumerate(choice_texts):

            if not choice_text:
                continue

            # Retrieve the image belonging to this exact choice.
            uploaded_image = request.FILES.get(
                f"choice_image_{index}"
            )

            choice_image, error = validate_uploaded_image(
                uploaded_image
            )

            if error:
                choice_image_error = error
                break

            valid_choices.append({
                "index": index,
                "text": choice_text,
                "image": choice_image,
            })

        valid_indexes = {
            str(choice["index"])
            for choice in valid_choices
        }

        # Validate the question and answer choices.
        if image_error:
            messages.error(request, image_error)

        elif choice_image_error:
            messages.error(request, choice_image_error)

        elif not question_text:
            messages.error(
                request,
                "Please enter a question."
            )

        elif len(valid_choices) < 2:
            messages.error(
                request,
                "Please provide at least two answer choices."
            )

        elif correct_choice not in valid_indexes:
            messages.error(
                request,
                "Please select one correct answer."
            )

        else:

            # Save the question and choices together.
            with transaction.atomic():

                last_question = ComprehensionQuestion.objects.filter(
                    story=story
                ).aggregate(
                    Max("question_number")
                )["question_number__max"]

                next_question_number = (
                    (last_question or 0) + 1
                )

                question = ComprehensionQuestion.objects.create(
                    story=story,
                    question_text=question_text,
                    question_number=next_question_number,
                    question_image=question_image
                )

                for choice in valid_choices:

                    AnswerChoice.objects.create(
                        question=question,
                        choice_text=choice["text"],
                        choice_image=choice["image"],
                        is_correct=(
                            str(choice["index"]) == correct_choice
                        )
                    )

            messages.success(
                request,
                "Comprehension question added successfully!"
            )

            return redirect(
                "admin_comprehension_story",
                story_id=story.id
            )

    return render(
        request,
        "adminPanel/comprehension/question_form.html",
        {
            "story": story,
            "page_title": "Add Comprehension Question",
        }
    )


# Admin View 4: Edit an existing comprehension question.
@staff_member_required
def admin_comprehension_edit(request, question_id):

    question = get_object_or_404(
        ComprehensionQuestion.objects.select_related("story"),
        id=question_id
    )

    choices = question.choices.all().order_by("id")

    # Protect historical assessment records from being changed.
    if question.student_answers.exists():

        messages.error(
            request,
            "This question cannot be edited because students "
            "have already answered it. Historical assessment "
            "records must be preserved."
        )

        return redirect(
            "admin_comprehension_story",
            story_id=question.story_id
        )

    if request.method == "POST":

        question_text = request.POST.get(
            "question_text", ""
        ).strip()

        choice_ids = request.POST.getlist("choice_id")
        choice_texts = request.POST.getlist("choice_text")

        correct_choice = request.POST.get("correct_choice")

        remove_question_image = (
            "remove_question_image" in request.POST
        )

        remove_choice_images = set(
            request.POST.getlist("remove_choice_image")
        )

        # Validate the optional question image.
        question_image, image_error = validate_uploaded_image(
            request.FILES.get("question_image")
        )

        valid_choices = []
        choice_image_error = None

        for index, choice_text in enumerate(choice_texts):

            choice_text = choice_text.strip()

            if choice_text:

                choice_id = (
                    choice_ids[index]
                    if index < len(choice_ids)
                    else ""
                )

                # Retrieve the image belonging to this exact choice.
                uploaded_image = request.FILES.get(
                    f"choice_image_{index}"
                )

                choice_image, error = validate_uploaded_image(
                    uploaded_image
                )

                if error:
                    choice_image_error = error
                    break

                valid_choices.append({
                    "id": choice_id,
                    "text": choice_text,
                    "index": index,
                    "image": choice_image,
                    "remove_image": str(index) in remove_choice_images,
                })

        valid_ids = {
            str(choice["index"])
            for choice in valid_choices
        }

        if image_error:
            messages.error(request, image_error)

        elif choice_image_error:
            messages.error(request, choice_image_error)

        elif not question_text:
            messages.error(
                request,
                "Please enter a question."
            )

        elif len(valid_choices) < 2:
            messages.error(
                request,
                "Please provide at least two answer choices."
            )

        elif correct_choice not in valid_ids:
            messages.error(
                request,
                "Please select one correct answer."
            )

        else:

            existing_choices = {
                str(choice.id): choice
                for choice in choices
            }

            submitted_ids = [
                choice["id"]
                for choice in valid_choices
                if choice["id"]
            ]

            if any(
                choice_id not in existing_choices
                for choice_id in submitted_ids
            ):
                messages.error(
                    request,
                    "Invalid answer choice submitted."
                )

            elif len(submitted_ids) != len(set(submitted_ids)):
                messages.error(
                    request,
                    "Duplicate answer choices detected."
                )

            else:

                with transaction.atomic():

                    # Update question text.
                    question.question_text = question_text

                    # Replace or remove question image.
                    if question_image:
                        question.question_image = question_image

                    elif remove_question_image:
                        question.question_image = None

                    question.save(
                        update_fields=[
                            "question_text",
                            "question_image"
                        ]
                    )

                    retained_ids = []

                    for choice in valid_choices:

                        if choice["id"]:

                            answer_choice = existing_choices[
                                choice["id"]
                            ]

                            answer_choice.choice_text = choice["text"]

                            answer_choice.is_correct = (
                                str(choice["index"]) == correct_choice
                            )

                            # Replace or remove existing choice image.
                            if choice["image"]:
                                answer_choice.choice_image = choice["image"]

                            elif choice["remove_image"]:
                                answer_choice.choice_image = None

                            answer_choice.save(
                                update_fields=[
                                    "choice_text",
                                    "is_correct",
                                    "choice_image"
                                ]
                            )

                            retained_ids.append(answer_choice.id)

                        else:

                            # Create an additional answer choice.
                            answer_choice = AnswerChoice.objects.create(
                                question=question,
                                choice_text=choice["text"],
                                choice_image=choice["image"],
                                is_correct=(
                                    str(choice["index"]) == correct_choice
                                )
                            )

                            retained_ids.append(answer_choice.id)

                    # Preserve choices referenced by historical answers.
                    unused_choices = question.choices.exclude(
                        id__in=retained_ids
                    )

                    for unused_choice in unused_choices:

                        if unused_choice.selected_answers.exists():
                            continue

                        unused_choice.delete()

                messages.success(
                    request,
                    "Comprehension question updated successfully!"
                )

                return redirect(
                    "admin_comprehension_story",
                    story_id=question.story_id
                )

    return render(
        request,
        "adminPanel/comprehension/question_form.html",
        {
            "story": question.story,
            "question": question,
            "choices": choices,
            "page_title": "Edit Comprehension Question",
        }
    )


# Admin View 5: Delete a comprehension question.
@staff_member_required
def admin_comprehension_delete(request, question_id):

    question = get_object_or_404(
        ComprehensionQuestion.objects.select_related("story"),
        id=question_id
    )

    if request.method == "POST":

        # Protect historical assessment records.
        if question.student_answers.exists():

            messages.error(
                request,
                "This question cannot be deleted because students "
                "have already answered it."
            )

        else:

            story_id = question.story_id

            question.delete()

            messages.success(
                request,
                "Comprehension question deleted successfully!"
            )

            return redirect(
                "admin_comprehension_story",
                story_id=story_id
            )

    return render(
        request,
        "adminPanel/comprehension/question_delete.html",
        {
            "question": question,
            "story": question.story,
        }
    )
