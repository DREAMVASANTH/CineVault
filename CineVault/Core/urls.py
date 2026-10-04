from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('movies/', views.MovieListView.as_view(), name='movies'),
    path('search/', views.search_movies, name='search_movies'),
    path('movie/<int:id>/', views.movie_detail, name='movie_detail'),

    path('movie/<int:id>/review/add/', views.add_review, name='add_review'),

    path('review/<int:id>/edit/', views.edit_review, name='edit_review'),
    path('review/<int:id>/delete/', views.delete_review, name='delete_review'),
    path('about/', views.about, name='about'),
]
