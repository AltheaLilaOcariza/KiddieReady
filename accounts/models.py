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