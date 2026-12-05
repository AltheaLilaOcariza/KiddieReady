
from django.urls import path
from . import views

urlpatterns = [
    path(
        "story/<int:story_id>/start/",
        views.start_reading_session,
        name="start_reading_session"
    ),

    path(
        "story/<int:story_id>/attempt/save/",
        views.save_reading_attempt,
        name="save_reading_attempt"
    ),

    path(
        "story/<int:story_id>/assistance/save/",
        views.save_reading_assistance,
        name="save_reading_assistance"
    ),

    path(
        "story/<int:story_id>/complete/",
        views.complete_reading_session,
        name="complete_reading_session"
    ),

    path(
        "report/",
        views.reading_report,
        name="reading_report"
    ),
]
