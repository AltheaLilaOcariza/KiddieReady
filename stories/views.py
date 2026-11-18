
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.contrib.auth.decorators import login_required
from .forms import StoryForm, StoryPageForm
from .models import Story, StoryPage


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