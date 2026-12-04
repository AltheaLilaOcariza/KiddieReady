from django.contrib import admin
from .models import ReadingSession, ReadingAttempt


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
