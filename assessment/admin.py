from django.contrib import admin
from .models import (
    ComprehensionQuestion,
    AnswerChoice,
    AssessmentAttempt,
    AssessmentAnswer,
)


admin.site.register(ComprehensionQuestion)
@admin.register(AnswerChoice)
class AnswerChoiceAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'choice_text',
        'question',
        'is_correct',
    )

    list_filter = (
        'question__story',
        'question',
        'is_correct',
    )

    search_fields = (
        'choice_text',
        'question__question_text',
    )

@admin.register(AssessmentAttempt)
class AssessmentAttemptAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'child',
        'story',
        'score',
        'total_questions',
        'submission_token',
        'completed_at',
    )


@admin.register(AssessmentAnswer)
class AssessmentAnswerAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'child_name',
        'attempt',
        'question',
        'selected_choice',
        'is_correct',
    )

    list_filter = (
        'attempt__child',
        'attempt__story',
        'is_correct',
    )

    @admin.display(
        description='Child',
        ordering='attempt__child__name'
    )
    def child_name(self, obj):
        return obj.attempt.child.name
