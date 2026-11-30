from django.contrib import admin
from .models import (
    ComprehensionQuestion,
    AnswerChoice,
    AssessmentAttempt,
    AssessmentAnswer,
)

admin.site.register(ComprehensionQuestion)
admin.site.register(AnswerChoice)
admin.site.register(AssessmentAttempt)
admin.site.register(AssessmentAnswer)
