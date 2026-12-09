# aroundme

This is a platform which displays places around me of your choices.

Tell aroundme once what you like, in as much detail as you want ("restaurants → non-veg → chicken
wings"). Then, wherever you are, it recommends nearby places that fit your taste, and in **Live**
mode it alerts you while you walk or travel.

## How it works

1. **First visit, step 1**: tap categories (restaurants, cafés, museums, parks, …) to mark them
   *like* or *love*.
2. **Step 2, go deeper**, for each category you picked:
   - Food categories ask for a diet: *Anything / Vegetarian / Non-veg / Vegan*. Vegetarian and
     vegan hide non-veg dishes and exclude places known to be meat-led (steakhouses, kebab and
     fried-chicken places, or places tagged `diet:vegetarian=no`).
   - Pick specific tastes from chips (chicken wings, biryani, dosa, specialty coffee, yoga, forts, …).
   - Type your own ("hyderabadi biryani", "rooftop jazz"). It is matched against place names,
     cuisines and descriptions.
3. **Pick a location**: search a city, use 📍, or turn on **Live**.
4. **Live mode**: follows your position (browser geolocation) and re-checks after you move
   150 m or every 5 minutes, within the chosen radius (default 1 km). A strong match pops up as an
   in-page toast and, if allowed, a browser notification. Each place alerts once per session.

Preferences are stored in your browser (`localStorage`); **Edit preferences** changes them.

### Learning from your feedback

Every place has three buttons:

| Button | Effect |
| --- | --- |
| 👍 | lifts similar places (same category and cuisine) |
| 👎 | hides that place for good and lowers similar ones |
| ✅ been | marks it visited: it drops down so you see new places, and counts as a mild like |

Press a button again to undo. The **What I've learned** panel shows what the app is leaning
towards or away from, and **Reset learning** clears it. Ratings are kept in your browser only
(`aroundme.feedback.v1`); each request sends the server a small summary (per-category and
per-cuisine points plus the hidden/visited place ids), so the server stays stateless. The learned
adjustment is capped at +15 / -20 points on top of the 0-100 score, so it nudges the ranking and
never overrides your stated preferences completely.

### Ranking (`app/recommender.py`)

Score out of 100:

| Part | Max | Meaning |
| --- | --- | --- |
| Category preference | 40 | `like` = 24, `love` = 40 |
| Proximity | 25 | closer is better, 0 at the search radius |
| Data quality | 15 | website, opening hours, phone, Wikipedia/Wikidata, address |
| Specific-taste match | 30 | your dishes/keywords found in the place's cuisine tag, tags or name |
| Diet bonus | 8 | explicitly vegetarian/vegan-friendly (when you chose that diet) |
| Learned feedback | +15 / -20 | from your 👍 👎 ✅ (see above); visited places get a further -8 |

A taste match is "strong" (cuisine or tag, or name) or "loose" (e.g. a generic `chicken` cuisine
for "chicken wings", shown as *may match*). Alerts fire for strong matches scoring 60+, or any
place scoring 85+.

### What "popular" means here

The free data source (OpenStreetMap) has **no ratings or reviews**, so the app cannot say a place
is *popular for* a dish. It finds places that **serve or are named for** it, and favours well-documented,
nearby ones. Real popularity needs a review source with an API key (Google Places, Yelp, Foursquare,
TripAdvisor), which is not wired in.

### Data sources

- [Overpass API](https://overpass-api.de) for places (OpenStreetMap data), with fallback mirrors.
- [Nominatim](https://nominatim.openstreetmap.org) for city search.

No API keys. Both are free public services with usage limits, so results are cached for 10 minutes
and a "servers are busy" message appears if every mirror is at capacity. OSM coverage varies by
region: cuisine tags are sparse in some places, so a dish match depends on how well the area is mapped.

## Run it

Requires Python 3.8+. No dependencies to install.

```shell
cd app
python3 server.py 8000     # port is optional, default 8000
```

Open http://127.0.0.1:8000.

**Live mode limits.** It works while the page is open. Browsers only allow geolocation on
`localhost` or HTTPS, so using it on a phone needs the app served over HTTPS. Alerts while the
screen is off or the app is closed need a native mobile app, which this is not.

## API

| Endpoint | Purpose |
| --- | --- |
| `GET /api/categories` | taxonomy the UI renders: categories, diets, items per category |
| `GET /api/geocode?q=Berlin` | city/area name to coordinates |
| `POST /api/recommend` | body `{lat, lon, radius, prefs}`; `radius` in metres (200 to 10000) |

`prefs` example:

```json
{"categories": {"restaurant": 5, "park": 3},
 "diet": "nonveg",
 "items": {"restaurant": ["chicken_wings"]},
 "custom": {"restaurant": ["hyderabadi biryani"]},
 "learn": {"cat": {"cafe": 3}, "taste": {"pizza": 4}, "hidden": ["node/123"], "visited": ["way/456"]}}
```

`learn` is optional and is produced by the UI from your ratings; the server clamps and sanitises it.

## Layout

```
app/
  server.py        static files + JSON API (standard library only)
  recommender.py   Overpass/Nominatim calls, diet filter, scoring
  categories.py    taxonomy (category > items) and how each maps to OpenStreetMap data
  static/          index.html, app.js, style.css (Leaflet map)
Backend/           earlier Django + MongoDB prototype (locations CRUD), not used by the app
```

## Extending the taxonomy

- New category: add to `CATEGORIES` in `app/categories.py` with `(osm_key, regex)` filters.
- New taste: add an `I(...)` entry under that category in `ITEMS`, with `cuisine`, `name` and/or
  `tags` patterns. The UI picks both up automatically.
