
from django.shortcuts import render
from stories.models import Story


def dashboard(request):
    return render(request, "adminPanel/dashboard.html")


def users(request):
    return render(request, "adminPanel/users.html")


def applications(request):
    stories = Story.objects.all().order_by('-created_at')

    context = {
        'stories': stories,
        'total_stories': stories.count(),
    }

    return render(
        request,
        "adminPanel/applications.html",
        context
    )
