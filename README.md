# CineVault

A Netflix-style movie website built with Python and Django. Browse movies, search by title and genre, watch trailers, and post reviews. No account and no payment needed.

The site displays as **Cinevalut** in the browser. Movie data comes from [TMDB](https://www.themoviedb.org/).

> This product uses the TMDB API but is not endorsed or certified by TMDB.

## Features

- Home page with a featured movie and a grid of all movies
- Movie list page, sorted by title
- Search by title with a genre filter
- Automatic TMDB import: if a search finds nothing locally, the top matches are fetched from TMDB and saved
- Movie detail page with poster, genre, year, duration, description and average rating
- Embedded YouTube trailers
- Add, edit and delete reviews (rating 1 to 5)
- Django admin for managing movies and reviews
- Bulk import command for TMDB categories

## Tech stack

- Python 3.14
- Django 6.1
- SQLite
- Requests and python-dotenv
- Plain CSS (no framework)

## Project structure

```
CineVault/
├── CineVault.slnx
└── CineVault/
    ├── manage.py
    ├── requirements.txt
    ├── CineVault/               # project settings, urls, wsgi
    └── Core/                    # main app
        ├── models.py            # Movie, Review
        ├── views.py
        ├── urls.py
        ├── forms.py             # ReviewForm
        ├── tmdb.py              # TMDB helper used by the search page
        ├── management/commands/import_movies.py
        ├── templates/
        └── static/core/css/style.css
```

## Getting started

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/DREAMVASANTH/CineVault.git
cd CineVault/CineVault

python -m venv env
# Windows
env\Scripts\activate
# macOS / Linux
source env/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Add your TMDB API key

Get a free key from your TMDB account settings, then create a `.env` file next to `manage.py`:

```
TMDB_API_KEY=your_key_here
```

Both the v3 API key and the v4 Read Access Token work. Without a key the site still runs, but TMDB import and auto-import on search are disabled.

### 4. Set up the database

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 5. Import some movies (optional)

```bash
python manage.py import_movies
```

### 6. Run the server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser. The admin panel is at http://127.0.0.1:8000/admin/.

## Importing movies from TMDB

```bash
python manage.py import_movies                              # popular, page 1
python manage.py import_movies --category top_rated --pages 3
python manage.py import_movies --search "inception"
```

| Option       | Description                                                         |
|--------------|---------------------------------------------------------------------|
| `--category` | `popular` (default), `top_rated`, `now_playing` or `upcoming`       |
| `--pages`    | Number of pages to fetch, 20 movies per page (default 1)            |
| `--search`   | Import movies matching a title instead of a category                |

Re-running is safe. Movies are matched on `tmdb_id` and updated, not duplicated.

## Pages

| URL                          | Description                         |
|------------------------------|-------------------------------------|
| `/`                          | Home with featured movie            |
| `/movies/`                   | All movies                          |
| `/search/?q=...&genre=...`   | Search and genre filter             |
| `/movie/<id>/`               | Movie details, trailer and reviews  |
| `/movie/<id>/review/add/`    | Write a review                      |
| `/review/<id>/edit/`         | Edit a review                       |
| `/review/<id>/delete/`       | Delete a review                     |
| `/about/`                    | About page                          |
| `/admin/`                    | Django admin                        |

## Data model

**Movie**: `tmdb_id` (optional, unique), `title`, `description`, `release_year`, `genre`, `duration`, `poster`, `trailer`, `created_at`

**Review**: `movie` (foreign key), `name`, `rating` (1 to 5), `comment`, `created_at`

## Known limitations

- There are no user accounts, so anyone can edit or delete any review.
- TMDB lookups from the search page are rate limited (each query once an hour, 10 lookups per IP per hour) using Django's local-memory cache, which resets when the server restarts.
- `DEBUG` and `SECRET_KEY` are set for development. Change both before deploying.

## Roadmap

- User accounts and review ownership
- Watchlists
- Pagination
- Deployment settings

## Credits

- Movie data and images from [TMDB](https://www.themoviedb.org/)
- Fonts: Barlow and Barlow Condensed (Google Fonts)

Built as a learning project, just for fun.
