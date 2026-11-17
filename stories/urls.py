
from django.urls import path
from . import views

urlpatterns = [
    path('add/', views.add_book, name='add_book'),
    path('<int:story_id>/edit/', views.edit_book, name='edit_book'),
    path('<int:story_id>/delete/', views.delete_book, name='delete_book'),
]
