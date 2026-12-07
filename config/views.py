
from django.shortcuts import render, redirect
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.db.models import Count, Q
from stories.models import Story


@staff_member_required
def dashboard(request):
    user_count = User.objects.count()
    story_count = Story.objects.count()

    context = {
        'user_count': user_count,
        'story_count': story_count,
    }

    return render(request, "adminPanel/dashboard.html", context)


@staff_member_required
def users(request):

    if request.method == "POST":

        if not request.user.is_superuser:
            messages.error(
                request,
                "Only the Superuser can create Admin accounts."
            )
            return redirect("adminUsers")

        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not name or not email or not password or not confirm_password:
            messages.error(request, "Please complete all fields.")

        elif User.objects.filter(email__iexact=email).exists():
            messages.error(request, "This email is already registered.")

        elif User.objects.filter(username=email).exists():
            messages.error(request, "This username already exists.")

        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")

        else:
            new_user = User(
                username=email,
                email=email,
                first_name=name,
            )

            try:
                validate_password(password, user=new_user)

                User.objects.create_user(
                    username=email,
                    email=email,
                    first_name=name,
                    password=password,
                    is_staff=True,
                    is_superuser=False,
                )

                messages.success(
                    request,
                    "Admin account created successfully."
                )
                return redirect("adminUsers")

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    role = request.GET.get("role", "")

    users = User.objects.annotate(
        profile_count=Count(
            'children',
            filter=Q(children__is_archived=False)
        )
    ).order_by('-date_joined')

    if role == "parent":
        users = users.filter(is_staff=False)

    elif role == "admin":
        users = users.filter(is_staff=True)

    context = {
        'users': users,
        'selected_role': role,
    }

    return render(request, "adminPanel/users.html", context)


@staff_member_required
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

def admin_logout(request):
    if request.method == "POST" and request.user.is_authenticated:
        logout(request)

    return redirect("parent_login")
