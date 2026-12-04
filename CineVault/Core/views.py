import hashlib

from django.conf import settings
from django.core.cache import cache
from django.db.models import Avg
from django.shortcuts import render, get_object_or_404, redirect
from django.views import View

from . import tmdb
from .forms import ReviewForm
from .models import Movie, Review


def movies_with_ratings():
    """All movies, each with an avg_rating (None if no reviews yet)."""
    return Movie.objects.annotate(avg_rating=Avg('reviews__rating'))


def import_from_tmdb(request, query):
    """
    Called when a search finds nothing locally. Asks TMDB and saves the top matches.
    Returns (list_of_movie_ids, tmdb_unreachable).

    Guards: each query is tried at most once an hour, and each visitor (IP)
    gets at most 10 TMDB lookups an hour, so strangers can't hammer the API.
    """
    if not settings.TMDB_API_KEY:
        return [], False

    query_key = "tmdb-q:" + hashlib.md5(query.lower().encode()).hexdigest()
    ip_key = "tmdb-ip:" + request.META.get('REMOTE_ADDR', 'unknown')

    if cache.get(query_key):
        return [], False
    lookups = cache.get(ip_key, 0)
    if lookups >= 10:
        return [], False

    cache.set(ip_key, lookups + 1, 3600)
    cache.set(query_key, True, 3600)

    try:
        movies = tmdb.search_and_import(query)
    except tmdb.TMDBError:
        cache.delete(query_key)          # network problem: allow a retry soon
        return [], True

    return [m.id for m in movies], False


def home(request):
    movies = movies_with_ratings().order_by('-created_at')

    return render(request, 'home.html', {
        'featured': movies.first(),
        'movies': movies,
    })


class MovieListView(View):

    def get(self, request):
        movies = movies_with_ratings().order_by('title')

        return render(request, 'movies.html', {
            'movies': movies
        })


def search_movies(request):
    query = request.GET.get('q', '').strip()
    genre = request.GET.get('genre', '').strip()

    movies = movies_with_ratings().order_by('title')

    if query:
        movies = movies.filter(title__icontains=query)

    if genre:
        movies = movies.filter(genre__icontains=genre)

    imported = 0
    tmdb_error = False
    if query and not genre and not movies.exists():
        new_ids, tmdb_error = import_from_tmdb(request, query)
        if new_ids:
            imported = len(new_ids)
            movies = movies_with_ratings().filter(id__in=new_ids).order_by('title')

    # Imported movies store several genres in one field ("Action, Drama"),
    # so split them to get one dropdown entry per genre.
    raw_genres = Movie.objects.values_list('genre', flat=True)
    names = sorted({g.strip() for value in raw_genres
                    for g in value.split(',') if g.strip()})
    # 'selected' is worked out here so the template needs no == comparison.
    genres = [{'name': n, 'selected': n == genre} for n in names]

    return render(request, 'search.html', {
        'movies': movies,
        'query': query,
        'genre': genre,
        'genres': genres,
        'imported': imported,
        'tmdb_error': tmdb_error,
    })


def movie_detail(request, id):
    movie = get_object_or_404(Movie, id=id)
    reviews = movie.reviews.order_by('-created_at')
    avg_rating = reviews.aggregate(avg=Avg('rating'))['avg']

    return render(request, 'movie_detail.html', {
        'movie': movie,
        'reviews': reviews,
        'avg_rating': avg_rating,
    })


def add_review(request, id):
    movie = get_object_or_404(Movie, id=id)

    if request.method == 'POST':
        form = ReviewForm(request.POST)

        if form.is_valid():
            review = form.save(commit=False)
            review.movie = movie
            review.save()

            return redirect('movie_detail', id=movie.id)

    else:
        form = ReviewForm()

    return render(request, 'add_review.html', {
        'form': form,
        'movie': movie
    })


def edit_review(request, id):
    review = get_object_or_404(Review, id=id)

    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)

        if form.is_valid():
            form.save()
            return redirect('movie_detail', id=review.movie.id)

    else:
        form = ReviewForm(instance=review)

    return render(request, 'edit_review.html', {
        'form': form,
        'review': review
    })


def delete_review(request, id):
    review = get_object_or_404(Review, id=id)
    movie_id = review.movie.id

    if request.method == 'POST':
        review.delete()
        return redirect('movie_detail', id=movie_id)

    return render(request, 'delete_review.html', {
        'review': review
    })


def about(request):
    return render(request, 'about.html')