"""
Import movies from TMDB into the Movie table.

Examples:
    python manage.py import_movies                          # popular, page 1
    python manage.py import_movies --category top_rated --pages 3
    python manage.py import_movies --search "inception"

Needs TMDB_API_KEY in your environment or .env file.
Re-running is safe: movies are matched on tmdb_id and updated, not duplicated.
"""
import time

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from Core.models import Movie

API = "https://api.themoviedb.org/3"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"
CATEGORIES = ["popular", "top_rated", "now_playing", "upcoming"]


class Command(BaseCommand):
    help = "Import movies from TMDB (popular, top_rated, now_playing, upcoming, or a search)."

    def add_arguments(self, parser):
        parser.add_argument("--category", choices=CATEGORIES, default="popular")
        parser.add_argument("--pages", type=int, default=1,
                            help="Pages to fetch, 20 movies per page (default 1)")
        parser.add_argument("--search", type=str, default="",
                            help="Import movies matching this title instead of a category")

    # ---------- TMDB calls ----------

    def make_session(self):
        """A requests session that retries dropped connections and busy servers."""
        retry = Retry(
            total=5,
            connect=5,
            read=3,
            backoff_factor=1.5,          # waits 0s, 1.5s, 3s, 6s, ... between tries
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        session = requests.Session()
        session.mount("https://", HTTPAdapter(max_retries=retry))
        return session

    def get(self, path, **params):
        key = settings.TMDB_API_KEY
        headers = {}
        # A v4 "Read Access Token" is a long JWT starting with "eyJ".
        # A v3 "API Key" is a short hex string sent as a query parameter.
        if key.startswith("eyJ"):
            headers["Authorization"] = f"Bearer {key}"
        else:
            params["api_key"] = key

        response = self.session.get(f"{API}{path}", params=params,
                                    headers=headers, timeout=20)
        if response.status_code == 401:
            raise CommandError("TMDB rejected the key (401). Check TMDB_API_KEY.")
        response.raise_for_status()
        return response.json()

    def pick_trailer(self, videos):
        """Return a YouTube *embed* URL for the best trailer, or ''."""
        results = [v for v in videos.get("results", []) if v.get("site") == "YouTube"]
        trailers = [v for v in results if v.get("type") == "Trailer"]
        # Prefer official trailers, then any trailer, then any YouTube video.
        for pool in ([v for v in trailers if v.get("official")], trailers, results):
            if pool:
                return f"https://www.youtube.com/embed/{pool[0]['key']}"
        return ""

    # ---------- Main ----------

    def handle(self, *args, **options):
        if not getattr(settings, "TMDB_API_KEY", ""):
            raise CommandError(
                "TMDB_API_KEY is not set. Put it in a .env file next to manage.py "
                "(TMDB_API_KEY=your_key) and try again."
            )

        self.session = self.make_session()
        created = updated = skipped = 0

        for page in range(1, options["pages"] + 1):
            try:
                if options["search"]:
                    data = self.get("/search/movie", query=options["search"], page=page)
                else:
                    data = self.get(f"/movie/{options['category']}", page=page)
            except requests.RequestException:
                raise CommandError(
                    "Could not reach TMDB (the connection keeps getting reset). "
                    "This is a network problem, not a code problem. Try a different "
                    "network (mobile hotspot), change DNS to 1.1.1.1, or use a VPN/WARP, "
                    "then run the command again."
                )

            if page > data.get("total_pages", 1):
                break

            for item in data.get("results", []):
                try:
                    # One call gives runtime, genres and trailers together.
                    d = self.get(f"/movie/{item['id']}", append_to_response="videos")
                except requests.RequestException as exc:
                    self.stderr.write(f"Skipped id {item['id']}: {exc}")
                    skipped += 1
                    continue

                release = d.get("release_date") or ""
                if len(release) < 4 or not release[:4].isdigit():
                    skipped += 1          # unreleased/unknown date: model needs a year
                    continue

                genres = ", ".join(g["name"] for g in d.get("genres", []))
                poster = f"{POSTER_BASE}{d['poster_path']}" if d.get("poster_path") else ""

                _, was_created = Movie.objects.update_or_create(
                    tmdb_id=d["id"],
                    defaults={
                        "title": d["title"][:200],
                        "description": d.get("overview") or "No description available.",
                        "release_year": int(release[:4]),
                        "genre": genres[:100] or "Unknown",
                        "duration": d.get("runtime") or 0,
                        "poster": poster,
                        "trailer": self.pick_trailer(d.get("videos", {})),
                    },
                )
                created += was_created
                updated += not was_created
                self.stdout.write(f"  {'+' if was_created else '~'} {d['title']}")
                time.sleep(0.05)          # stay well under TMDB's rate limit

        self.stdout.write(self.style.SUCCESS(
            f"Done. Added {created}, updated {updated}, skipped {skipped}."
        ))