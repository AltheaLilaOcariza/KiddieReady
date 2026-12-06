import json
import re
from difflib import SequenceMatcher

from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Avg, Count
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.utils import timezone
from django.db import transaction

from accounts.models import Child
from assessment.models import AssessmentAttempt
from stories.models import Story, StoryPage
from .models import (
    ReadingSession,
    ReadingAttempt,
    ReadingWordRecord,
    ReadingErrorRecord,
    UncertainRecognitionRecord,
)


@login_required
@require_POST
def start_reading_session(request, story_id):

    selected_child_id = request.session.get("selected_child_id")

    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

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

    selected_child_id = request.session.get("selected_child_id")

    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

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
    duration_seconds = data.get("duration_seconds", 0)
    uncertain_recognitions = data.get(
        "uncertain_recognitions",
        []
    )

    # Validate the reading duration.
    if (
        isinstance(duration_seconds, bool)
        or not isinstance(duration_seconds, int)
        or duration_seconds < 0
        or duration_seconds > 86400
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid reading duration."
        }, status=400)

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

    # Validate uncertain recognition records.
    if not isinstance(uncertain_recognitions, list):
        return JsonResponse({
            "success": False,
            "message": "Invalid uncertain recognition records."
        }, status=400)

    for recognition in uncertain_recognitions:

        if not isinstance(recognition, dict):
            return JsonResponse({
                "success": False,
                "message": "Invalid uncertain recognition record."
            }, status=400)

        recognized_text_value = recognition.get(
            "recognized_text",
            ""
        )

        confidence = recognition.get("confidence")

        if (
            not isinstance(recognized_text_value, str)
            or len(recognized_text_value) > 1000
        ):
            return JsonResponse({
                "success": False,
                "message": "Invalid recognized text."
            }, status=400)

        if confidence is not None:
            if (
                isinstance(confidence, bool)
                or not isinstance(confidence, (int, float))
                or not 0 <= confidence <= 1
            ):
                return JsonResponse({
                    "success": False,
                    "message": "Invalid recognition confidence."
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

    # Prepare word alignment for possible reading mismatches.
    expected_words = expected_text.split()
    recognized_words = recognized_text.split()

    def normalize_word(word):
        return re.sub(
            r"[^\w'-]",
            "",
            word.lower()
        )

    normalized_expected = [
        normalize_word(word)
        for word in expected_words
    ]

    normalized_recognized = [
        normalize_word(word)
        for word in recognized_words
    ]

    matcher = SequenceMatcher(
        None,
        normalized_expected,
        normalized_recognized,
        autojunk=False
    )

    possible_errors = []

    for operation, i1, i2, j1, j2 in matcher.get_opcodes():

        if operation == "replace":

            expected_part = expected_words[i1:i2]
            recognized_part = recognized_words[j1:j2]

            for index, expected_word in enumerate(expected_part):

                recognized_word = (
                    recognized_part[index]
                    if index < len(recognized_part)
                    else ""
                )

                possible_errors.append({
                    "expected_word": expected_word,
                    "recognized_word": recognized_word,
                    "error_type": "possible_mismatch"
                })

        elif operation == "delete":

            for expected_word in expected_words[i1:i2]:

                possible_errors.append({
                    "expected_word": expected_word,
                    "recognized_word": "",
                    "error_type": "possible_mismatch"
                })

    # Save the attempt and all its records together.
    with transaction.atomic():

        attempt = ReadingAttempt.objects.create(
            session=reading_session,
            page=page,
            expected_text=expected_text,
            recognized_text=recognized_text,
            expected_word_count=expected_word_count,
            recognized_word_count=recognized_word_count,
            accuracy=accuracy,
            duration_seconds=duration_seconds,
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

        # Save possible reading mismatches.
        for error in possible_errors:

            ReadingErrorRecord.objects.create(
                attempt=attempt,
                expected_word=error["expected_word"],
                recognized_word=error["recognized_word"],
                error_type=error["error_type"]
            )

        # Save uncertain recognition events supplied by speech recognition.
        for recognition in uncertain_recognitions:

            confidence = recognition.get("confidence")

            # Only record low-confidence results.
            # The threshold is a technical indicator, not a judgment
            # of the child's actual reading ability.
            if confidence is not None and confidence >= 0.60:
                continue

            UncertainRecognitionRecord.objects.create(
                attempt=attempt,
                recognized_text=recognition.get(
                    "recognized_text",
                    ""
                ),
                confidence=confidence
            )

    return JsonResponse({
        "success": True,
        "attempt_id": attempt.id,
        "accuracy": attempt.accuracy,
        "word_records_saved": len(word_records),
        "reading_errors_saved": len(possible_errors),
        "uncertain_recognitions_saved": (
            UncertainRecognitionRecord.objects.filter(
                attempt=attempt
            ).count()
        ),
        "message": "Reading attempt saved successfully."
    })


@login_required
@require_POST
def save_reading_assistance(request, story_id):

    selected_child_id = request.session.get("selected_child_id")

    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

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

    if (
        isinstance(attempt_id, bool)
        or not isinstance(attempt_id, int)
        or attempt_id < 1
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid reading attempt."
        }, status=400)

    if (
        not isinstance(submitted_word, str)
        or not submitted_word.strip()
        or len(submitted_word.strip()) > 100
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid word."
        }, status=400)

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

    attempt = get_object_or_404(
        ReadingAttempt,
        id=attempt_id,
        session__child=child,
        session__story=story
    )

    expected_words = {
        re.sub(r"[^\w'-]", "", item.lower())
        for item in attempt.expected_text.split()
    }

    if word.lower() not in expected_words:
        return JsonResponse({
            "success": False,
            "message": "This word does not belong to the reading sentence."
        }, status=400)

    with transaction.atomic():

        word_record = ReadingWordRecord.objects.filter(
            attempt=attempt,
            word__iexact=word
        ).first()

        if word_record:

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

    selected_child_id = request.session.get("selected_child_id")

    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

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

    if (
        isinstance(session_id, bool)
        or not isinstance(session_id, int)
        or session_id < 1
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid reading session."
        }, status=400)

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

        reading_session = get_object_or_404(
            ReadingSession.objects.select_for_update(),
            id=session_id,
            child=child,
            story=story
        )

        final_page = story.pages.order_by("-page_number").first()

        if final_page is None:
            return JsonResponse({
                "success": False,
                "message": "This story does not have any pages."
            }, status=400)

        if page_id != final_page.id:
            return JsonResponse({
                "success": False,
                "message": "The reading session cannot be completed yet."
            }, status=400)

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

    if not request.session.get("parent_mode_unlocked"):
        return redirect("/accounts/parent-access/?next=reading_report")

    selected_child_id = request.session.get("selected_child_id")

    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    reading_sessions = ReadingSession.objects.filter(
        child=child
    ).select_related(
        "story"
    ).order_by("-started_at")

    comprehension_results = AssessmentAttempt.objects.filter(
        child=child,
        completed_at__isnull=False
    ).select_related(
        "story",
        "reading_session"
    ).order_by("-completed_at")

    reading_attempts = ReadingAttempt.objects.filter(
        session__child=child
    )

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

    completed_sessions = reading_sessions.filter(
        is_completed=True
    ).count()

    total_sessions = reading_sessions.count()

    word_records = ReadingWordRecord.objects.filter(
        attempt__session__child=child
    )

    difficult_words = word_records.filter(
        was_difficult=True
    ).values("word").distinct().count()

    assisted_words = word_records.filter(
        received_assistance=True
    ).values("word").distinct().count()

    accuracy_history = reading_attempts.filter(
        accuracy__isnull=False
    ).select_related(
        "session__story"
    ).order_by("-completed_at")[:10]

    context = {
        "child": child,
        "reading_sessions": reading_sessions,
        "comprehension_results": comprehension_results,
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
