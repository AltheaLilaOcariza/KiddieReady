from django.urls import path
from . import views

urlpatterns = [
    # Book Management
    path('add/', views.add_book, name='add_book'),
    path('<int:story_id>/edit/', views.edit_book, name='edit_book'),
    path('<int:story_id>/delete/', views.delete_book, name='delete_book'),

    # Story Page Management
    path('<int:story_id>/pages/', views.story_pages, name='story_pages'),
    path('<int:story_id>/pages/add/', views.add_page, name='add_page'),
    path(
        '<int:story_id>/pages/<int:page_id>/edit/',
        views.edit_page,
        name='edit_page'
    ),
    path(
        '<int:story_id>/pages/<int:page_id>/delete/',
        views.delete_page,
        name='delete_page'
    ),
]