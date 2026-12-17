<div align="center">

<h1> Inkpick</h1>

<p><strong>Movie, music and course discovery with a NumPy recommendation engine</strong></p>

<p>
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-Async-009688?style=flat-square&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/NumPy-CSR%20Inference-013243?style=flat-square&logo=numpy&logoColor=white"/>
  <img src="https://img.shields.io/badge/Frontend-Vanilla%20ES6%2B-F7DF1E?style=flat-square&logo=javascript&logoColor=black"/>
  <img src="https://img.shields.io/badge/Deploy-Vercel-000000?style=flat-square&logo=vercel&logoColor=white"/>
</p>

<p>
  <a href="#architecture">Architecture</a> •
  <a href="#recommendation-methodology">Methodology</a> •
  <a href="#api-reference">API</a> •
  <a href="#installation">Installation</a> •
  <a href="#deployment">Deployment</a>
</p>

</div>

---

## Overview

Inkpick recommends movies, songs and courses. Recommendations are computed with TF-IDF cosine similarity over sparse matrices in plain NumPy (no SciPy or scikit-learn needed to serve), behind a FastAPI backend and a no-build vanilla JS frontend. Newer movies and songs than the datasets contain come live from TMDB, Spotify or Apple's public charts.

**Catalogs**
| Domain | Source | Items | Covers |
|--------|--------|-------|--------|
| Movies | [MovieLens](https://grouplens.org/datasets/movielens/) (titles, genres, user tags) + TMDB metadata | 87,585 | releases up to mid-2023; newer titles live from TMDB |
| Songs | Spotify tracks dataset (name, artists, album, tempo, energy, danceability) | 89,741 | releases up to 2023; newer songs live from Spotify or Apple's charts |
| Courses | [Kaggle "Udemy Courses"](https://www.kaggle.com/datasets/andrewmvd/udemy-courses) (2017 snapshot) + 4 YouTube videos verified via YouTube oEmbed | 3,682 | Udemy figures are from 2017 |

**What the data does *not* contain** (so the app never shows it): course star ratings, Udemy instructor names, Udemy course images. Course cards show real student, review and lecture counts instead, and a drawn placeholder instead of a stock photo.

**Highlights**
- ✨ **More like this** on every item, with a plain-English *“Why this pick?”* (shared genres, same era/franchise, same artist, similar tempo/energy, shared course topics)
- 📒 **My Sketchbook**: tap ♡ to save movies, songs and courses (kept in your browser)
- 🔗 **Shareable links**: every item has its own URL, e.g. `/#/movies/1`, `/#/songs/<spotifyId>`
- 🎧 **New songs every week** from Spotify, or free from Apple's charts (no key), with ▶ 30-second previews
- 🎨 **Real album covers** for songs via Spotify's public oEmbed (no API key; the first ~1,200 ship pre-cached in `models/song_covers.json`)
- 🎚️ **Mood mixer**: find songs by energy, danceability and tempo, or pick Chill / Focus / Workout / Party
- 🆕 **New releases, live from TMDB**: the MovieLens catalog ends in 2023, so Trending / Now Playing / Upcoming, a "New in cinemas" row and search for newer films come straight from TMDB (needs `TMDB_API_KEY`)
- 🎲 **Surprise me**: a random pick from the current category
- 🔎 **Live search suggestions** as you type (arrow keys + Enter)
- 💡 **Because you saved…**: a personal row built from your latest save
- 🎞️ **Trailers** play inline in the movie view (with `TMDB_API_KEY`)
- 🖍️ **Chalkboard dark mode**: follows your system, or toggle it
- 🤖 **Sketchy**: a lit, animated 3D robot mascot, lazy-loaded so it never slows the page

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                        Client Layer                      │
│         Vanilla JS (ES6+) · WebGL Mascot · CSS3          │
└──────────────────────────┬──────────────────────────────┘
                           │  HTTP / REST
┌──────────────────────────▼──────────────────────────────┐
│                     FastAPI (Async)                      │
│             Endpoint Management · ASGI / Uvicorn         │
└──────┬──────────────┬───────────────┬───────────────────┘
       │              │               │
┌──────▼──────┐ ┌─────▼──────┐ ┌─────▼──────────────────┐
│  Content-   │ │Collaborative│ │    Fuzzy Search         │
│  Based      │ │  Filtering  │ │  difflib (Python stdlib)│
│  (TF-IDF +  │ │(Latent      │ │                         │
│  CSR Dot)   │ │ Factor)     │ │                         │
└──────┬──────┘ └─────┬──────┘ └─────────────────────────┘
       └──────┬────────┘
       ┌──────▼──────────────────────────────────────────┐
       │              Hybrid Weighted Blend               │
       │   α·content + (1−α)·collaborative · cold start   │
       └──────────────────┬──────────────────────────────┘
                          │
       ┌──────────────────▼──────────────────────────────┐
       │         Service Registry (Modular Domains)       │
       │    cinema_service · audio_service · edu_service  │
       └─────────────────────────────────────────────────┘
```

### Backend

| Component | Technology | Purpose |
|-----------|------------|---------|
| Web Framework | FastAPI (async) | High-throughput API endpoint management |
| Inference Core | NumPy CSR (custom) | Dependency-light sparse dot-product similarity |
| Data Pipeline | Pandas (vectorized) | Metadata ingestion, cleansing, and augmentation |
| Service Layer | Registry pattern | Modular, domain-decoupled recommendation services |
| Server | Uvicorn (ASGI) | Production-grade async request handling |

> **Design decision — CSR in plain NumPy:** the precomputed TF-IDF matrices are stored as raw CSR arrays (`data`, `indices`, `indptr`) and scored with NumPy, so serving needs no SciPy or scikit-learn (they are only used offline, to build the matrices and train the optional collaborative model). This keeps the deployment small.

### Frontend

| Component | Technology | Purpose |
|-----------|------------|---------|
| Runtime | Vanilla JS (ES6+) | Zero-framework, minimal parse/exec overhead |
| Styling | CSS3 Variables | Newsprint/Tactile design system, high-density grids |
| 3D Mascot | WebGL / Model-Viewer | Interactive feedback during navigation |
| Bundle | None (no bundler) | Maximum rendering speed, instant first paint |

---

## Recommendation Methodology

### 1. Content-Based Filtering

Item profiles are **TF-IDF** vectors built offline (`process.ipynb`, `scripts/process_music.py`):
- **Movies:** title + genres (weighted ×3) + MovieLens user tags
- **Songs:** song name + artists + album (text only — tempo/energy are used for the mood mixer and the "why" reasons, not for similarity)

Rows are L2-normalised, so a sparse dot product gives the true cosine similarity. The `similarity` value the API returns is that cosine, unmodified.

```
similarity(q, i) = (q · i) / (‖q‖ · ‖i‖)
```

- **Latency:** see [Performance](#performance) for measured numbers
- **Cold start:** works for any catalog item; no user history needed

### 2. Collaborative Filtering

A **latent factor model** ("people who liked X also liked Y"): user-mean-centred MovieLens ratings are factorised with truncated SVD, and movies are compared by the cosine similarity of their factors.

Train it once from any MovieLens `ratings.csv` ([ml-latest-small](https://files.grouplens.org/datasets/movielens/ml-latest-small.zip) for a quick start, ml-32m for the full model):

```bash
pip install -r scripts/requirements-train.txt
python scripts/train_collab.py --ratings path/to/ratings.csv
```

This writes `models/collab_factors.npy` and `models/collab_movie_ids.npy` (plain NumPy, no pickle). The app picks them up on its next start; `GET /api/v1/health` shows `"collaborative_model": true`. Until then a popularity fallback is used and hybrid mode is content-only.

### 3. Hybrid Interleaving

A weighted blend merges the content-based and collaborative scores. Movies the collaborative model has never seen (cold start) automatically fall back to content-only results.

```
score_hybrid(i) = α · score_cb(i) + (1 - α) · score_cf(i)
```

Where `α ∈ [0, 1]` is set by `INKPICK_HYBRID_ALPHA` (default `0.65`, content-biased).

### 4. Fuzzy Search Fallback

When a search finds nothing, Python's `difflib.get_close_matches` (Ratcliff/Obershelp similarity) suggests the closest title, e.g. "Inceptoin" → *Inception (2010)*.

---

## Project Structure

```
inkpick/
├── main.py                    # FastAPI app: routes, caching headers, startup
├── modules/                   # Recommendation engines
│   ├── movie_recommender.py   #   TF-IDF content engine (movies)
│   ├── music_recommender.py   #   TF-IDF content engine + mood mixer (songs)
│   ├── course_recommender.py  #   keyword-overlap engine (courses)
│   ├── collab_recommender.py  #   SVD item factors (optional, see above)
│   ├── hybrid_recommender.py  #   weighted content + collaborative blend
│   ├── inkpick_registry.py    #   domain → engine registry
│   └── utils.py               #   sparse scoring, parsing helpers
├── services/                  # Domain services and external APIs
│   ├── cinema_service.py · audio_service.py · edu_service.py · mapping.py
│   ├── tmdb.py · live_movies.py            # TMDB metadata, trailers, new releases
│   ├── spotify.py · itunes.py · live_songs.py · song_covers.py
├── models/                    # TF-IDF CSR arrays, metadata & cover caches
├── processed/                 # Catalog CSVs (movies, songs, courses, links)
├── scripts/                   # Offline data/model builders and checks
├── static/                    # index.html, js/app.js, css/, vendor/, assets/
├── tests/                     # pytest suite (external APIs are mocked)
├── vercel.json · Procfile     # Deployment configs
└── requirements.txt
```

---

## Installation

### Prerequisites

- Python **3.12+**
- `pip` or [`uv`](https://github.com/astral-sh/uv) (recommended)

### Quickstart

```bash
# 1. Clone the repository
git clone https://github.com/MayankParashar28/inkpick.git
cd inkpick

# 2. (Recommended) Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
# or, using uv:
uv pip install -r requirements.txt

# 4. Start the development server
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.  
Interactive docs (Swagger UI) at `http://localhost:8000/docs`.

---

## API Reference

All endpoints live under `/api/v1`. `{domain}` is one of `movies`, `songs`, `courses`.
`limit` is clamped to `1–50`. Movies that exist only on TMDB (newer than the catalog) use ids like `t693134`; they work with `/item`, `/recommend` and shareable links.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/discover/{domain}?limit=24&offset=0` | Paginated home-page feed |
| `GET` | `/search/{domain}?q=...&limit=24` | Title/artist/instructor search (genre names work for movies) with fuzzy "did you mean" fallback |
| `GET` | `/recommend/{domain}/{item_id}?limit=12&genre=...` | Similar items for one catalog item |
| `GET` | `/movies/recommend/{movie_id}?mode=hybrid&genre=...` | Movie recs with `content`, `collaborative` or `hybrid` mode |
| `GET` | `/surprise/{domain}` | 🎲 One random pick |
| `GET` | `/item/{domain}/{item_id}` | One item by ID (powers shareable links) |
| `GET` | `/songs/mood?energy=0.8&danceability=0.7&tempo=128` | 🎚️ Songs closest to a target mood (all params optional) |
| `GET` | `/suggest/{domain}?q=toy` | 🔎 Instant type-ahead titles (prefix matches first) |
| `POST` | `/songs/covers` | `{"ids": ["<spotifyId>", …]}` → album cover URLs for up to 50 tracks |
| `GET` | `/songs/fresh` | 🆕 New songs: Spotify new releases, or Apple's top-songs chart (no key) — `source` says which |
| `GET` | `/movies/fresh?list=trending` | 🆕 Live movies: `trending`, `now_playing`, `upcoming`, `popular` |
| `GET` | `/movies/{tmdb_id}/trailer` | 🎞️ Best official YouTube trailer (`null` without `TMDB_API_KEY`) |
| `GET` | `/tmdb/movie/{tmdb_id}` | Cached TMDB metadata proxy (hides the API key) |
| `POST` | `/tmdb/batch` | `{"ids": [862, 8844]}` → metadata for up to 50 movies |
| `GET` | `/health` | Status, active categories, TMDB cache size |

**Example**
```bash
curl "http://localhost:8000/api/v1/recommend/movies/1?limit=3"
```

```json
{
  "category": "movies",
  "recommendations": [
    {
      "movieId": 3114, "title": "Toy Story 2 (1999)", "tmdbId": 863, "similarity": 0.8443,
      "genres": ["Adventure", "Animation", "Children", "Comedy", "Fantasy"],
      "reasons": ["Both Adventure + Animation + Children", "Same franchise", "Same era (1990s)"]
    }
  ]
}
```

---

## Deployment

The live app runs on **Vercel** (`vercel.json`). A `Procfile` is included for platforms that use one.

### Procfile platforms (Render, Railway, Heroku)

```
# Procfile (already configured)
web: uvicorn main:app --host 0.0.0.0 --port $PORT
```

Connect the repository and set the environment variables below (all optional).

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `TMDB_API_KEY` | — | **Recommended.** Posters, overviews and trailers for the movies that have a TMDB id (about 87k). Without it only the ~3,100 cached titles have posters and trailers fall back to a YouTube search. Free key: [themoviedb.org/settings/api](https://www.themoviedb.org/settings/api) |
| `SPOTIFY_CLIENT_ID` / `SPOTIFY_CLIENT_SECRET` | — | Live new-release songs, Spotify search and "more by this artist" (song dataset ends in 2023). From [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard). ⚠️ Spotify only serves Web API requests when the **app owner's account has Premium**; otherwise `/api/v1/health` shows the reason in `spotify_error`. |
| `SPOTIFY_MARKET` | `IN` | Country used for Spotify search and new releases (also the iTunes chart country) |
| `ITUNES_FALLBACK` | `1` | Free fallback for new songs when Spotify isn't available: Apple's top-songs chart + iTunes search, with 30-second previews. `0` disables it |
| `INKPICK_HYBRID_ALPHA` | `0.65` | Content weight in hybrid blending (1 = content only) |
| `INTERNAL_SECRET_TOKEN` | — | Protects `POST /api/v1/metadata/cache` |
| `PORT` | `8000` | Server bind port (auto-set by most platforms) |

Copy `.env.example` to `.env` for local development.

**On Vercel:** Project → Settings → Environment Variables → add `TMDB_API_KEY` (Production and Preview) → redeploy. Check it worked with `GET /api/v1/health` → `"tmdb_configured": true`.

---

## Performance

Measured server-side (in-process, excluding network and TMDB calls): 200 random items per row, after warm-up, on a 4-CPU Linux container.

| Request | p50 | p95 | p99 |
|---------|-----|-----|-----|
| Movie recommendations (87,585 movies) | 29 ms | 32 ms | 36 ms |
| Song recommendations (89,741 songs) | 8 ms | 10 ms | 10 ms |
| Course recommendations (3,682 courses) | 5 ms | 6 ms | 6 ms |
| Movie title search | 20 ms | 25 ms | 28 ms |

Real-world response times are higher: they add network latency and, for movies without cached metadata, TMDB lookups.

---

## Roadmap

- [x] Trained matrix factorization model (truncated SVD) replacing CF stub
- [ ] Redis-backed inference cache for repeat queries
- [ ] Streaming SSE endpoint for real-time recommendation updates
- [ ] User session tracking for implicit feedback loop
- [ ] Docker Compose setup for local multi-service development

---

## Contributing

Pull requests are welcome. For significant changes, please open an issue first to discuss the proposed modification.

```bash
# Run with auto-reload for development
uvicorn main:app --reload --log-level debug

# Run the test suite (also runs in GitHub Actions on every push / PR)
pip install -r requirements-dev.txt
python -m pytest -q
```

---

## License

No license file has been added yet, so default copyright applies. Add a `LICENSE` file (for example MIT) if you want others to reuse the code.

---

<div align="center">
  <sub>Built by <a href="https://github.com/MayankParashar28">Mayank Parashar</a> · SRMIST Ghaziabad</sub>
</div>
