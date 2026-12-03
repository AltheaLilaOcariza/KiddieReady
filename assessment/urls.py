from django.urls import path

from . import views

urlpatterns = [
    path('<int:story_id>/', views.assessment_quiz, name='assessment_quiz'),
    path('result/<int:attempt_id>/', views.assessment_result, name='assessment_result'),
]
