
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.contrib.auth.decorators import login_required
from django.db import models

from .forms import StoryForm, StoryPageForm, StorySentenceForm
from .models import Story, StoryPage, StorySentence
from accounts.models import Child, ChildPreferences

from reading.models import (
    ReadingSession,
    ReadingAttempt,
    ReadingWordRecord,
)


@login_required
def add_book(request):

    if request.method == 'POST':
        form = StoryForm(request.POST, request.FILES)

        if form.is_valid():
            story = form.save(commit=False)
            story.created_by = request.user
            story.save()

            return redirect('adminApps')

    else:
        form = StoryForm()

    return render(
        request,
        'stories/book_form.html',
        {'form': form}
    )


@login_required
def edit_book(request, story_id):
    story = get_object_or_404(Story, id=story_id)

    if request.method == 'POST':
        form = StoryForm(
            request.POST,
            request.FILES,
            instance=story
        )

        if form.is_valid():
            form.save()
            return redirect('adminApps')

    else:
        form = StoryForm(instance=story)

    return render(
        request,
        'stories/book_form.html',
        {
            'form': form,
            'story': story,
        }
    )


@login_required
def delete_book(request, story_id):
    story = get_object_or_404(Story, id=story_id)

    if request.method == 'POST':
        story.delete()
        return redirect('adminApps')

    return render(
        request,
        'stories/book_confirm_delete.html',
        {'story': story}
    )


# ==========================================
# STORY PAGE MANAGEMENT
# ==========================================

@login_required
def story_pages(request, story_id):
    story = get_object_or_404(Story, id=story_id)
    pages = story.pages.all()

    return render(
        request,
        'stories/story_pages.html',
        {
            'story': story,
            'pages': pages,
        }
    )


@login_required
def add_page(request, story_id):
    story = get_object_or_404(Story, id=story_id)

    if request.method == 'POST':
        form = StoryPageForm(request.POST, request.FILES, story=story)

        if form.is_valid():
            page = form.save(commit=False)
            page.story = story
            page.save()

            return redirect('story_pages', story_id=story.id)

    else:
        form = StoryPageForm(story=story)

    return render(
        request,
        'stories/page_form.html',
        {
            'form': form,
            'story': story,
        }
    )


@login_required
def edit_page(request, story_id, page_id):
    story = get_object_or_404(Story, id=story_id)
    page = get_object_or_404(
        StoryPage,
        id=page_id,
        story=story
    )

    if request.method == 'POST':
        form = StoryPageForm(
            request.POST,
            request.FILES,
            instance=page,
            story=story
        )

        if form.is_valid():
            form.save()
            return redirect('story_pages', story_id=story.id)

    else:
        form = StoryPageForm(instance=page, story=story)

    return render(
        request,
        'stories/page_form.html',
        {
            'form': form,
            'story': story,
            'page': page,
        }
    )


@login_required
def delete_page(request, story_id, page_id):
    story = get_object_or_404(Story, id=story_id)
    page = get_object_or_404(
        StoryPage,
        id=page_id,
        story=story
    )

    if request.method == 'POST':
        page.delete()
        return redirect('story_pages', story_id=story.id)

    return render(
        request,
        'stories/page_confirm_delete.html',
        {
            'story': story,
            'page': page,
        }
    )


# ==========================================
# STORY SENTENCE MANAGEMENT
# ==========================================

@login_required
def story_sentences(request, story_id, page_id):
    story = get_object_or_404(Story, id=story_id)
    page = get_object_or_404(
        StoryPage,
        id=page_id,
        story=story
    )

    sentences = page.sentences.all()

    return render(
        request,
        'stories/story_sentences.html',
        {
            'story': story,
            'page': page,
            'sentences': sentences,
        }
    )


@login_required
def add_sentence(request, story_id, page_id):
    story = get_object_or_404(Story, id=story_id)
    page = get_object_or_404(
        StoryPage,
        id=page_id,
        story=story
    )

    if request.method == 'POST':
        form = StorySentenceForm(request.POST, page=page)

        if form.is_valid():
            sentence = form.save(commit=False)
            sentence.page = page
            sentence.save()
            form.save_m2m()

            return redirect(
                'story_sentences',
                story_id=story.id,
                page_id=page.id
            )

    else:
        form = StorySentenceForm(page=page)

    return render(
        request,
        'stories/sentence_form.html',
        {
            'form': form,
            'story': story,
            'page': page,
        }
    )


@login_required
def edit_sentence(request, story_id, page_id, sentence_id):
    story = get_object_or_404(Story, id=story_id)
    page = get_object_or_404(
        StoryPage,
        id=page_id,
        story=story
    )
    sentence = get_object_or_404(
        StorySentence,
        id=sentence_id,
        page=page
    )

    if request.method == 'POST':
        form = StorySentenceForm(
            request.POST,
            instance=sentence,
            page=page
        )

        if form.is_valid():
            form.save()

            return redirect(
                'story_sentences',
                story_id=story.id,
                page_id=page.id
            )

    else:
        form = StorySentenceForm(
            instance=sentence,
            page=page
        )

    return render(
        request,
        'stories/sentence_form.html',
        {
            'form': form,
            'story': story,
            'page': page,
            'sentence': sentence,
        }
    )


@login_required
def delete_sentence(request, story_id, page_id, sentence_id):
    story = get_object_or_404(Story, id=story_id)
    page = get_object_or_404(
        StoryPage,
        id=page_id,
        story=story
    )
    sentence = get_object_or_404(
        StorySentence,
        id=sentence_id,
        page=page
    )

    if request.method == 'POST':
        sentence.delete()

        return redirect(
            'story_sentences',
            story_id=story.id,
            page_id=page.id
        )

    return render(
        request,
        'stories/sentence_confirm_delete.html',
        {
            'story': story,
            'page': page,
            'sentence': sentence,
        }
    )


# ==========================================
# CHILD DASHBOARD WITH READING PROGRESS
# ==========================================

@login_required
def child_dashboard(request):
    selected_child_id = request.session.get("selected_child_id")

    # Verify and retrieve the selected child.
    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Retrieve the child's saved preferences.
    preferences, created = ChildPreferences.objects.get_or_create(
        child=child
    )

    # Retrieve published stories.
    stories = Story.objects.filter(is_published=True)

    # Retrieve only this child's reading sessions.
    reading_sessions = ReadingSession.objects.filter(
        child=child
    )

    # Count completed reading sessions.
    completed_stories = reading_sessions.filter(
        is_completed=True
    ).count()

    # Count all reading sessions.
    total_reading_sessions = reading_sessions.count()

    # Retrieve reading attempts with saved accuracy.
    reading_attempts = ReadingAttempt.objects.filter(
        session__child=child,
        accuracy__isnull=False
    )

    # Calculate average reading accuracy.
    average_accuracy = reading_attempts.aggregate(
        average=models.Avg("accuracy")
    )["average"]

    if average_accuracy is not None:
        average_accuracy = round(average_accuracy)
    else:
        average_accuracy = 0

    # Retrieve this child's word records.
    word_records = ReadingWordRecord.objects.filter(
        attempt__session__child=child
    )

    # Count distinct difficult words.
    difficult_words = word_records.filter(
        was_difficult=True
    ).values("word").distinct().count()

    # Count distinct words that received assistance.
    assisted_words = word_records.filter(
        received_assistance=True
    ).values("word").distinct().count()

    return render(
        request,
        "stories/child_dashboard.html",
        {
            "child": child,
            "stories": stories,
            "preferences": preferences,

            # Reading progress
            "completed_stories": completed_stories,
            "total_reading_sessions": total_reading_sessions,
            "average_accuracy": average_accuracy,
            "difficult_words": difficult_words,
            "assisted_words": assisted_words,
        }
    )


@login_required
def story_detail(request, story_id):
    selected_child_id = request.session.get("selected_child_id")

    # Verify and retrieve the selected child.
    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Retrieve the child's saved preferences.
    preferences, created = ChildPreferences.objects.get_or_create(
        child=child
    )

    # Children can only view published stories.
    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

    # Retrieve the reading session ID passed from the reader.
    reading_session_id = request.GET.get("reading_session_id")

    return render(
        request,
        "stories/story_detail.html",
        {
            "story": story,
            "child": child,
            "preferences": preferences,
            "reading_session_id": reading_session_id,
        }
    )


# ==================== ADDED BY THEA ======================

@login_required
def story_reader(request, story_id):
    selected_child_id = request.session.get("selected_child_id")

    # Make sure the selected child belongs to this parent.
    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    # Retrieve the child's preferences.
    preferences, created = ChildPreferences.objects.get_or_create(
        child=child
    )

    # Only published stories can be read.
    story = get_object_or_404(
        Story,
        id=story_id,
        is_published=True
    )

    # Retrieve pages and their sentences.
    pages = story.pages.prefetch_related(
        "sentences"
    ).all()

    return render(
        request,
        "stories/story_reader.html",
        {
            "story": story,
            "child": child,
            "preferences": preferences,
            "pages": pages,
            "has_quiz": story.comprehension_questions.exists(),
        }
    )
