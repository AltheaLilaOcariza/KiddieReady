
from django import forms
from .models import Story, StoryPage, StorySentence


class StoryPageForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.story = kwargs.pop('story', None)
        super().__init__(*args, **kwargs)

    class Meta:
        model = StoryPage
        fields = ['page_number', 'illustration', 'narration_audio', ]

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
            'learning_objectives',
            'estimated_reading_time',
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

            'learning_objectives': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'What should children learn from this story?',
                'rows': 3
            }),

            'estimated_reading_time': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Estimated reading time in minutes'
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

            'narration_audio': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'audio/*'
            }),
        }

class StorySentenceForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.page = kwargs.pop('page', None)
        super().__init__(*args, **kwargs)

    class Meta:
        model = StorySentence
        fields = [
            'sentence_number',
            'content',
            'vocabulary_words',
        ]

        widgets = {
            'sentence_number': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Enter sentence number'
            }),

            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Write the story sentence...'
            }),

            'vocabulary_words': forms.CheckboxSelectMultiple(),
        }

    def clean_sentence_number(self):
        sentence_number = self.cleaned_data['sentence_number']

        if self.page:
            existing_sentence = StorySentence.objects.filter(
                page=self.page,
                sentence_number=sentence_number
            )

            if self.instance.pk:
                existing_sentence = existing_sentence.exclude(
                    pk=self.instance.pk
                )

            if existing_sentence.exists():
                raise forms.ValidationError(
                    'This sentence number already exists on this page.'
                )

        return sentence_number