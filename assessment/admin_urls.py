from django.urls import path

from . import views


# Admin-only Comprehension Question Management URLs
urlpatterns = [
    path(
        "",
        views.admin_comprehension_list,
        name="admin_comprehension_list"
    ),
    path(
        "story/<int:story_id>/",
        views.admin_comprehension_story,
        name="admin_comprehension_story"
    ),
    path(
        "story/<int:story_id>/add/",
        views.admin_comprehension_add,
        name="admin_comprehension_add"
    ),
    path(
        "question/<int:question_id>/edit/",
        views.admin_comprehension_edit,
        name="admin_comprehension_edit"
    ),
    path(
        "question/<int:question_id>/delete/",
        views.admin_comprehension_delete,
        name="admin_comprehension_delete"
    ),
]
