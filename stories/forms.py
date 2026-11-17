
from django import forms
from .models import Story


class StoryForm(forms.ModelForm):

    class Meta:
        model = Story
        fields = [
            'title',
            'description',
            'difficulty',
            'cover_image',
            'is_published',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter book title'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Write a short description...',
                'rows': 4
            }),

            'difficulty': forms.Select(attrs={
                'class': 'form-control'
            }),

            'cover_image': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),

            'is_published': forms.CheckboxInput(attrs={
                'class': 'form-checkbox'
            }),
        }
