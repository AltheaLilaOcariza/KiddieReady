
from django.contrib import admin
from .models import (
    Story,
    StoryPage,
    StorySentence,
    VocabularyWord
)


class StoryPageInline(admin.TabularInline):
    model = StoryPage
    extra = 1


class StorySentenceInline(admin.TabularInline):
    model = StorySentence
    extra = 1


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'difficulty',
        'created_by',
        'is_published',
        'created_at',
    )

    list_filter = ('difficulty', 'is_published')
    search_fields = ('title', 'description', 'learning_objectives')
    list_editable = ('is_published',)
    inlines = [StoryPageInline]

    fields = (
        'created_by',
        'title',
        'description',
        'learning_objectives',
        'difficulty',
        'cover_image',
        'is_published',
    )

@admin.register(StoryPage)
class StoryPageAdmin(admin.ModelAdmin):
    list_display = ('story', 'page_number', 'narration_audio')
    list_filter = ('story',)
    inlines = [StorySentenceInline]

    fields = (
        'story',
        'page_number',
        'illustration',
        'narration_audio',
    )


@admin.register(StorySentence)
class StorySentenceAdmin(admin.ModelAdmin):
    list_display = ('page', 'sentence_number', 'content')
    search_fields = ('content',)


@admin.register(VocabularyWord)
class VocabularyWordAdmin(admin.ModelAdmin):
    list_display = ('word', 'definition')
    search_fields = ('word', 'definition')
