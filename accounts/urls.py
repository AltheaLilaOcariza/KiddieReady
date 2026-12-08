from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.parent_login, name="parent_login"),
    path("logout/", views.parent_logout, name="parent_logout"),
    path("parent-access/", views.parent_access, name="parent_access"),
    path("security-settings/", views.security_settings, name="security_settings"),

    path("forgot-password/",views.forgot_password, name="password_reset"),

    path("children/", views.child_profiles, name="child_profiles"),
    path("children/add/", views.add_child, name="add_child"),
    path("children/verify-add-pin/", views.verify_add_child_pin, name="verify_add_child_pin"),
    path("children/archive/<int:child_id>/", views.archive_child, name="archive_child"),
    path("children/restore/<int:child_id>/", views.restore_child, name="restore_child"),
    path("children/select/<int:child_id>/", views.select_child, name="select_child"),
    path("children/settings/", views.child_settings, name="child_settings"),
]
