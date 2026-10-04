from django.shortcuts import render,get_object_or_404,redirect
from .models import Movie, Review
from .forms import ReviewForm
from django.views import View

def home(request):
    movies = Movie.objects.all()

    return render(request, 'home.html', {
        'movies': movies
    })

def movies(request):
    movies = Movie.objects.all()

    return render(request, 'movies.html', {
        'movies': movies
    })
class MovieListView(View):

    def get(self, request):
        movies = Movie.objects.all()

        return render(request, 'movies.html', {
            'movies': movies
        })

def search_movies(request):
    query = request.GET.get('q')
    genre = request.GET.get('genre')

    movies = Movie.objects.all()

    if query:
        movies = movies.filter(title__icontains=query)

    if genre:
        movies = movies.filter(genre__icontains=genre)

    genres = Movie.objects.values_list('genre', flat=True).distinct()

    return render(request, 'search.html', {
        'movies': movies,
        'query': query,
        'genre': genre,
        'genres': genres
    })

def movie_detail(request, id):
    movie = get_object_or_404(Movie, id=id)
    reviews = movie.reviews.all()

    return render(request, 'movie_detail.html', {
        'movie': movie,
        'reviews': reviews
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