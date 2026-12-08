from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import make_password, check_password

from .models import Child, ParentSecurity, ChildPreferences, UserSecurity

def register(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")
        parent_pin = request.POST.get("parent_pin", "")
        confirm_parent_pin = request.POST.get("confirm_parent_pin", "")

        security_question = request.POST.get("security_question", "")
        security_answer = request.POST.get("security_answer", "").strip()

        valid_questions = dict(UserSecurity.SECURITY_QUESTION_CHOICES)

        if not username or not email or not password or not confirm_password:
            messages.error(request, "Please complete all fields.")

        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")

        elif User.objects.filter(email=email).exists():
            messages.error(request, "Email is already registered.")

        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")

        elif not parent_pin.isdigit() or not 4 <= len(parent_pin) <= 6:
            messages.error(request, "Parent PIN must contain 4 to 6 digits.")

        elif parent_pin != confirm_parent_pin:
            messages.error(request, "Parent PINs do not match.")

        elif security_question not in valid_questions:
            messages.error(request, "Please select a valid security question.")

        elif not security_answer:
            messages.error(request, "Please enter your security answer.")

        else:
            try:
                validate_password(password)

                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )

                ParentSecurity.objects.create(
                    parent=user,
                    pin=make_password(parent_pin)
                )

                UserSecurity.objects.create(
                    user=user,
                    security_question=security_question,
                    security_answer=make_password(
                        security_answer.casefold()
                    )
                )

                login(request, user)
                return redirect("child_profiles")

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    return render(
        request,
        "accounts/register.html",
        {
            "username": request.POST.get("username", ""),
            "email": request.POST.get("email", ""),
        }
    )

def parent_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)

            # Admins and Superusers enter the Admin Dashboard
            if user.is_staff:
                return redirect("adminDashboard")

            # Regular Parents enter Child Profiles
            return redirect("child_profiles")

        messages.error(request, "Invalid username or password.")

    return render(request, "accounts/login.html")


@login_required
def child_profiles(request):
    children = Child.objects.filter(
        parent=request.user,
        is_archived=False
    )

    archived_children = Child.objects.filter(
        parent=request.user,
        is_archived=True
    )

    return render(
        request,
        "childProfile.html",
        {
            "children": children,
            "archived_children": archived_children,
            "active_count": children.count(),
            "max_children": 3,
	    "add_child_unlocked": request.session.get("add_child_unlocked", False),
        }
    )


@login_required
def verify_add_child_pin(request):
    if request.method == "POST":
        parent_pin = request.POST.get("parent_pin", "")

        security = ParentSecurity.objects.filter(
            parent=request.user
        ).first()

        if security and check_password(parent_pin, security.pin):
            request.session["add_child_unlocked"] = True
        else:
            messages.error(
                request,
                "Incorrect Parent PIN. Please try again."
            )

    return redirect("child_profiles")



@login_required
def add_child(request):
    if request.method == "POST":

        if not request.session.get("add_child_unlocked", False):
            messages.error(
                request,
                "Please verify your Parent PIN first."
            )
            return redirect("child_profiles")

        name = request.POST.get("name", "").strip()
        level = request.POST.get("level", "Level 1").strip()
        child_pin = request.POST.get("child_pin", "")
        confirm_child_pin = request.POST.get("confirm_child_pin", "")

        children_count = Child.objects.filter(
            parent=request.user,
            is_archived=False
        ).count()

        if children_count >= 3:
            messages.error(
                request,
                "You can only have up to 3 active child profiles."
            )

        elif not name:
            messages.error(request, "Please enter the child's name.")

        elif not child_pin.isdigit() or not 4 <= len(child_pin) <= 6:
            messages.error(
                request,
                "Child PIN must contain 4 to 6 digits."
            )

        elif child_pin != confirm_child_pin:
            messages.error(request, "Child PINs do not match.")

        else:
            Child.objects.create(
                parent=request.user,
                name=name,
                level=level,
                pin=make_password(child_pin)
            )

            request.session.pop("add_child_unlocked", None)

            messages.success(
                request,
                "Child profile added successfully."
            )

    return redirect("child_profiles")

@login_required
def archive_child(request, child_id):
    if request.method == "POST":
        child = get_object_or_404(
            Child,
            id=child_id,
            parent=request.user,
            is_archived=False
        )

        child.is_archived = True
        child.save(update_fields=["is_archived"])

        if request.session.get("selected_child_id") == child.id:
            request.session.pop("selected_child_id", None)

        messages.success(
            request,
            f"{child.name}'s profile has been archived."
        )

    return redirect("child_profiles")


@login_required
def restore_child(request, child_id):
    if request.method == "POST":
        child = get_object_or_404(
            Child,
            id=child_id,
            parent=request.user,
            is_archived=True
        )

        children_count = Child.objects.filter(
            parent=request.user,
            is_archived=False
        ).count()

        if children_count >= 3:
            messages.error(
                request,
                "You already have 3 active profiles. Archive another profile before restoring this one."
            )
        else:
            child.is_archived = False
            child.save(update_fields=["is_archived"])

            messages.success(
                request,
                f"{child.name}'s profile has been restored."
            )

    return redirect("child_profiles")



@login_required
def select_child(request, child_id):
    if request.method == "POST":
        child = get_object_or_404(
            Child,
            id=child_id,
            parent=request.user,
            is_archived=False
        )

        child_pin = request.POST.get("child_pin", "")

        if not child.pin:
            messages.error(
                request,
                "This profile does not have a PIN yet. Please ask the parent to set one."
            )
            return redirect("child_profiles")

        if not check_password(child_pin, child.pin):
            messages.error(
                request,
                "Incorrect Child PIN. Please try again."
            )
            return redirect("child_profiles")

        request.session["selected_child_id"] = child.id
        request.session.pop("parent_mode_unlocked", None)

        return redirect("child_dashboard")

    return redirect("child_profiles")



@login_required
def parent_access(request):
    allowed_pages = ["reading_report", "parent_dashboard"]

    next_page = request.GET.get(
        "next",
        request.POST.get("next", "")
    )

    if next_page not in allowed_pages:
        next_page = ""

    if request.method == "POST":
        parent_pin = request.POST.get("parent_pin", "")

        security = ParentSecurity.objects.filter(
            parent=request.user
        ).first()

        if security and check_password(parent_pin, security.pin):
            request.session["parent_mode_unlocked"] = True

            if next_page == "reading_report":
                return redirect("reading_report")

            if next_page == "parent_dashboard":
                return redirect("parent_dashboard")

            return redirect("child_profiles")

        messages.error(
            request,
            "Incorrect Parent PIN. Please try again."
        )

    return render(
        request,
        "accounts/parent_access.html",
        {"next_page": next_page}
    )

@login_required
def parent_logout(request):
    if request.method != "POST":
        return redirect("child_dashboard")

    if not request.session.get("parent_mode_unlocked"):
        return redirect("parent_access")

    request.session.pop("parent_mode_unlocked", None)
    request.session.pop("selected_child_id", None)

    logout(request)
    return redirect("parent_login")


@login_required
def child_settings(request):
    selected_child_id = request.session.get("selected_child_id")

    child = get_object_or_404(
        Child,
        id=selected_child_id,
        parent=request.user
    )

    preferences, created = ChildPreferences.objects.get_or_create(
        child=child
    )

    if request.method == "POST":
        theme = request.POST.get("theme")
        dark_mode = request.POST.get("dark_mode") == "on"
        font_family = request.POST.get("font_family")
        font_size = request.POST.get("font_size")
        volume = request.POST.get("narration_volume")

        valid_themes = dict(ChildPreferences.THEME_CHOICES)
        valid_fonts = dict(ChildPreferences.FONT_CHOICES)
        valid_sizes = dict(ChildPreferences.FONT_SIZE_CHOICES)

        if theme not in valid_themes:
            messages.error(request, "Please select a valid color theme.")

        elif font_family not in valid_fonts:
            messages.error(request, "Please select a valid font.")

        elif font_size not in valid_sizes:
            messages.error(request, "Please select a valid font size.")

        else:
            try:
                volume = int(volume)

                if not 0 <= volume <= 100:
                    raise ValueError

                preferences.theme = theme
                preferences.dark_mode = dark_mode
                preferences.font_family = font_family
                preferences.font_size = font_size
                preferences.narration_volume = volume
                preferences.save()

                messages.success(request, "Your settings have been saved!")
                return redirect("child_dashboard")

            except (TypeError, ValueError):
                messages.error(request, "Volume must be between 0 and 100.")

    return render(
        request,
        "accounts/child_settings.html",
        {
            "child": child,
            "preferences": preferences,
        }
    )


@login_required
def security_settings(request):
    if request.method == "POST":
        security_question = request.POST.get("security_question", "")
        security_answer = request.POST.get("security_answer", "").strip()

        valid_questions = dict(UserSecurity.SECURITY_QUESTION_CHOICES)

        if security_question not in valid_questions:
            messages.error(request, "Please select a valid security question.")

        elif not security_answer:
            messages.error(request, "Please enter your security answer.")

        else:
            security, created = UserSecurity.objects.get_or_create(
                user=request.user,
                defaults={
                    "security_question": security_question,
                    "security_answer": make_password(
                        security_answer.casefold()
                    ),
                }
            )

            if not created:
                security.security_question = security_question
                security.security_answer = make_password(
                    security_answer.casefold()
                )
                security.save()

            messages.success(
                request,
                "Your recovery security information has been saved!"
            )
            return redirect("security_settings")

    return render(
        request,
        "accounts/securitySettings.html"
    )


def forgot_password(request):
    stage = request.session.get("recovery_stage", "identify")
    error = ""
    success = ""

    if request.method == "POST":
        action = request.POST.get("action", "")

        # STEP 1: Identify the account
        if action == "identify":
            username = request.POST.get("username", "").strip()
            email = request.POST.get("email", "").strip()
            role = request.POST.get("role", "")

            if role not in ["parent", "admin"]:
                error = "Please select a valid account role."
            else:
                user = User.objects.filter(
                    username=username,
                    email__iexact=email,
                    is_staff=(role == "admin")
                ).first()

                if user:
                    security = UserSecurity.objects.filter(
                        user=user
                    ).first()

                    if security:
                        request.session["recovery_user_id"] = user.id
                        request.session["recovery_stage"] = "answer"
                        request.session["recovery_attempts"] = 0
                        stage = "answer"
                    else:
                        error = (
                            "Account recovery is unavailable. "
                            "Please contact the administrator."
                        )
                else:
                    error = "The account details could not be verified."

        # STEP 2: Verify the security answer
        elif action == "verify_answer":
            user_id = request.session.get("recovery_user_id")

            if not user_id or stage != "answer":
                error = "Your recovery session has expired. Please start again."
                stage = "identify"
            else:
                user = User.objects.filter(id=user_id).first()
                security = UserSecurity.objects.filter(
                    user=user
                ).first() if user else None

                answer = request.POST.get(
                    "security_answer", ""
                ).strip().casefold()

                if not security or not check_password(
                    answer, security.security_answer
                ):
                    attempts = request.session.get(
                        "recovery_attempts", 0
                    ) + 1

                    request.session["recovery_attempts"] = attempts

                    if attempts >= 5:
                        request.session.pop("recovery_user_id", None)
                        request.session.pop("recovery_stage", None)
                        request.session.pop("recovery_attempts", None)

                        error = (
                            "Too many incorrect attempts. "
                            "Please start the recovery process again."
                        )
                        stage = "identify"
                    else:
                        error = "Incorrect security answer. Please try again."
                        stage = "answer"
                else:
                    request.session["recovery_stage"] = "new_password"
                    request.session["recovery_verified"] = True
                    request.session.set_expiry(600)
                    stage = "new_password"

        # STEP 3: Set a new password
        elif action == "reset_password":
            user_id = request.session.get("recovery_user_id")

            if (
                not user_id
                or stage != "new_password"
                or not request.session.get("recovery_verified")
            ):
                error = "Your recovery session has expired. Please start again."
                stage = "identify"
            else:
                user = User.objects.filter(id=user_id).first()
                new_password = request.POST.get("new_password", "")
                confirm_password = request.POST.get(
                    "confirm_password", ""
                )

                if not user:
                    error = "Your recovery session has expired."
                    stage = "identify"

                elif new_password != confirm_password:
                    error = "Passwords do not match."
                    stage = "new_password"

                else:
                    try:
                        validate_password(new_password, user=user)
                        user.set_password(new_password)
                        user.save()

                        request.session.pop("recovery_user_id", None)
                        request.session.pop("recovery_stage", None)
                        request.session.pop("recovery_verified", None)
                        request.session.pop("recovery_attempts", None)

                        stage = "complete"
                        success = "Your password has been changed successfully!"

                    except ValidationError as validation_error:
                        error = " ".join(validation_error.messages)
                        stage = "new_password"

    question = None

    if stage in ["answer", "new_password"]:
        user_id = request.session.get("recovery_user_id")
        user = User.objects.filter(id=user_id).first() if user_id else None

        if user:
            security = UserSecurity.objects.filter(user=user).first()
            if security:
                question = security.get_security_question_display()
            else:
                stage = "identify"
        else:
            stage = "identify"

    return render(
        request,
        "accounts/forgotPassword.html",
        {
            "stage": stage,
            "question": question,
            "error": error,
            "success": success,
        }
    )
