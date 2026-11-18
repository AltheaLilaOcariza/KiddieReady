
from django import forms
from .models import Story, StoryPage


class StoryPageForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.story = kwargs.pop('story', None)
        super().__init__(*args, **kwargs)

    class Meta:
        model = StoryPage
        fields = ['page_number', 'illustration']

        widgets = {
            'page_number': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Enter page number'
            }),
            'illustration': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
        }

    def clean_page_number(self):
        page_number = self.cleaned_data['page_number']

        if self.story:
            existing_page = StoryPage.objects.filter(
                story=self.story,
                page_number=page_number
            )

            if self.instance.pk:
                existing_page = existing_page.exclude(pk=self.instance.pk)

            if existing_page.exists():
                raise forms.ValidationError(
                    'This page number already exists in this book.'
                )

        return page_number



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
