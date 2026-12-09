import uuid
from django.db import models
from accounts.models import Child
from stories.models import Story


class ComprehensionQuestion(models.Model):
    story = models.ForeignKey(
        Story,
        on_delete=models.CASCADE,
        related_name='comprehension_questions'
    )

    question_text = models.TextField()
    question_number = models.PositiveIntegerField()

    # NEW: Optional illustration for the comprehension question.
    question_image = models.ImageField(
        upload_to='assessment/questions/',
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['question_number']

    def __str__(self):
        return f'{self.story.title} - Question {self.question_number}'


class AnswerChoice(models.Model):
    question = models.ForeignKey(
        ComprehensionQuestion,
        on_delete=models.CASCADE,
        related_name='choices'
    )

    choice_text = models.CharField(max_length=255)
    choice_image = models.ImageField(
        upload_to='assessment/choices/',
        blank=True,
        null=True
    )

    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.choice_text


class AssessmentAttempt(models.Model):
    submission_token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    child = models.ForeignKey(
        Child,
        on_delete=models.CASCADE,
        related_name='assessment_attempts'
    )

    story = models.ForeignKey(
        Story,
        on_delete=models.CASCADE,
        related_name='assessment_attempts'
    )

    # New: link an assessment to its reading session.
    reading_session = models.ForeignKey(
        'reading.ReadingSession',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assessment_attempts'
    )

    score = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.child.name} - {self.story.title}'


class AssessmentAnswer(models.Model):
    attempt = models.ForeignKey(
        'AssessmentAttempt',
        on_delete=models.CASCADE,
        related_name='answers'
    )

    question = models.ForeignKey(
        ComprehensionQuestion,
        on_delete=models.CASCADE,
        related_name='student_answers'
    )

    selected_choice = models.ForeignKey(
        AnswerChoice,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='selected_answers'
    )

    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f'Answer to {self.question}'
