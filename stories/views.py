
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.contrib.auth.decorators import login_required
from .forms import StoryForm
from .models import Story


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