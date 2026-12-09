"""Preference taxonomy: category > (diet) > specific tastes, and how each maps to OpenStreetMap data.

Category filters are (osm_key, regex) pairs used to FIND places. Items refine the match:
  cuisine : regex on the OSM `cuisine` tag        (strong, 1.0)
  weak    : regex on the `cuisine` tag            (weak, 0.4)
  name    : regex on the place name               (0.8)
  tags    : [(osm_key, regex)] on any OSM tag     (strong, 1.0)
diet is "veg", "nonveg" or "any" and only drives which items are shown for a diet choice.
"""
import re

DIETS = [("any", "Anything"), ("veg", "Vegetarian"), ("nonveg", "Non-veg"), ("vegan", "Vegan")]


def I(id, label, diet="any", cuisine=None, weak=None, name=None, tags=None):
    return {"id": id, "label": label, "diet": diet, "cuisine": cuisine, "weak": weak,
            "name": name, "tags": tags or []}


CATEGORIES = [
    {"id": "restaurant", "label": "Restaurants & eateries", "emoji": "🍽️", "group": "Eat & drink", "diet": True,
     "filters": [("amenity", "restaurant|food_court|fast_food")]},
    {"id": "cafe", "label": "Cafés", "emoji": "☕", "group": "Eat & drink", "diet": True,
     "filters": [("amenity", "cafe")]},
    {"id": "dessert", "label": "Bakeries & desserts", "emoji": "🍰", "group": "Eat & drink", "diet": True,
     "filters": [("shop", "bakery|pastry|confectionery"), ("amenity", "ice_cream")]},
    {"id": "bar", "label": "Bars & pubs", "emoji": "🍺", "group": "Eat & drink",
     "filters": [("amenity", "bar|pub|biergarten")]},
    {"id": "nightlife", "label": "Nightlife", "emoji": "🪩", "group": "Eat & drink",
     "filters": [("amenity", "nightclub")]},
    {"id": "museum", "label": "Museums & galleries", "emoji": "🏛️", "group": "Culture",
     "filters": [("tourism", "museum|gallery"), ("amenity", "arts_centre")]},
    {"id": "historic", "label": "Historic sites", "emoji": "🏰", "group": "Culture",
     "filters": [("historic", "monument|castle|ruins|memorial|archaeological_site|fort|palace"),
                 ("tourism", "attraction")]},
    {"id": "worship", "label": "Temples & churches", "emoji": "🛕", "group": "Culture",
     "filters": [("amenity", "place_of_worship")]},
    {"id": "entertainment", "label": "Cinema & theatre", "emoji": "🎭", "group": "Culture",
     "filters": [("amenity", "cinema|theatre")]},
    {"id": "park", "label": "Parks & gardens", "emoji": "🌳", "group": "Outdoors",
     "filters": [("leisure", "park|garden|nature_reserve")]},
    {"id": "viewpoint", "label": "Viewpoints", "emoji": "🌄", "group": "Outdoors",
     "filters": [("tourism", "viewpoint")]},
    {"id": "fitness", "label": "Sports & fitness", "emoji": "🏋️", "group": "Outdoors",
     "filters": [("leisure", "fitness_centre|sports_centre|swimming_pool|pitch|stadium")]},
    {"id": "shopping", "label": "Shopping", "emoji": "🛍️", "group": "Shop",
     "filters": [("shop", "mall|department_store|clothes|boutique|gift|market|electronics|jewelry|sports|craft"),
                 ("amenity", "marketplace")]},
    {"id": "books", "label": "Bookstores", "emoji": "📚", "group": "Shop",
     "filters": [("shop", "books"), ("amenity", "library")]},
]
BY_ID = {c["id"]: c for c in CATEGORIES}

ITEMS = {
    "restaurant": [
        I("chicken_wings", "Chicken wings", "nonveg", cuisine="wings|fried_chicken", weak="chicken",
          name="wing|wingstop|buffalo wild|hooters|kfc|popeyes|fried chicken"),
        I("biryani", "Biryani", "nonveg", cuisine="biryani|mughlai|hyderabadi", weak="indian|pakistani",
          name="biryani|biriyani|mughlai|dum"),
        I("kebab", "Kebabs & grills", "nonveg", cuisine="kebab|grill|bbq|barbecue|turkish|lebanese|shawarma",
          name="kebab|kabab|grill|bbq|shawarma|tikka"),
        I("steak", "Steak", "nonveg", cuisine="steak_house|steak", name="steak"),
        I("seafood", "Seafood", "nonveg", cuisine="seafood|fish", name="fish|seafood|prawn|crab"),
        I("burgers", "Burgers", cuisine="burger", name="burger|mcdonald|five guys|shake shack"),
        I("pizza", "Pizza", cuisine="pizza", name="pizza|domino|papa john"),
        I("pasta", "Italian & pasta", cuisine="italian|pasta", name="pasta|trattoria|italian"),
        I("sushi", "Sushi & ramen", cuisine="sushi|japanese|ramen", name="sushi|ramen"),
        I("chinese", "Chinese & noodles", cuisine="chinese|noodle|dim_sum|asian", name="wok|noodle|china|dim sum"),
        I("thai", "Thai", cuisine="thai", name="thai"),
        I("mexican", "Mexican", cuisine="mexican|tex-mex|taco|burrito", name="taco|burrito|mexican|chipotle"),
        I("south_indian", "South Indian (dosa, idli)", "veg", cuisine="south_indian|udupi|dosa|idli",
          name="dosa|udupi|idli|darshini|woodlands|sagar"),
        I("north_indian", "North Indian", cuisine="north_indian|punjabi", weak="indian",
          name="dhaba|punjabi|tandoor|tandoori"),
        I("thali", "Thali & home-style", "veg", cuisine="thali|gujarati|rajasthani", weak="indian",
          name="thali|bhojan|bhojanalay|gujarati|rajasthani"),
        I("street_food", "Street food & chaat", "veg", cuisine="street_food|chaat|snack",
          name="chaat|street|pani puri|golgappa|vada"),
        I("momos", "Momos & dumplings", name="momo|dumpling", cuisine="dumpling|tibetan|nepalese"),
        I("healthy", "Salads & healthy bowls", "veg", cuisine="salad|vegan|vegetarian|healthy|juice",
          name="salad|healthy|vegan|juice|bowl", tags=[("diet:vegan", "yes|only")]),
    ],
    "cafe": [
        I("specialty_coffee", "Specialty coffee", cuisine="coffee_shop", name="roast|coffee|brew|barista|third wave"),
        I("tea", "Tea & chai", cuisine="tea", name="tea|chai|chaayos"),
        I("brunch", "Brunch & breakfast", cuisine="breakfast|brunch", name="brunch|breakfast|bistro"),
        I("cake_cafe", "Cake & pastry cafés", cuisine="cake|dessert|bakery", name="cake|patisserie|bake"),
        I("work_friendly", "Wi-Fi / work-friendly", tags=[("internet_access", "wlan|wifi|yes")]),
    ],
    "dessert": [
        I("ice_cream", "Ice cream & gelato", cuisine="ice_cream", name="ice cream|gelato|creamery|baskin|naturals",
          tags=[("amenity", "ice_cream")]),
        I("cakes", "Cakes & pastries", name="cake|patisserie|bakery|bake", tags=[("shop", "pastry|bakery")]),
        I("chocolate", "Chocolate", name="chocolate|choco|cocoa"),
        I("sweets", "Indian sweets", "veg", name="sweet|mithai|halwai|haldiram|bikaner"),
    ],
    "bar": [
        I("craft_beer", "Craft beer", name="brew|taproom|craft|beer"),
        I("cocktails", "Cocktails", name="cocktail|lounge|speakeasy|mixology"),
        I("wine", "Wine", name="wine|vino|vineyard"),
        I("live_music", "Live music", name="live|music|jazz|band", tags=[("live_music", "yes")]),
        I("rooftop", "Rooftop / outdoor", name="rooftop|sky|terrace|garden", tags=[("outdoor_seating", "yes")]),
    ],
    "museum": [
        I("art", "Art", name="art|gallery|painting", tags=[("tourism", "gallery"), ("museum", "art")]),
        I("history", "History & heritage", name="histor|heritage|palace|archaeolog", tags=[("museum", "history")]),
        I("science", "Science & technology", name="science|planetarium|technology|space"),
        I("kids", "Kids & interactive", name="children|kids|toy|interactive"),
    ],
    "historic": [
        I("forts", "Forts & palaces", name="fort|palace|castle|qila", tags=[("historic", "castle|fort|palace")]),
        I("monuments", "Monuments & memorials", name="monument|memorial|gate|tomb|stupa",
          tags=[("historic", "monument|memorial")]),
        I("ruins", "Ruins & archaeology", name="ruin|archaeolog", tags=[("historic", "ruins|archaeological_site")]),
    ],
    "worship": [
        I("hindu", "Hindu temples", tags=[("religion", "hindu")], name="temple|mandir"),
        I("christian", "Churches", tags=[("religion", "christian")], name="church|cathedral|chapel"),
        I("muslim", "Mosques", tags=[("religion", "muslim")], name="mosque|masjid|dargah"),
        I("sikh", "Gurudwaras", tags=[("religion", "sikh")], name="gurudwara|gurdwara"),
        I("buddhist_jain", "Buddhist & Jain", tags=[("religion", "buddhist|jain")], name="monastery|stupa|jain|basadi"),
    ],
    "entertainment": [
        I("cinema", "Cinema", tags=[("amenity", "cinema")], name="cinema|pvr|inox|imax"),
        I("theatre", "Theatre & drama", tags=[("amenity", "theatre")], name="theatre|theater|rangamandira"),
        I("comedy", "Stand-up comedy", name="comedy|improv|stand-up"),
    ],
    "park": [
        I("lake", "Lakes & waterfronts", name="lake|pond|tank|reservoir|river|ghat"),
        I("botanical", "Botanical gardens", name="botanical|garden|nursery"),
        I("playground", "Playgrounds", name="play", tags=[("playground", ".+")]),
        I("dog_friendly", "Dog-friendly", tags=[("dog", "yes|leashed")], name="dog"),
        I("nature", "Nature reserves & forest", name="reserve|sanctuary|forest|wildlife|national",
          tags=[("leisure", "nature_reserve")]),
    ],
    "viewpoint": [
        I("sunset", "Sunset & sunrise points", name="sunset|sunrise|point|view"),
        I("hilltop", "Hilltops", name="hill|peak|ridge|top|summit"),
    ],
    "fitness": [
        I("gym", "Gym", tags=[("leisure", "fitness_centre")], name="gym|fitness|crossfit"),
        I("yoga", "Yoga", tags=[("sport", "yoga")], name="yoga"),
        I("swimming", "Swimming", tags=[("sport", "swimming"), ("leisure", "swimming_pool")], name="swim|aquatic"),
        I("badminton", "Badminton", tags=[("sport", "badminton")], name="badminton"),
        I("football", "Football", tags=[("sport", "soccer|football")], name="football|futsal|turf"),
        I("cricket", "Cricket", tags=[("sport", "cricket")], name="cricket"),
        I("climbing", "Climbing", tags=[("sport", "climbing")], name="climb|boulder"),
    ],
    "shopping": [
        I("clothes", "Clothes & fashion", tags=[("shop", "clothes|boutique")], name="fashion|boutique|apparel"),
        I("electronics", "Electronics", tags=[("shop", "electronics|computer|mobile_phone")], name="electronic|mobile|computer"),
        I("markets", "Local markets & bazaars", tags=[("shop", "market"), ("amenity", "marketplace")], name="market|bazaar|haat"),
        I("malls", "Malls", tags=[("shop", "mall|department_store")], name="mall|plaza|central"),
        I("handicrafts", "Gifts & handicrafts", tags=[("shop", "gift|craft")], name="handicraft|emporium|khadi|crafts"),
        I("jewellery", "Jewellery", tags=[("shop", "jewelry")], name="jewel|gold|diamond"),
        I("sports_goods", "Sports goods", tags=[("shop", "sports")], name="sport|decathlon"),
    ],
    "books": [
        I("bookstores", "Bookstores", tags=[("shop", "books")], name="book"),
        I("libraries", "Libraries", tags=[("amenity", "library")], name="library"),
        I("comics", "Comics & manga", name="comic|manga"),
        I("second_hand", "Second-hand books", name="second hand|used|old book"),
    ],
}
ITEM_BY_ID = {c: {i["id"]: i for i in items} for c, items in ITEMS.items()}

MEAT_ONLY = re.compile(r"steak|chicken|wings|kebab|bbq|barbecue|seafood|fish|shawarma|grill|fried_chicken")
STOP = {"the", "and", "with", "for", "near", "best", "good", "food", "place", "places", "shop", "restaurant"}


def public_taxonomy():
    """What the UI needs (no matching regexes)."""
    return {
        "categories": CATEGORIES,
        "diets": [{"id": d, "label": l} for d, l in DIETS],
        "items": {c: [{"id": i["id"], "label": i["label"], "diet": i["diet"]} for i in items]
                  for c, items in ITEMS.items()},
    }


def _rx(pattern, text):
    return bool(pattern and text and re.search(pattern, text, re.I))


def match_item(item, tags, name):
    """Return (strength 0..1, how) for one item against a place."""
    cuisine = (tags.get("cuisine") or "").lower()
    if _rx(item["cuisine"], cuisine):
        return 1.0, "cuisine tag"
    for key, pat in item["tags"]:
        if _rx(pat, tags.get(key, "")):
            return 1.0, f"{key} tag"
    if _rx(item["name"], name):
        return 0.8, "name"
    if _rx(item["weak"], cuisine):
        return 0.4, "cuisine tag (loose)"
    return 0.0, ""


def _tokens(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if len(w) >= 3 and w not in STOP:
            out.append(w[:-1] if w.endswith("s") and len(w) > 3 else w)
    return out


def match_custom(phrase, cat_id, tags, name):
    """Free-text taste, e.g. "chicken wings". Reuses a known item when the phrase names one."""
    p = phrase.lower().strip()
    for item in ITEMS.get(cat_id, []):
        if p == item["label"].lower() or p == item["id"].replace("_", " "):
            return match_item(item, tags, name)
    hay_strong = " ".join([name, tags.get("cuisine", ""), tags.get("brand", "")]).lower()
    hay_weak = " ".join([tags.get("description", ""), tags.get("operator", "")]).lower()
    toks = _tokens(p)
    if not toks:
        return 0.0, ""
    if p in hay_strong or " ".join(toks) in hay_strong:
        return 0.9, "name/cuisine"
    if all(t in hay_strong for t in toks):
        return 0.8, "name/cuisine"
    if all(t in hay_strong + " " + hay_weak for t in toks):
        return 0.6, "description"
    if len(toks) > 1 and any(t in hay_strong for t in toks):
        return 0.4, "partly"
    return 0.0, ""


def classify(tags, allowed_ids):
    """Return the first allowed category id the tags belong to, else None."""
    for cid in allowed_ids:
        for key, pattern in BY_ID[cid]["filters"]:
            value = tags.get(key)
            if value and re.fullmatch(pattern, value.split(";")[0].strip()):
                return cid
    return None


def overpass_selectors(ids):
    out = []
    for cid in ids:
        for key, pattern in BY_ID[cid]["filters"]:
            out.append(f'["{key}"~"^({pattern})$"]')
    return out
