
from django.conf import settings
from django.db import models


class Story(models.Model):

    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_stories'
    )

    title = models.CharField(max_length=200)
    description = models.TextField()
    learning_objectives = models.TextField(
    blank=True,
    help_text="What children should learn after reading this story."
    )

    estimated_reading_time = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Estimated reading time in minutes."
    )

    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default='beginner'
    )

    cover_image = models.ImageField(
        upload_to='stories/covers/',
        blank=True,
        null=True
    )

    is_published = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class StoryPage(models.Model):

    story = models.ForeignKey(
        Story,
        on_delete=models.CASCADE,
        related_name='pages'
    )

    page_number = models.PositiveIntegerField()

    illustration = models.ImageField(
        upload_to='stories/pages/',
        blank=True,
        null=True
    )
    narration_audio = models.FileField(
    upload_to='stories/narrations/',
    blank=True,
    null=True,
    help_text="Optional audio narration for this page."
    )

    class Meta:
        ordering = ['page_number']
        constraints = [
            models.UniqueConstraint(
                fields=['story', 'page_number'],
                name='unique_story_page_number'
            )
        ]

    def __str__(self):
        return f'{self.story.title} - Page {self.page_number}'


class VocabularyWord(models.Model):

    word = models.CharField(max_length=100)
    definition = models.TextField()

    image = models.ImageField(
        upload_to='stories/vocabulary/',
        blank=True,
        null=True
    )

    pronunciation_audio = models.FileField(
        upload_to='stories/pronunciation/',
        blank=True,
        null=True
    )

    def __str__(self):
        return self.word


class StorySentence(models.Model):

    page = models.ForeignKey(
        StoryPage,
        on_delete=models.CASCADE,
        related_name='sentences'
    )

    sentence_number = models.PositiveIntegerField()
    content = models.TextField()

    vocabulary_words = models.ManyToManyField(
        VocabularyWord,
        blank=True,
        related_name='sentences'
    )

    class Meta:
        ordering = ['sentence_number']
        constraints = [
            models.UniqueConstraint(
                fields=['page', 'sentence_number'],
                name='unique_page_sentence_number'
            )
        ]

    def __str__(self):
        return (
            f'Page {self.page.page_number} '
            f'- Sentence {self.sentence_number}'
        )
