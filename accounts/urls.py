from django.urls import path
from django.contrib.auth import views as auth_views

from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.parent_login, name="parent_login"),
    path("logout/", views.parent_logout, name="parent_logout"),
    path("parent-access/", views.parent_access, name="parent_access"),
    path("security-settings/", views.security_settings, name="security_settings"),

    path("forgot-password/", auth_views.PasswordResetView.as_view(
        template_name="accounts/forgotPassword.html",
        email_template_name="accounts/passwordResetEmail.html",
        subject_template_name="accounts/passwordResetSubject.txt",
        success_url="/accounts/forgot-password/done/"
    ), name="password_reset"),

    path("forgot-password/done/", auth_views.PasswordResetDoneView.as_view(
        template_name="accounts/passwordResetDone.html"
    ), name="password_reset_done"),

    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="accounts/passwordResetConfirm.html"
    ), name="password_reset_confirm"),

    path("reset/complete/", auth_views.PasswordResetCompleteView.as_view(
        template_name="accounts/passwordResetComplete.html"
    ), name="password_reset_complete"),

    path("children/", views.child_profiles, name="child_profiles"),
    path("children/add/", views.add_child, name="add_child"),
    path("children/archive/<int:child_id>/", views.archive_child, name="archive_child"),
    path("children/restore/<int:child_id>/", views.restore_child, name="restore_child"),
    path("children/select/<int:child_id>/", views.select_child, name="select_child"),
    path("children/settings/", views.child_settings, name="child_settings"),
]
