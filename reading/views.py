import json
import re

from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Avg, Count
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.utils import timezone
from django.db import transaction

from accounts.models import Child
from stories.models import Story, StoryPage
from .models import ReadingSession, ReadingAttempt, ReadingWordRecord


@login_required
@require_POST
def start_reading_session(request, story_id):

    # Get the currently selected child.
    selected_child_id = request.session.get("selected_child_id")

    # Make sure the child belongs to the logged-in parent.
    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Only published stories can be read.
    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

    # Create a new reading session.
    session = ReadingSession.objects.create(
        child=child,
        story=story
    )

    return JsonResponse({
        "success": True,
        "session_id": session.id,
        "child": child.name,
        "story": story.title,
        "message": "Reading session started successfully."
    })


@login_required
@require_POST
def save_reading_attempt(request, story_id):

    # Get the currently selected child.
    selected_child_id = request.session.get("selected_child_id")

    # Make sure the child belongs to the logged-in parent.
    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Only published stories can be read.
    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

    # Read the submitted reading data.
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid reading data."
        }, status=400)

    if not isinstance(data, dict):
        return JsonResponse({
            "success": False,
            "message": "Invalid reading data."
        }, status=400)

    session_id = data.get("session_id")
    page_id = data.get("page_id")
    expected_text = data.get("expected_text", "")
    recognized_text = data.get("recognized_text", "")
    accuracy = data.get("accuracy")
    word_records = data.get("word_records", [])

    # Validate the submitted text.
    if (
        not isinstance(expected_text, str)
        or not isinstance(recognized_text, str)
    ):
        return JsonResponse({
            "success": False,
            "message": "Reading text must be valid text."
        }, status=400)

    # Validate the accuracy value.
    if (
        isinstance(accuracy, bool)
        or not isinstance(accuracy, int)
        or not 0 <= accuracy <= 100
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid reading accuracy."
        }, status=400)

    # Validate the word records list.
    if not isinstance(word_records, list):
        return JsonResponse({
            "success": False,
            "message": "Invalid word records."
        }, status=400)

    # Validate every word record before saving anything.
    for record in word_records:

        if not isinstance(record, dict):
            return JsonResponse({
                "success": False,
                "message": "Invalid word record."
            }, status=400)

        word = record.get("word", "")
        was_difficult = record.get("was_difficult", False)
        received_assistance = record.get("received_assistance", False)
        self_corrected = record.get("self_corrected", False)
        attempt_count = record.get("attempt_count", 1)

        if (
            not isinstance(word, str)
            or not word.strip()
            or len(word.strip()) > 100
        ):
            return JsonResponse({
                "success": False,
                "message": "Invalid word."
            }, status=400)

        if (
            type(was_difficult) is not bool
            or type(received_assistance) is not bool
            or type(self_corrected) is not bool
        ):
            return JsonResponse({
                "success": False,
                "message": "Invalid word record details."
            }, status=400)

        if (
            isinstance(attempt_count, bool)
            or not isinstance(attempt_count, int)
            or attempt_count < 1
        ):
            return JsonResponse({
                "success": False,
                "message": "Invalid word attempt count."
            }, status=400)

    # Make sure the session belongs to the selected child and story.
    reading_session = get_object_or_404(
        ReadingSession,
        id=session_id,
        child=child,
        story=story,
        is_completed=False
    )

    # Make sure the page belongs to this story.
    page = None

    if page_id is not None:
        page = get_object_or_404(
            StoryPage,
            id=page_id,
            story=story
        )

    # Count the words on both texts.
    expected_word_count = len(expected_text.split())
    recognized_word_count = len(recognized_text.split())

    # Save the attempt and its word records together.
    with transaction.atomic():

        attempt = ReadingAttempt.objects.create(
            session=reading_session,
            page=page,
            expected_text=expected_text,
            recognized_text=recognized_text,
            expected_word_count=expected_word_count,
            recognized_word_count=recognized_word_count,
            accuracy=accuracy,
            completed_at=timezone.now()
        )

        # Save individual word records.
        for record in word_records:

            ReadingWordRecord.objects.create(
                attempt=attempt,
                word=record["word"].strip(),
                was_difficult=record.get("was_difficult", False),
                received_assistance=record.get(
                    "received_assistance",
                    False
                ),
                self_corrected=record.get(
                    "self_corrected",
                    False
                ),
                attempt_count=record.get("attempt_count", 1)
            )

    return JsonResponse({
        "success": True,
        "attempt_id": attempt.id,
        "accuracy": attempt.accuracy,
        "word_records_saved": len(word_records),
        "message": "Reading attempt saved successfully."
    })


@login_required
@require_POST
def save_reading_assistance(request, story_id):

    # Get the currently selected child.
    selected_child_id = request.session.get("selected_child_id")

    # Make sure the child belongs to the logged-in parent.
    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Make sure the story is published.
    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

    # Read the assistance data.
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid assistance data."
        }, status=400)

    if not isinstance(data, dict):
        return JsonResponse({
            "success": False,
            "message": "Invalid assistance data."
        }, status=400)

    attempt_id = data.get("attempt_id")
    submitted_word = data.get("word")

    # Validate the attempt ID.
    if (
        isinstance(attempt_id, bool)
        or not isinstance(attempt_id, int)
        or attempt_id < 1
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid reading attempt."
        }, status=400)

    # Validate the submitted word.
    if (
        not isinstance(submitted_word, str)
        or not submitted_word.strip()
        or len(submitted_word.strip()) > 100
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid word."
        }, status=400)

    # Remove punctuation around the submitted word.
    word = re.sub(
        r"^[^\w'-]+|[^\w'-]+$",
        "",
        submitted_word.strip()
    )

    if not word:
        return JsonResponse({
            "success": False,
            "message": "Invalid word."
        }, status=400)

    # Make sure the attempt belongs to the selected child and story.
    attempt = get_object_or_404(
        ReadingAttempt,
        id=attempt_id,
        session__child=child,
        session__story=story
    )

    # Make sure the requested word belongs to this sentence.
    expected_words = {
        re.sub(r"[^\w'-]", "", item.lower())
        for item in attempt.expected_text.split()
    }

    if word.lower() not in expected_words:
        return JsonResponse({
            "success": False,
            "message": "This word does not belong to the reading sentence."
        }, status=400)

    # Save the assistance record.
    with transaction.atomic():

        word_record = ReadingWordRecord.objects.filter(
            attempt=attempt,
            word__iexact=word
        ).first()

        if word_record:

            # Keep the existing record without increasing attempt_count.
            word_record.was_difficult = True
            word_record.received_assistance = True

            word_record.save(update_fields=[
                "was_difficult",
                "received_assistance"
            ])

        else:

            word_record = ReadingWordRecord.objects.create(
                attempt=attempt,
                word=word,
                was_difficult=True,
                received_assistance=True,
                self_corrected=False,
                attempt_count=1
            )

    return JsonResponse({
        "success": True,
        "word_record_id": word_record.id,
        "word": word_record.word,
        "attempt_count": word_record.attempt_count,
        "message": "Reading assistance saved successfully."
    })


@login_required
@require_POST
def complete_reading_session(request, story_id):

    # Get the currently selected child.
    selected_child_id = request.session.get("selected_child_id")

    # Make sure the child belongs to the logged-in parent.
    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Only published stories can be completed.
    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

    # Read the completion data.
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid completion data."
        }, status=400)

    if not isinstance(data, dict):
        return JsonResponse({
            "success": False,
            "message": "Invalid completion data."
        }, status=400)

    session_id = data.get("session_id")
    page_id = data.get("page_id")

    # Validate the session ID.
    if (
        isinstance(session_id, bool)
        or not isinstance(session_id, int)
        or session_id < 1
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid reading session."
        }, status=400)

    # Validate the page ID.
    if (
        isinstance(page_id, bool)
        or not isinstance(page_id, int)
        or page_id < 1
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid final page."
        }, status=400)

    with transaction.atomic():

        # Lock the session while checking and updating it.
        reading_session = get_object_or_404(
            ReadingSession.objects.select_for_update(),
            id=session_id,
            child=child,
            story=story
        )

        # Find the actual final page of this story.
        final_page = story.pages.order_by("-page_number").first()

        if final_page is None:
            return JsonResponse({
                "success": False,
                "message": "This story does not have any pages."
            }, status=400)

        # Verify that the submitted page is genuinely the final page.
        if page_id != final_page.id:
            return JsonResponse({
                "success": False,
                "message": "The reading session cannot be completed yet."
            }, status=400)

        # Make sure a completed reading attempt exists for the final page.
        final_page_attempt_exists = ReadingAttempt.objects.filter(
            session=reading_session,
            page=final_page,
            completed_at__isnull=False
        ).exists()

        if not final_page_attempt_exists:
            return JsonResponse({
                "success": False,
                "message": "Please complete a reading attempt on the final page first."
            }, status=400)

        # Mark the session as completed only once.
        if not reading_session.is_completed:

            reading_session.is_completed = True
            reading_session.completed_at = timezone.now()

            reading_session.save(update_fields=[
                "is_completed",
                "completed_at"
            ])

    return JsonResponse({
        "success": True,
        "session_id": reading_session.id,
        "is_completed": True,
        "message": "Reading session completed successfully."
    })


# =========================================
# READING REPORT
# =========================================

@login_required
def reading_report(request):

    # Require Parent PIN verification before showing the report.
    if not request.session.get("parent_mode_unlocked"):
        return redirect("/accounts/parent-access/?next=reading_report")

    # Get the currently selected child.
    selected_child_id = request.session.get("selected_child_id")

    # Make sure the child belongs to the logged-in parent.
    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Retrieve this child's reading sessions.
    reading_sessions = ReadingSession.objects.filter(
        child=child
    ).select_related(
        "story"
    ).order_by("-started_at")

    # Retrieve this child's reading attempts.
    reading_attempts = ReadingAttempt.objects.filter(
        session__child=child
    )

    # Calculate average reading accuracy.
    average_accuracy = reading_attempts.filter(
        accuracy__isnull=False
    ).aggregate(
        average=Avg("accuracy")
    )["average"]

    average_accuracy = (
        round(average_accuracy)
        if average_accuracy is not None
        else 0
    )

    # Count completed reading sessions.
    completed_sessions = reading_sessions.filter(
        is_completed=True
    ).count()

    # Count total reading sessions.
    total_sessions = reading_sessions.count()

    # Retrieve this child's word records.
    word_records = ReadingWordRecord.objects.filter(
        attempt__session__child=child
    )

    # Count distinct difficult words.
    difficult_words = word_records.filter(
        was_difficult=True
    ).values("word").distinct().count()

    # Count distinct words that received assistance.
    assisted_words = word_records.filter(
        received_assistance=True
    ).values("word").distinct().count()

    # Get the most recent reading accuracy records.
    accuracy_history = reading_attempts.filter(
        accuracy__isnull=False
    ).select_related(
        "session__story"
    ).order_by("-completed_at")[:10]

    # Prepare the report page context.
    context = {
        "child": child,
        "reading_sessions": reading_sessions,
        "average_accuracy": average_accuracy,
        "completed_sessions": completed_sessions,
        "total_sessions": total_sessions,
        "difficult_words": difficult_words,
        "assisted_words": assisted_words,
        "accuracy_history": accuracy_history,
    }

    return render(
        request,
        "reading/reading_report.html",
        context
    )
