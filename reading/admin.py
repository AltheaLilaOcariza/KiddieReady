from django.contrib import admin
from .models import ReadingSession, ReadingAttempt, ReadingWordRecord


@admin.register(ReadingSession)
class ReadingSessionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'child',
        'story',
        'started_at',
        'completed_at',
        'is_completed',
    )

    list_filter = (
        'is_completed',
        'started_at',
    )

    search_fields = (
        'child__name',
        'story__title',
    )

    readonly_fields = (
        'started_at',
    )


@admin.register(ReadingAttempt)
class ReadingAttemptAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'session',
        'page',
        'expected_word_count',
        'recognized_word_count',
        'accuracy',
        'started_at',
        'completed_at',
    )

    list_filter = (
        'started_at',
    )

    search_fields = (
        'session__child__name',
        'session__story__title',
        'expected_text',
        'recognized_text',
    )

    readonly_fields = (
        'started_at',
    )


@admin.register(ReadingWordRecord)
class ReadingWordRecordAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'attempt',
        'word',
        'was_difficult',
        'received_assistance',
        'self_corrected',
        'attempt_count',
        'created_at',
    )

    list_filter = (
        'was_difficult',
        'received_assistance',
        'self_corrected',
        'created_at',
    )

    search_fields = (
        'word',
        'attempt__session__child__name',
        'attempt__session__story__title',
    )

    readonly_fields = (
        'created_at',
    )
