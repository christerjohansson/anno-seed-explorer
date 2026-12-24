"""
Backend translation layer (Swedish / English) for chart labels, region titles,
curated seed descriptions, gallery source notes and API error messages.
"""

from __future__ import annotations

from typing import Any

DEFAULT_LANG = "sv"


def normalize_lang(lang: str | None) -> str:
    """Map any input to a supported language code ('sv' or 'en')."""
    return "en" if str(lang or "").strip().lower().startswith("en") else "sv"


REGION_TITLES: dict[str, dict[str, str]] = {
    "sv": {"old": "Gamla världen", "cape": "Cape Trelawney", "new": "Nya världen"},
    "en": {"old": "Old World", "cape": "Cape Trelawney", "new": "New World"},
}

# Compass cardinals: Swedish uses Ö (Öst) and V (Väst), English uses E and W.
COMPASS: dict[str, dict[str, str]] = {
    "sv": {"N": "N", "E": "Ö", "S": "S", "W": "V"},
    "en": {"N": "N", "E": "E", "S": "S", "W": "W"},
}

GAMEMODE_LABELS: dict[str, dict[str, str]] = {
    "sv": {
        "SandboxSingleplayer": "Sandbox (Singleplayer)",
        "SandboxMultilayer": "Sandbox (Multiplayer)",
        "CampaignMode": "Kampanj",
    },
    "en": {
        "SandboxSingleplayer": "Sandbox (Singleplayer)",
        "SandboxMultilayer": "Sandbox (Multiplayer)",
        "CampaignMode": "Campaign",
    },
}


def region_title(key: str, lang: str = DEFAULT_LANG) -> str:
    return REGION_TITLES[normalize_lang(lang)].get(key, REGION_TITLES["sv"].get(key, key))


# English labels/notes for the curated community seeds (keys are seed numbers).
FAMOUS_SEEDS_EN: dict[int, dict[str, str]] = {
    1707095715: {
        "label": "#1 Max build area (Corners, Riverless)",
        "note": "Highest-ranked riverless seed in Corners with gigantic L4/L6/L1 islands.",
    },
    392667587: {
        "label": "#2 Corners Elite (Riverless)",
        "note": "Extremely large and even islands in both the Old World and Cape Trelawney.",
    },
    975: {
        "label": "Classic: Seed 975",
        "note": "One of the most played and shared map seeds in Anno 1800 community history.",
    },
    1800: {
        "label": "Anniversary seed: 1800",
        "note": "The game's own title number – fun and well-balanced island distribution.",
    },
    12345: {
        "label": "Classic: 12345",
        "note": "Popular beauty-building seed from Reddit & the Anno wiki.",
    },
    7891: {
        "label": "Classic: 7891",
        "note": "Well-known community seed with lovely clusters around the middle of the map.",
    },
    25047: {
        "label": "Seedfinder Demo: 25047",
        "note": "The reference seed from pan324's original Seed Visualizer.",
    },
    1404: {
        "label": "Nostalgia: Anno 1404",
        "note": "A tribute to the classic Anno 1404.",
    },
    1190379521: {
        "label": "#3 Corners Riverless",
        "note": "Top-ranked world completely without rivers in all three regions.",
    },
    646735498: {
        "label": "#4 Corners Riverless",
        "note": "Very high share of large islands with flat coasts for harbour building.",
    },
    424242: {
        "label": "Community: 424242",
        "note": "Loved seed for symmetrical trade routes.",
    },
    2070: {
        "label": "Anno 2070",
        "note": "A tribute to futuristic Anno.",
    },
}


def famous_seed_text(entry: dict[str, Any], lang: str = DEFAULT_LANG) -> tuple[str, str]:
    """Return (label, note) for a curated seed in the requested language."""
    if normalize_lang(lang) == "en":
        en = FAMOUS_SEEDS_EN.get(int(entry["seed"]))
        if en:
            return en["label"], en["note"]
    return str(entry["label"]), str(entry["note"])


# Gallery "source" descriptions shown in the UI pill and card heading.
GALLERY_SOURCES: dict[str, dict[str, str]] = {
    "sv": {
        "famous": "Kuraterade community-seeds",
        "precomputed": "Förberäknad 2,1 miljarder-databas ({n:,} flodfria topp-seeds)",
        "random_all": "Slumpade seeds ur 2 147 483 648 möjliga världar",
        "random_precomputed": "Slumpade flodfria elit-seeds (ur {n:,} kandidater)",
        "live_top": "Live C-skanning i realtid (~1 miljon seeds/sek)",
        "live_random": "Live-slumpade seeds med dina filter",
    },
    "en": {
        "famous": "Curated community seeds",
        "precomputed": "Precomputed 2.1-billion database ({n:,} riverless top seeds)",
        "random_all": "Random seeds from 2,147,483,648 possible worlds",
        "random_precomputed": "Random riverless elite seeds (from {n:,} candidates)",
        "live_top": "Live C scan in real time (~1 million seeds/sec)",
        "live_random": "Live random seeds matching your filters",
    },
}


def gallery_source(kind: str, lang: str = DEFAULT_LANG, n: int = 0) -> str:
    return GALLERY_SOURCES[normalize_lang(lang)][kind].format(n=n)


# API error messages (HTTPException details).
API_ERRORS: dict[str, dict[str, str]] = {
    "sv": {
        "seed_range": "Seed måste vara mellan 0 och 2 147 483 647.",
        "invalid_seed": "Ogiltigt seed.",
        "invalid_region": "Ogiltig region.",
        "collection_not_found": "Hittade inte sparat seed.",
        "file_empty_or_large": "Filen är tom eller större än 20 MB.",
        "invalid_seed_number": "Ogiltigt seed-nummer.",
    },
    "en": {
        "seed_range": "Seed must be between 0 and 2,147,483,647.",
        "invalid_seed": "Invalid seed.",
        "invalid_region": "Invalid region.",
        "collection_not_found": "Saved seed not found.",
        "file_empty_or_large": "The file is empty or larger than 20 MB.",
        "invalid_seed_number": "Invalid seed number.",
    },
}


def api_error(key: str, lang: str = DEFAULT_LANG) -> str:
    table = API_ERRORS[normalize_lang(lang)]
    return table.get(key, API_ERRORS["sv"].get(key, key))
