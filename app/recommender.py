"""Fetch nearby places from OpenStreetMap and rank them against a person's preferences."""
import json
import math
import time
import urllib.parse
import urllib.request

from categories import BY_ID, ITEM_BY_ID, MEAT_ONLY, classify, match_custom, match_item, overpass_selectors

UA = "aroundme-app/1.0 (learning project)"
OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
            "https://overpass.private.coffee/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]
NOMINATIM = "https://nominatim.openstreetmap.org/search"

_cache = {}
CACHE_TTL = 600


def _http(url, data=None, timeout=40):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def geocode(query):
    params = urllib.parse.urlencode({"q": query, "format": "json", "limit": 5})
    rows = _http(f"{NOMINATIM}?{params}", timeout=15)
    return [{"name": r["display_name"], "lat": float(r["lat"]), "lon": float(r["lon"])} for r in rows]


def haversine_m(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(a))


def fetch_places(lat, lon, radius, cat_ids):
    key = (round(lat, 3), round(lon, 3), radius, tuple(sorted(cat_ids)))
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL:
        return hit[1]
    around = f"(around:{radius},{lat},{lon})"
    body = "".join(f"nwr{around}{sel}[name];" for sel in overpass_selectors(cat_ids))
    query = f"[out:json][timeout:30];({body});out center tags 600;"
    data, last_err = None, None
    for attempt in range(2):  # public mirrors are often at capacity: rotate, then retry once
        for url in OVERPASS:
            try:
                data = _http(url, data=urllib.parse.urlencode({"data": query}).encode())
                break
            except Exception as e:
                last_err = e
        if data is not None:
            break
        time.sleep(2)
    if data is None:
        raise RuntimeError(f"The OpenStreetMap place servers are busy, try again shortly ({last_err})")
    elements = data.get("elements", [])
    _cache[key] = (time.time(), elements)
    return elements


def diet_check(diet, tags):
    """(exclude, bonus, reason) for food categories. Veg/vegan exclude places known to be meat-led."""
    cuisine = (tags.get("cuisine") or "").lower()
    veg, vegan = tags.get("diet:vegetarian", ""), tags.get("diet:vegan", "")
    if diet in ("veg", "vegan"):
        if veg == "no" or (diet == "vegan" and vegan == "no") or MEAT_ONLY.search(cuisine):
            return True, 0, ""
        explicit = (vegan in ("yes", "only") or "vegan" in cuisine) if diet == "vegan" else \
            (veg in ("yes", "only") or vegan in ("yes", "only") or "vegetarian" in cuisine or "vegan" in cuisine)
        if explicit:
            return False, 8, "vegan-friendly" if diet == "vegan" else "vegetarian-friendly"
    return False, 0, ""


def score(tags, cat_weight, dist, radius, item_strengths, diet_bonus):
    """0-100: category preference 40, proximity 25, data quality 15, specific-taste match up to 30."""
    s_pref = (cat_weight / 5) * 40
    s_dist = max(0.0, 1 - dist / radius) * 25
    q = 0
    for tag, pts in (("website", 4), ("opening_hours", 3), ("phone", 2), ("wikidata", 3),
                     ("wikipedia", 2), ("image", 1), ("description", 1), ("addr:street", 1)):
        if tags.get(tag):
            q += pts
    top = sorted(item_strengths, reverse=True)
    s_item = min(30, 25 * (top[0] if top else 0) + 5 * (top[1] if len(top) > 1 else 0))
    return min(100, s_pref + s_dist + min(q, 15) + s_item + diet_bonus)


def _num_map(obj, lo=-30.0, hi=30.0, cap=200):
    """Sanitise a {key: number} map coming from the client."""
    out = {}
    if isinstance(obj, dict):
        for k, v in list(obj.items())[:cap]:
            try:
                out[str(k).lower()] = max(lo, min(hi, float(v)))
            except (TypeError, ValueError):
                pass
    return out


def _id_set(obj, cap=3000):
    return {str(x) for x in obj[:cap]} if isinstance(obj, list) else set()


def recommend(lat, lon, radius, prefs, limit=40):
    """prefs = {"categories": {id: 1-5}, "diet": "any|veg|nonveg|vegan",
                "items": {cat: [item ids]}, "custom": {cat: ["chicken wings", ...]}}"""
    weights = {c: w for c, w in prefs.get("categories", {}).items() if c in BY_ID and w > 0}
    if not weights:
        return []
    diet = prefs.get("diet", "any")
    chosen_items = prefs.get("items", {})
    custom = prefs.get("custom", {})
    order = sorted(weights, key=lambda c: -weights[c])
    learn = prefs.get("learn") if isinstance(prefs.get("learn"), dict) else {}
    hidden, visited = _id_set(learn.get("hidden")), _id_set(learn.get("visited"))
    cat_bias, taste_bias = _num_map(learn.get("cat")), _num_map(learn.get("taste"))
    results, seen = [], set()
    for el in fetch_places(lat, lon, radius, order):
        tags = el.get("tags", {})
        name = tags.get("name")
        plat = el.get("lat") or (el.get("center") or {}).get("lat")
        plon = el.get("lon") or (el.get("center") or {}).get("lon")
        if not name or plat is None:
            continue
        pid = f"{el['type']}/{el['id']}"
        cid = classify(tags, order)
        if pid in hidden or not cid or (name.lower(), cid) in seen:
            continue
        dist = haversine_m(lat, lon, plat, plon)
        if dist > radius:
            continue
        diet_bonus, diet_reason = 0, ""
        if BY_ID[cid].get("diet"):
            exclude, diet_bonus, diet_reason = diet_check(diet, tags)
            if exclude:
                continue
        seen.add((name.lower(), cid))
        matches = []  # (strength, label, how)
        for iid in chosen_items.get(cid, []):
            item = ITEM_BY_ID.get(cid, {}).get(iid)
            if item:
                st, how = match_item(item, tags, name)
                if st >= 0.4:
                    matches.append((st, item["label"], how))
        for phrase in custom.get(cid, [])[:10]:
            st, how = match_custom(str(phrase), cid, tags, name)
            if st >= 0.4:
                matches.append((st, str(phrase), how))
        matches.sort(reverse=True)
        uniq = {}
        for m in matches:
            uniq.setdefault(m[1].lower(), m)
        matches = list(uniq.values())
        sc = score(tags, weights[cid], dist, radius, [m[0] for m in matches], diet_bonus)
        # what the person has liked/disliked before (see the feedback buttons in the UI)
        tokens = [t.strip().replace("_", " ") for t in (tags.get("cuisine") or "").lower().split(";") if t.strip()]
        learned = cat_bias.get(cid, 0) + sum(taste_bias.get(t, 0) for t in tokens[:3])
        learned = max(-20, min(15, learned))
        is_visited = pid in visited
        if is_visited:
            learned -= 8
        sc = max(0, min(100, sc + learned))
        reasons = [f"{'matches' if st >= 0.8 else 'may match'} your taste for {label} ({how})"
                   for st, label, how in matches[:3]]
        if diet_reason:
            reasons.append(diet_reason)
        if learned >= 3:
            reasons.append("similar to places you liked before")
        if not reasons:
            reasons.append(f"matches your {'love' if weights[cid] >= 5 else 'interest'} "
                           f"for {BY_ID[cid]['label'].lower()}")
        street = " ".join(filter(None, [tags.get("addr:street"), tags.get("addr:housenumber")]))
        results.append({
            "id": pid, "name": name, "category": cid, "visited": is_visited, "learned": round(learned),
            "label": BY_ID[cid]["label"], "emoji": BY_ID[cid]["emoji"],
            "lat": plat, "lon": plon, "distance_m": round(dist),
            "score": round(sc), "reasons": reasons,
            "matched": [m[1] for m in matches if m[0] >= 0.8],
            "address": street, "cuisine": tags.get("cuisine", "").replace(";", ", ").replace("_", " "),
            "website": tags.get("website") or tags.get("contact:website"),
            "opening_hours": tags.get("opening_hours"),
        })
    results.sort(key=lambda r: (-r["score"], r["distance_m"]))
    return results[:limit]
