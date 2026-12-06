from django.db import models
from accounts.models import Child
from stories.models import Story


class ReadingSession(models.Model):
    child = models.ForeignKey(
        Child,
        on_delete=models.CASCADE,
        related_name='reading_sessions'
    )

    story = models.ForeignKey(
        Story,
        on_delete=models.CASCADE,
        related_name='reading_sessions'
    )

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    is_completed = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.child.name} - {self.story.title}'
    
    
class ReadingAttempt(models.Model):
    session = models.ForeignKey(
        ReadingSession,
        on_delete=models.CASCADE,
        related_name='attempts'
    )

    page = models.ForeignKey(
        'stories.StoryPage',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reading_attempts'
    )

    expected_text = models.TextField()
    recognized_text = models.TextField(blank=True)

    expected_word_count = models.PositiveIntegerField(default=0)
    recognized_word_count = models.PositiveIntegerField(default=0)
    
    duration_seconds = models.PositiveIntegerField(
    default=0,
    help_text='Time spent reading this attempt in seconds.'
    
    )

    accuracy = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text='Estimated reading accuracy percentage.'
    )

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return (
            f'{self.session.child.name} - '
            f'{self.session.story.title} - '
            f'Attempt {self.pk}'
        )
        
        
class ReadingWordRecord(models.Model):

    attempt = models.ForeignKey(
        ReadingAttempt,
        on_delete=models.CASCADE,
        related_name='word_records'
    )

    word = models.CharField(max_length=100)

    was_difficult = models.BooleanField(default=False)

    received_assistance = models.BooleanField(default=False)

    self_corrected = models.BooleanField(default=False)

    attempt_count = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.word} - {self.attempt.session.child.name}'
    

class ReadingErrorRecord(models.Model):
    attempt = models.ForeignKey(
        ReadingAttempt,
        on_delete=models.CASCADE,
        related_name='reading_errors'
    )

    expected_word = models.CharField(max_length=100)
    recognized_word = models.CharField(
        max_length=100,
        blank=True
    )

    error_type = models.CharField(
        max_length=30,
        default='possible_mismatch'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f'{self.expected_word} - '
            f'{self.attempt.session.child.name}'
        )


class UncertainRecognitionRecord(models.Model):
    attempt = models.ForeignKey(
        ReadingAttempt,
        on_delete=models.CASCADE,
        related_name='uncertain_recognitions'
    )

    recognized_text = models.TextField(blank=True)

    confidence = models.FloatField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f'Uncertain recognition - '
            f'{self.attempt.session.child.name}'
        )

