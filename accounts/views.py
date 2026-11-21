
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import make_password
from django.contrib.auth.hashers import check_password

from .models import Child, ParentSecurity

def register(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")
        parent_pin = request.POST.get("parent_pin", "")
        confirm_parent_pin = request.POST.get("confirm_parent_pin", "")

        if not username or not email or not password or not confirm_password:
            messages.error(request, "Please complete all fields.")

        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")

        elif User.objects.filter(email=email).exists():
            messages.error(request, "Email is already registered.")

        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")

        elif not parent_pin.isdigit() or not 4 <= len(parent_pin) <= 6:
            messages.error(
                request,
                "Parent PIN must contain 4 to 6 digits."
            )

        elif parent_pin != confirm_parent_pin:
            messages.error(request, "Parent PINs do not match.")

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
            return redirect("child_profiles")

        messages.error(request, "Invalid username or password.")

    return render(request, "accounts/login.html")


@login_required
def child_profiles(request):
    children = Child.objects.filter(parent=request.user)
    return render(
        request,
        "childProfile.html",
        {"children": children}
    )



@login_required
def add_child(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        level = request.POST.get("level", "Level 1").strip()

        children_count = Child.objects.filter(
            parent=request.user
        ).count()

        if children_count >= 2:
            messages.error(
                request,
                "You can only create up to 2 child profiles."
            )

        elif not name:
            messages.error(
                request,
                "Please enter the child's name."
            )

        else:
            Child.objects.create(
                parent=request.user,
                name=name,
                level=level
            )
            messages.success(
                request,
                "Child profile added successfully."
            )

    return redirect("child_profiles")



@login_required
def delete_child(request, child_id):
    if request.method == "POST":
        child = get_object_or_404(
            Child,
            id=child_id,
            parent=request.user
        )
        child.delete()
        messages.success(request, "Child profile deleted.")

    return redirect("child_profiles")

@login_required
def select_child(request, child_id):
    if request.method == "POST":
        child = get_object_or_404(
            Child,
            id=child_id,
            parent=request.user
        )

        request.session["selected_child_id"] = child.id
        request.session.pop("parent_mode_unlocked", None)

        return redirect("child_dashboard")

    return redirect("child_profiles")

@login_required
def parent_access(request):
    if request.method == "POST":
        parent_pin = request.POST.get("parent_pin", "")

        security = ParentSecurity.objects.filter(
            parent=request.user
        ).first()

        if security and check_password(parent_pin, security.pin):
            request.session["parent_mode_unlocked"] = True
            return redirect("child_profiles")

        messages.error(request, "Incorrect Parent PIN. Please try again.")

    return render(request, "accounts/parent_access.html")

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
