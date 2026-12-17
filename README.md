<div align="center">

<h1>Inkpick</h1>

<p><strong>Movie, music and course discovery with a NumPy recommendation engine</strong></p>

<p>
  <a href="https://inkpick.vercel.app"><strong>Live demo → inkpick.vercel.app</strong></a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-0.135%2B-009688?style=flat-square&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/NumPy-sparse%20CSR-013243?style=flat-square&logo=numpy&logoColor=white"/>
  <img src="https://img.shields.io/badge/Frontend-vanilla%20JS-F7DF1E?style=flat-square&logo=javascript&logoColor=black"/>
  <img src="https://img.shields.io/badge/Deploy-Vercel-000000?style=flat-square&logo=vercel&logoColor=white"/>
  <a href="https://github.com/MayankParashar28/inkpick/actions/workflows/tests.yml"><img src="https://github.com/MayankParashar28/inkpick/actions/workflows/tests.yml/badge.svg"/></a>
</p>

<p>
  <a href="#features">Features</a> •
  <a href="#how-recommendations-work">How it works</a> •
  <a href="#data">Data</a> •
  <a href="#getting-started">Getting started</a> •
  <a href="#api-reference">API</a> •
  <a href="#deployment">Deployment</a>
</p>

<img src="docs/screenshot.jpg" alt="Inkpick songs tab: pick of the day, filters and the mood mixer" width="860"/>

</div>

---

## Overview

Inkpick recommends **movies, songs and courses**. Each item gets a "More like this" list with the actual similarity score and a plain-English reason for every pick.

- **Engine:** TF-IDF cosine similarity over sparse matrices in plain NumPy. Serving needs no SciPy or scikit-learn.
- **Backend:** FastAPI. **Frontend:** vanilla JavaScript with no build step, in a hand-drawn "sketchbook" style, with a 3D robot mascot.
- **Live data:** the bundled datasets end in 2023, so newer movies come from TMDB and newer songs from Spotify or Apple's public charts.

---

## Features

**Discover**
- ✨ **More like this** on every item, with *"Why this pick?"*: shared genres, same franchise or era, same artist, similar tempo/energy, shared title words
- 🔎 **Live search suggestions** as you type, plus a "did you mean" suggestion when nothing matches
- 🎲 **Surprise me:** a random pick from the current tab
- 📅 **Pick of the day:** changes daily, same for everyone

**Movies**
- 🆕 **Trending / Now Playing / Upcoming** and a "New in cinemas" row, live from TMDB
- 🎞️ **Trailers** play inside the movie page
- Search also finds films newer than the catalog

**Songs**
- 🎧 **New releases:** from Spotify, or free from Apple's top-songs chart when Spotify isn't available
- ▶️ **30-second previews** for songs from Apple
- 🎨 **Real album covers**
- 🎚️ **Mood mixer:** find songs by energy, danceability and tempo, or pick Chill / Focus / Workout / Party

**Courses**
- 3,678 Udemy courses with real enrollment numbers (students, reviews, lectures) and 4 verified YouTube courses

**Personal**
- 📒 **My Sketchbook:** save anything with ♡; it's kept in your browser
- 💡 **Because you saved…:** a row of picks based on your latest save
- 🔗 **Shareable links** for every item, e.g. `/#/movies/1`
- 🖍️ **Chalkboard dark mode:** follows your system, or toggle it

---

## How recommendations work

### Content-based (all tabs)

Item profiles are **TF-IDF** vectors built offline:

| Tab | What the vector is built from | Built by |
|-----|-------------------------------|----------|
| Movies | title + genres (weighted ×3) + MovieLens user tags | `process.ipynb` |
| Songs | song name + artists + album (text only) | `scripts/process_music.py` |
| Courses | words in the course title, within the same category/platform | computed at request time |

The vectors are L2-normalised, so a sparse dot product gives the true cosine similarity:

```
similarity(q, i) = q · i      (‖q‖ = ‖i‖ = 1)
```

The `similarity` the API returns is that cosine, unmodified. For courses it is the share of the seed title's words that the other course shares. Ties are broken by enrollment.

Tempo, energy and danceability come from the song dataset. They power the mood mixer and the "why" reasons, but not song similarity.

### Collaborative filtering (movies, optional)

"People who liked X also liked Y": MovieLens ratings, centred per user, are factorised with truncated SVD, and movies are compared by the cosine of their factors. Train it once from any MovieLens `ratings.csv`:

```bash
pip install -r scripts/requirements-train.txt
python scripts/train_collab.py --ratings path/to/ratings.csv
```

This writes `models/collab_factors.npy` and `models/collab_movie_ids.npy` (plain NumPy, no pickle). Once they exist, `GET /api/v1/health` reports `"collaborative_model": true`.

**Not trained in this repository yet.** Until it is, hybrid mode is content-only, and `mode=collaborative` returns a fixed list of well-known films with no score.

### Hybrid blend

```
score(i) = α · content(i) + (1 − α) · collaborative(i)
```

`α` comes from `INKPICK_HYBRID_ALPHA` (default `0.65`). Movies the collaborative model has never seen use content scores only.

### Search

- **Movie titles:** exact matches rank first, then titles that start with the query, then any other match. Within each group, the movies with the most user tags come first.
- **Articles:** MovieLens writes titles like "Matrix, The", and these are matched too.
- **Typos:** when nothing matches, Python's `difflib` suggests the closest title ("Inceptoin" → *Inception (2010)*).

### Live data

| Need | Source | Key needed | IDs it uses |
|------|--------|------------|-------------|
| Movie posters, overviews, trailers, new releases, newer-film search | TMDB | `TMDB_API_KEY` | catalog id, or `t<tmdbId>` for films not in the catalog |
| New songs, newer-song search | Spotify Web API | `SPOTIFY_CLIENT_ID` + `SECRET` (owner needs Premium) | Spotify track id |
| …or, when Spotify is unavailable | Apple top-songs chart + iTunes Search | none | `it<trackId>` |
| Album covers for catalog songs | Spotify oEmbed | none | Spotify track id |

Live responses are cached in memory for a few hours, and a stale copy is served if the service fails.

---

## Data

| Catalog | Source | Items | Notes |
|---------|--------|-------|-------|
| Movies | [MovieLens](https://grouplens.org/datasets/movielens/) (titles, genres, user tags) + [TMDB](https://www.themoviedb.org/) ids | 87,585 | releases up to mid-2023; 87,461 have a TMDB id |
| Songs | [Spotify tracks dataset](https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset) (name, artists, album, tempo, energy, danceability) | 89,741 | no release dates |
| Courses | [Kaggle "Udemy Courses"](https://www.kaggle.com/datasets/andrewmvd/udemy-courses) + 4 YouTube videos | 3,682 | Udemy figures are a 2017 snapshot |

**What the data doesn't contain, so the app never shows it:**
- song release years
- course star ratings
- Udemy instructor names and course images

Courses show student, review and lecture counts instead, and a drawn placeholder instead of a stock photo. Catalog songs show no year.

**Scripts to rebuild or check the data:**
- `scripts/enrich_udemy_stats.py`: adds the Udemy enrollment numbers
- `scripts/verify_youtube_courses.py`: checks every YouTube course against YouTube and uses its real title and channel
- `scripts/process_music.py`: builds the song TF-IDF matrix
- `scripts/train_collab.py`: trains the collaborative model

---

## Getting started

Requires **Python 3.12+**.

```bash
git clone https://github.com/MayankParashar28/inkpick.git
cd inkpick
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # optional: add API keys
uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000** for the app, or **http://localhost:8000/docs** for interactive API docs.

Everything works without keys. TMDB, Spotify and iTunes only add posters, trailers and newer releases.

### Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

71 tests cover every endpoint, the engines, and checks that invented data (ratings, placeholder names, inflated scores, fake years) can't come back. External APIs are mocked, so the tests never call TMDB, Spotify or Apple. GitHub Actions runs them, plus a JavaScript syntax check, on every push and pull request.

---

## API reference

All endpoints are under `/api/v1`. `{domain}` is `movies`, `songs` or `courses`. `limit` accepts `1–50`.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/discover/{domain}?limit=24&offset=0` | Page through the catalog |
| `GET` | `/search/{domain}?q=…&limit=24` | Search titles/artists (genre names work for movies); includes live results and a "did you mean" suggestion |
| `GET` | `/suggest/{domain}?q=toy` | Type-ahead titles, prefix matches first |
| `GET` | `/recommend/{domain}/{item_id}?limit=12&genre=…` | Similar items, with `similarity` and `reasons` |
| `GET` | `/movies/recommend/{movie_id}?mode=hybrid` | `content`, `collaborative` or `hybrid` |
| `GET` | `/item/{domain}/{item_id}` | One item (powers shareable links); accepts `t…` and `it…` ids |
| `GET` | `/surprise/{domain}` | One random item |
| `GET` | `/songs/mood?energy=0.8&danceability=0.7&tempo=128` | Songs closest to a target mood (every parameter optional) |
| `GET` | `/songs/fresh` | New songs; `source` says whether they came from `spotify` or `itunes` |
| `POST` | `/songs/covers` | `{"ids": ["<spotifyId>", …]}` → cover URLs for up to 50 tracks |
| `GET` | `/movies/fresh?list=now_playing` | `trending`, `now_playing`, `upcoming` or `popular` (TMDB) |
| `GET` | `/movies/{tmdb_id}/trailer` | Best official YouTube trailer, or `null` |
| `GET` | `/tmdb/movie/{tmdb_id}` | TMDB details through the server (keeps the key private) |
| `POST` | `/tmdb/batch` | `{"ids": [862, 8844]}` → details for up to 50 movies |
| `GET` | `/categories` | Active domains |
| `GET` | `/health` | Status, and which integrations are configured or failing |

**Example**

```bash
curl "https://inkpick.vercel.app/api/v1/recommend/movies/1?limit=1"
```

```json
{
  "recommendations": [
    {
      "movieId": 3114,
      "title": "Toy Story 2 (1999)",
      "genres": ["Adventure", "Animation", "Children", "Comedy", "Fantasy"],
      "releaseYear": 1999,
      "tmdbId": 863,
      "similarity": 0.8443,
      "mode": "hybrid",
      "reasons": ["Both Adventure + Animation + Children", "Same franchise", "Same era (1990s)"]
    }
  ],
  "category": "movies"
}
```

`GET /health` on the live site returns, for example:

```json
{
  "status": "ok",
  "categories": ["movies", "songs", "courses"],
  "tmdb_configured": true,
  "spotify_configured": true,
  "spotify_error": "…Forbidden…",
  "itunes_fallback": true,
  "collaborative_model": false
}
```

---

## Architecture

```
 Browser — vanilla JS · CSS · <model-viewer> mascot (lazy-loaded)
    │  REST (JSON)
    ▼
 FastAPI (main.py) — validation · gzip · cache headers
    │
    ├── Registry → cinema_service ── movie_recommender (TF-IDF)
    │                │                collab_recommender (SVD, optional)
    │                │                hybrid_recommender (α blend)
    │              audio_service ─── music_recommender (TF-IDF + mood mixer)
    │              edu_service ───── course_recommender (title overlap)
    │
    └── Live data → tmdb.py · live_movies.py           (TMDB)
                    spotify.py · itunes.py · live_songs.py
                    song_covers.py                      (Spotify oEmbed)
```

```
inkpick/
├── main.py              # FastAPI app: routes, cache headers, startup
├── modules/             # Recommendation engines + sparse-math helpers
├── services/            # Domain services and external APIs (TMDB, Spotify, iTunes)
├── models/              # TF-IDF CSR arrays, TMDB metadata cache, song-cover cache
├── processed/           # Catalog CSVs (movies, songs, courses, MovieLens→TMDB links)
├── scripts/             # Offline data builders and checks
├── static/              # index.html, js/app.js, css/, vendor/ (model-viewer), assets/
├── tests/               # pytest suite
├── docs/                # README screenshot
├── vercel.json · Procfile
└── requirements.txt · requirements-dev.txt
```

**Why NumPy for serving:** the TF-IDF matrices are stored as raw CSR arrays (`data`, `indices`, `indptr`), and similarity is one sparse dot product. SciPy and scikit-learn are only needed offline, which keeps the deployment small.

---

## Performance

Measured server-side: in-process, excluding network and TMDB calls, 200 random items per row after warm-up, on a 4-CPU Linux container.

| Request | p50 | p95 | p99 |
|---------|-----|-----|-----|
| Movie recommendations (87,585 movies) | 29 ms | 32 ms | 36 ms |
| Song recommendations (89,741 songs) | 8 ms | 10 ms | 10 ms |
| Course recommendations (3,682 courses) | 5 ms | 6 ms | 6 ms |
| Movie title search | 20 ms | 25 ms | 28 ms |

Real response times are higher because they include network latency, plus TMDB lookups for movies whose details aren't cached yet.

---

## Deployment

The live app runs on **Vercel**, configured in `vercel.json`. To deploy your own copy:

1. Import the repository in Vercel.
2. Add environment variables (optional, see below).
3. Deploy, then open `/api/v1/health` to check which integrations are active.

A `Procfile` (`web: uvicorn main:app --host 0.0.0.0 --port $PORT`) is included for Render, Railway or Heroku.

### Environment variables

All optional. See `.env.example`.

| Variable | Default | Purpose |
|----------|---------|---------|
| `TMDB_API_KEY` | — | Posters, overviews, trailers, new movies. Without it, only the ~3,100 movies in the bundled cache have posters, and trailers fall back to a YouTube search. [Get a free key](https://www.themoviedb.org/settings/api) |
| `TMDB_BASE_URL` | `https://api.themoviedb.org/3` | Override the TMDB API address |
| `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` | — | New songs and song search from Spotify. ⚠️ Spotify only answers when the **app owner's account has Premium**; otherwise `/health` shows the reason in `spotify_error` and Apple's charts are used instead |
| `SPOTIFY_MARKET` | `IN` | Country for Spotify results |
| `INKPICK_COUNTRY` | `SPOTIFY_MARKET` | Country for Apple's chart and iTunes search |
| `ITUNES_FALLBACK` | `1` | `0` turns off the Apple/iTunes fallback |
| `INKPICK_HYBRID_ALPHA` | `0.65` | Content weight in the hybrid blend (1 = content only) |
| `INTERNAL_SECRET_TOKEN` | — | Protects the internal `POST /api/v1/metadata/cache` endpoint |

---

## Roadmap

- [x] Collaborative-filtering pipeline (truncated SVD) and hybrid blend
- [ ] Train and ship the collaborative model on MovieLens ratings
- [ ] "Where to watch" streaming providers (TMDB)
- [ ] Songs from a movie's soundtrack on its page
- [ ] Like/dislike buttons that personalise recommendations

---

## Credits

- **TMDB:** movie metadata, posters and trailers. *This product uses the TMDB API but is not endorsed or certified by TMDB.*
- **MovieLens:** movie catalog and tags, from GroupLens Research, University of Minnesota (F. M. Harper and J. A. Konstan, 2015, *The MovieLens Datasets: History and Context*).
- **Spotify** and **Apple Music / iTunes:** song data, album art and previews. Trademarks belong to their owners.
- **Udemy Courses** dataset on Kaggle; **YouTube** for the video courses.
- **3D mascot:** `RobotExpressive.glb` by Tomás Laulhé (CC0), shown with Google's [`<model-viewer>`](https://modelviewer.dev/) (Apache-2.0). See `static/vendor/README.md`.

## License

No license file has been added yet, so default copyright applies. Add a `LICENSE` file (for example MIT) if you want others to reuse the code.

---

<div align="center">
  <sub>Built by <a href="https://github.com/MayankParashar28">Mayank Parashar</a> · SRMIST Ghaziabad</sub>
</div>
