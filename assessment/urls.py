from django.urls import path

from . import views

urlpatterns = [
    path('<int:story_id>/', views.assessment_quiz, name='assessment_quiz'),
]
