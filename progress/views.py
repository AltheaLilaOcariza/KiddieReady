from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count
from django.shortcuts import render, redirect
from django.utils import timezone

from accounts.models import Child
from reading.models import (
    ReadingSession,
    ReadingAttempt,
    ReadingWordRecord,
)
from assessment.models import AssessmentAttempt
from stories.models import Story


@login_required
def parent_dashboard(request):

    # Require Parent Mode PIN verification.
    if not request.session.get("parent_mode_unlocked"):
        return redirect("/accounts/parent-access/?next=parent_dashboard")

    # Retrieve only active children belonging to this parent.
    children = Child.objects.filter(
        parent=request.user,
        is_archived=False
    ).order_by("created_at")

    child_ids = list(
        children.values_list("id", flat=True)
    )

    # Validate dropdown selections against this parent's active children.
    def get_child_filter(parameter_name):
        selected_id = request.GET.get(parameter_name, "").strip()

        if not selected_id:
            return None

        try:
            selected_id = int(selected_id)
        except (ValueError, TypeError):
            return None

        if selected_id in child_ids:
            return selected_id

        return None

    # Five independent dropdown selections.
    history_child_filter = get_child_filter("history_child")
    accuracy_child_filter = get_child_filter("accuracy_child")
    comprehension_child_filter = get_child_filter("comprehension_child")
    difficult_child_filter = get_child_filter("difficult_child")
    assistance_child_filter = get_child_filter("assistance_child")

    # --------------------------------------------------
    # BASE DATA: COMBINED RECORDS FOR THIS PARENT
    # --------------------------------------------------

    reading_sessions = ReadingSession.objects.filter(
        child__in=child_ids
    ).select_related(
        "child",
        "story"
    ).order_by("-started_at")

    reading_attempts = ReadingAttempt.objects.filter(
        session__child__in=child_ids
    ).select_related(
        "session__child",
        "session__story"
    )

    comprehension_results = AssessmentAttempt.objects.filter(
        child__in=child_ids,
        completed_at__isnull=False
    ).select_related(
        "child",
        "story"
    ).order_by("-completed_at")

    word_records = ReadingWordRecord.objects.filter(
        attempt__session__child__in=child_ids
    ).select_related(
        "attempt__session__child",
        "attempt__session__story"
    )

    # --------------------------------------------------
    # OVERALL STATISTICS: ALWAYS COMBINED
    # --------------------------------------------------

    total_children = len(child_ids)

    total_sessions = reading_sessions.count()

    completed_sessions = reading_sessions.filter(
        is_completed=True
    ).count()

    total_comprehension_results = comprehension_results.count()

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

    # --------------------------------------------------
    # 1. RECENT READING HISTORY
    # --------------------------------------------------

    history_sessions = reading_sessions

    if history_child_filter is not None:
        history_sessions = history_sessions.filter(
            child_id=history_child_filter
        )

    recent_sessions = history_sessions[:10]

    # --------------------------------------------------
    # 2. READING ACCURACY TRENDS
    # --------------------------------------------------

    accuracy_attempts = reading_attempts.filter(
        accuracy__isnull=False
    )

    if accuracy_child_filter is not None:
        accuracy_attempts = accuracy_attempts.filter(
            session__child_id=accuracy_child_filter
        )

    accuracy_history = accuracy_attempts.order_by(
        "-completed_at",
        "-started_at"
    )[:20]

    accuracy_chart_data = list(
        accuracy_history.values(
            "accuracy",
            "completed_at",
            "started_at",
            "session__child__name",
        )
    )

    # --------------------------------------------------
    # 3. COMPREHENSION RESULTS
    # --------------------------------------------------

    filtered_comprehension_results = comprehension_results

    if comprehension_child_filter is not None:
        filtered_comprehension_results = (
            filtered_comprehension_results.filter(
                child_id=comprehension_child_filter
            )
        )

    recent_comprehension_results = (
        filtered_comprehension_results[:10]
    )

    # --------------------------------------------------
    # 4. FREQUENTLY DIFFICULT WORDS
    # --------------------------------------------------

    difficult_word_records = word_records.filter(
        was_difficult=True
    )

    if difficult_child_filter is not None:
        difficult_word_records = difficult_word_records.filter(
            attempt__session__child_id=difficult_child_filter
        )

    difficult_words = difficult_word_records.values(
        "word"
    ).annotate(
        occurrences=Count("id")
    ).order_by(
        "-occurrences",
        "word"
    )[:10]

    # --------------------------------------------------
    # 5. WORDS RECEIVING ASSISTANCE
    # --------------------------------------------------

    assisted_word_records = word_records.filter(
        received_assistance=True
    )

    if assistance_child_filter is not None:
        assisted_word_records = assisted_word_records.filter(
            attempt__session__child_id=assistance_child_filter
        )

    assisted_words = assisted_word_records.values(
        "word"
    ).annotate(
        occurrences=Count("id")
    ).order_by(
        "-occurrences",
        "word"
    )[:10]

    # Self-correction count follows the assistance dropdown.
    self_corrected_words = assisted_word_records.filter(
        self_corrected=True
    ).count()

    # --------------------------------------------------
    # INDIVIDUAL CHILD PROGRESS
    # Remains unchanged and separate from dropdown filters.
    # --------------------------------------------------

    child_progress = []

    level_difficulty_mapping = {
        "Level 1": "beginner",
        "Level 2": "intermediate",
        "Level 3": "advanced",
    }

    for child in children:

        child_sessions = reading_sessions.filter(
            child=child
        )

        child_attempts = reading_attempts.filter(
            session__child=child
        )

        child_average_accuracy = child_attempts.filter(
            accuracy__isnull=False
        ).aggregate(
            average=Avg("accuracy")
        )["average"]

        child_average_accuracy = (
            round(child_average_accuracy)
            if child_average_accuracy is not None
            else 0
        )

        child_completed_sessions = child_sessions.filter(
            is_completed=True
        ).count()

        child_total_sessions = child_sessions.count()

        child_comprehension_count = comprehension_results.filter(
            child=child
        ).count()

        child_difficult_words = word_records.filter(
            attempt__session__child=child,
            was_difficult=True
        ).values(
            "word"
        ).distinct().count()

        child_assisted_words = word_records.filter(
            attempt__session__child=child,
            received_assistance=True
        ).values(
            "word"
        ).distinct().count()

        child_progress.append({
            "child": child,
            "total_sessions": child_total_sessions,
            "completed_sessions": child_completed_sessions,
            "average_accuracy": child_average_accuracy,
            "comprehension_count": child_comprehension_count,
            "difficult_words": child_difficult_words,
            "assisted_words": child_assisted_words,
        })

    # --------------------------------------------------
    # STORY RECOMMENDATIONS
    # Remains personalized for each child.
    # --------------------------------------------------

    published_stories = Story.objects.filter(
        is_published=True
    )

    recommendations = []

    for child in children:

        completed_story_ids = ReadingSession.objects.filter(
            child=child,
            is_completed=True
        ).values_list(
            "story_id",
            flat=True
        )

        recommended_stories = published_stories.filter(
            difficulty=level_difficulty_mapping.get(
                child.level,
                "beginner"
            )
        ).exclude(
            id__in=completed_story_ids
        ).order_by(
            "-created_at"
        )[:3]

        recommendations.append({
            "child": child,
            "stories": recommended_stories,
        })

    # --------------------------------------------------
    # TEMPLATE CONTEXT
    # --------------------------------------------------

    context = {
        "children": children,
        "child_progress": child_progress,

        # Combined overview statistics.
        "total_children": total_children,
        "total_sessions": total_sessions,
        "completed_sessions": completed_sessions,
        "average_accuracy": average_accuracy,
        "total_comprehension_results": total_comprehension_results,

        # Section-specific filtered records.
        "recent_sessions": recent_sessions,
        "accuracy_history": accuracy_history,
        "accuracy_chart_data": accuracy_chart_data,
        "comprehension_results": recent_comprehension_results,
        "difficult_words": difficult_words,
        "assisted_words": assisted_words,
        "self_corrected_words": self_corrected_words,

        # Current dropdown selections.
        "history_child_filter": history_child_filter,
        "accuracy_child_filter": accuracy_child_filter,
        "comprehension_child_filter": comprehension_child_filter,
        "difficult_child_filter": difficult_child_filter,
        "assistance_child_filter": assistance_child_filter,

        "recommendations": recommendations,

        "generated_at": timezone.now(),
    }

    return render(
        request,
        "parents/dashboard.html",
        context
    )
