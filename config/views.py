
from django.shortcuts import render, redirect
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.hashers import make_password
from accounts.models import UserSecurity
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

        security_question = request.POST.get("security_question", "")
        security_answer = request.POST.get("security_answer", "").strip()

        valid_questions = dict(UserSecurity.SECURITY_QUESTION_CHOICES)

        if not name or not email or not password or not confirm_password:
            messages.error(request, "Please complete all fields.")

        elif User.objects.filter(email__iexact=email).exists():
            messages.error(request, "This email is already registered.")

        elif User.objects.filter(username=email).exists():
            messages.error(request, "This username already exists.")

        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")

        elif security_question not in valid_questions:
            messages.error(request, "Please select a valid security question.")

        elif not security_answer:
            messages.error(request, "Please enter a security answer.")

        else:
            new_user = User(
                username=email,
                email=email,
                first_name=name,
            )

            try:
                validate_password(password, user=new_user)

                admin_user = User.objects.create_user(
                    username=email,
                    email=email,
                    first_name=name,
                    password=password,
                    is_staff=True,
                    is_superuser=False,
                )

                UserSecurity.objects.create(
                    user=admin_user,
                    security_question=security_question,
                    security_answer=make_password(
                        security_answer.casefold()
                    )
                )

                messages.success(
                    request,
                    "Admin account created successfully."
                )
                return redirect("adminUsers")

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    users_list = User.objects.all().order_by('-date_joined')

    context = {
        'users': users_list,
        'total_users': users_list.count(),
    }

    return render(
        request,
        "adminPanel/users.html",
        context
    )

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
