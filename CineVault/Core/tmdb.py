"""
Small TMDB helper used by the website's search page.

search_and_import("iron man") asks TMDB for matches and saves the top few
as Movie rows (matched on tmdb_id, so nothing is ever duplicated).
"""
import requests
from django.conf import settings
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .models import Movie

API = "https://api.themoviedb.org/3"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"


class TMDBError(Exception):
    """TMDB could not be reached or rejected the request."""


def _session():
    # Few retries and a short timeout: this runs while a visitor waits.
    retry = Retry(total=2, connect=2, read=1, backoff_factor=0.5,
                  status_forcelist=[429, 500, 502, 503, 504],
                  allowed_methods=["GET"])
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def _get(path, **params):
    key = settings.TMDB_API_KEY
    headers = {}
    if key.startswith("eyJ"):                 # v4 read-access token
        headers["Authorization"] = f"Bearer {key}"
    else:                                     # v3 API key
        params["api_key"] = key

    try:
        response = _session().get(f"{API}{path}", params=params,
                                  headers=headers, timeout=8)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise TMDBError(str(exc)) from exc


def _trailer_embed_url(videos):
    results = [v for v in videos.get("results", []) if v.get("site") == "YouTube"]
    trailers = [v for v in results if v.get("type") == "Trailer"]
    for pool in ([v for v in trailers if v.get("official")], trailers, results):
        if pool:
            return f"https://www.youtube.com/embed/{pool[0]['key']}"
    return ""


def import_movie(tmdb_id):
    """Fetch one movie from TMDB and save it. Returns the Movie, or None if unusable."""
    d = _get(f"/movie/{tmdb_id}", append_to_response="videos")

    release = d.get("release_date") or ""
    if len(release) < 4 or not release[:4].isdigit():
        return None                           # Movie.release_year is required

    genres = ", ".join(g["name"] for g in d.get("genres", []))
    poster = f"{POSTER_BASE}{d['poster_path']}" if d.get("poster_path") else ""

    movie, _ = Movie.objects.update_or_create(
        tmdb_id=d["id"],
        defaults={
            "title": d["title"][:200],
            "description": d.get("overview") or "No description available.",
            "release_year": int(release[:4]),
            "genre": genres[:100] or "Unknown",
            "duration": d.get("runtime") or 0,
            "poster": poster,
            "trailer": _trailer_embed_url(d.get("videos", {})),
        },
    )
    return movie


def search_and_import(query, limit=5):
    """Search TMDB for `query` and save the top `limit` matches. Returns a list of Movies."""
    data = _get("/search/movie", query=query)
    saved = []
    for item in data.get("results", [])[:limit]:
        try:
            movie = import_movie(item["id"])
        except TMDBError:
            continue                          # skip one bad movie, keep the rest
        if movie:
            saved.append(movie)
    return saved