from django.db import models
from django.contrib.auth.models import User


class Child(models.Model):
    parent = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='children'
    )

    name = models.CharField(max_length=100)
    level = models.CharField(max_length=50, default='Level 1')
    pin = models.CharField(max_length=128, blank=True, null=True)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class ParentSecurity(models.Model):
    parent = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='security'
    )

    pin = models.CharField(max_length=128)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Security PIN for {self.parent.username}"


class ChildPreferences(models.Model):

    THEME_CHOICES = [
        ('pink', 'Pink'),
        ('blue', 'Blue'),
        ('green', 'Green'),
    ]

    FONT_CHOICES = [
        ('poppins', 'Poppins'),
        ('comic-sans', 'Comic Sans MS'),
        ('arial', 'Arial'),
    ]

    FONT_SIZE_CHOICES = [
        ('small', 'Small'),
        ('medium', 'Medium'),
        ('large', 'Large'),
    ]

    child = models.OneToOneField(
        Child,
        on_delete=models.CASCADE,
        related_name='preferences'
    )

    theme = models.CharField(
        max_length=10,
        choices=THEME_CHOICES,
        default='pink'
    )

    dark_mode = models.BooleanField(default=False)

    font_family = models.CharField(
        max_length=20,
        choices=FONT_CHOICES,
        default='poppins'
    )

    font_size = models.CharField(
        max_length=10,
        choices=FONT_SIZE_CHOICES,
        default='medium'
    )

    narration_volume = models.PositiveSmallIntegerField(default=70)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Preferences for {self.child.name}"

class UserSecurity(models.Model):

    SECURITY_QUESTION_CHOICES = [
        ('first_pet', 'What was the name of your first pet?'),
        ('birth_city', 'In what city were you born?'),
        ('favorite_color', 'What is your favorite color?'),
        ('mother_maiden', "What is your mother's maiden name?"),
        ('first_school', 'What was the name of your first school?'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='security_recovery'
    )

    security_question = models.CharField(
        max_length=30,
        choices=SECURITY_QUESTION_CHOICES
    )

    security_answer = models.CharField(max_length=128)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Recovery security for {self.user.username}"
