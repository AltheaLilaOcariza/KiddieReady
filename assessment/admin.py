from django.contrib import admin
from django.utils.html import format_html

from .models import (
    ComprehensionQuestion,
    AnswerChoice,
    AssessmentAttempt,
    AssessmentAnswer,
)


# Allows answer choices to be managed inside a question
class AnswerChoiceInline(admin.TabularInline):
    model = AnswerChoice
    extra = 4

    fields = (
        'choice_text',
        'choice_image',
        'image_preview',
        'is_correct',
    )

    readonly_fields = ('image_preview',)

    @admin.display(description='Image Preview')
    def image_preview(self, obj):
        if obj and obj.choice_image:
            return format_html(
                '<img src="{}" width="70" height="70" '
                'style="object-fit: contain;" />',
                obj.choice_image.url,
            )

        return 'No image uploaded'


# Comprehension Question Admin
@admin.register(ComprehensionQuestion)
class ComprehensionQuestionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'question_number',
        'question_text',
        'story',
    )

    list_filter = ('story',)

    search_fields = (
        'question_text',
        'story__title',
    )

    ordering = ('story', 'question_number')

    # Add and manage answer choices on the question page
    inlines = [AnswerChoiceInline]


# Existing Answer Choice Admin - preserved and enhanced
@admin.register(AnswerChoice)
class AnswerChoiceAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'choice_text',
        'question',
        'is_correct',
        'image_preview',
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

    readonly_fields = ('image_preview',)

    @admin.display(description='Image Preview')
    def image_preview(self, obj):
        if obj and obj.choice_image:
            return format_html(
                '<img src="{}" width="70" height="70" '
                'style="object-fit: contain;" />',
                obj.choice_image.url,
            )

        return 'No image uploaded'


# Existing Assessment Attempt Admin - preserved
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


# Existing Assessment Answer Admin - preserved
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
