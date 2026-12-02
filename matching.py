"""
matching.py - the scoring engine for the Lost & Found project.

It compares a LOST post with a FOUND post and gives a score from 0 to 100.
If the score is at or above the threshold, the pair is a "possible match"
and the owner should be notified.

Score = date points + place points + item-type points + details points

    Date      (30)  same day = full points, fewer the further apart, 0 at 7 days
    Place     (30)  same building = full, same campus = half, other campus = 0
    Item type (25)  same type = full, related type = half, unrelated = no match
    Details   (15)  shared words (color, brand, marks...) like "black", "case"

Pairs that can never match (score 0):
    - the item was found BEFORE it was lost
    - the posts are more than 7 days apart
    - the item types are unrelated (e.g. phone vs jacket)

All numbers live in the Settings class, so you can tune the scoring there
without touching the rest of the code.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# 1. CATEGORIES AND PLACES  -  edit these lists to fit your campuses
# ---------------------------------------------------------------------------

CATEGORIES: List[str] = [
    "Accessories",
    "Electronic devices",
    "Bags",
    "Clothing",
    "Keys",
    "Wallet / cards",
    "Others",
]

# Pairs of DIFFERENT categories that count as "related" (partial points).
# "Others" is automatically related to everything.
RELATED_CATEGORIES = {
    frozenset(pair)
    for pair in [
        ("Accessories", "Clothing"),
        ("Accessories", "Bags"),
        ("Accessories", "Electronic devices"),  # e.g. earbuds, watches
        ("Bags", "Wallet / cards"),
        ("Keys", "Wallet / cards"),
    ]
}

# Campus -> list of buildings (Korea University, Seoul / Anam).
# Source: building names collected from public campus guides and the Korean
# NamuWiki / Wikipedia campus-facility pages. They are NOT an official list:
# compare with the official campus map and fix or add names when needed.
#   "Main Campus"    = 인문·사회계캠퍼스 (Humanities & Social Sciences)
#   "Science Campus" = 자연계캠퍼스 (Natural Sciences & Engineering)
#   "Green Campus"   = 녹지캠퍼스 (medical area, Anam Hospital)
# English names are keys used by the program. Korean display names are in
# translations.py (NAMES_KO) and must contain every name used here.
# "Other / not sure" lets users post when they don't know the building name.
OTHER_BUILDING = "Other / not sure"

PLACES: Dict[str, List[str]] = {
    "Main Campus": [
        "Main Hall",
        "Central Library",
        "Graduate School Library",
        "SK Future Hall",
        "Centennial Memorial Samsung Hall",
        "Woodang Hall",
        "Inchon Memorial Hall",
        "Student Union",
        "4.18 Memorial Hall",
        "Main Auditorium",
        "Tiger Plaza",
        "Media Hall",
        "International Studies Hall",
        "Sangnam Hall of Politics and Economics",
        "West Building",
        "KUBS Main Building",
        "LG-POSCO Hall",
        "Hyundai Motor Hall",
        "Law Building (Old)",
        "Law Building (New)",
        "CJ Law Building",
        "Haesong Law Library",
        "Alumni Hall",
        "Lyceum",
        "Dongwon Global Leadership Hall",
        "Cheongsan-MK Culture Hall",
        "Unchoo Woosun Education Hall",
        "University Museum",
        "Central Square",
        "Democracy Square",
        OTHER_BUILDING,
    ],
    "Science Campus": [
        "Hana Square",
        "Science Library",
        "Asan Science Building",
        "Hana Science Hall",
        "New Engineering Hall",
        "Woojung Information Building",
        "Future Convergence Technology Hall",
        "Life Sciences Building East",
        "Life Sciences Building West",
        "Basic Science Hall",
        "CJ Food Safety Hall",
        "Industry-Academia Hall",
        "Jung Un-oh IT Hall",
        "Medihill Earth and Environment Hall",
        "Nobel Square",
        OTHER_BUILDING,
    ],
    "Green Campus": [
        "Anam Hospital",
        "Hwajeong Gymnasium",
        OTHER_BUILDING,
    ],
}


# ---------------------------------------------------------------------------
# 2. SETTINGS  -  all the numbers that control the scoring
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Settings:
    threshold: float = 65.0            # score needed to notify users

    # Maximum points per factor. They must add up to 100.
    points_date: float = 30.0
    points_place: float = 30.0
    points_category: float = 25.0
    points_details: float = 15.0

    max_days_apart: int = 7            # date points fall to 0 at this many days
    reject_if_too_far_apart: bool = True

    place_same_building: float = 1.0   # share of place points
    place_same_campus: float = 0.5

    category_related: float = 0.5      # share of category points
    reject_unrelated_categories: bool = True

    shared_words_for_full_points: int = 3

    def __post_init__(self) -> None:
        total = self.points_date + self.points_place + self.points_category + self.points_details
        if abs(total - 100) > 1e-9:
            raise ValueError(f"The four point values must add up to 100 (they add up to {total}).")
        if self.max_days_apart < 1:
            raise ValueError("max_days_apart must be at least 1.")
        if self.shared_words_for_full_points < 1:
            raise ValueError("shared_words_for_full_points must be at least 1.")
        if not 0 <= self.threshold <= 100:
            raise ValueError("threshold must be between 0 and 100.")


DEFAULT_SETTINGS = Settings()

# ---------------------------------------------------------------------------
# 3. DATA TYPES
# ---------------------------------------------------------------------------


def _canonical(value: str, options: Sequence[str], label: str) -> str:
    """Return the official spelling of `value` from `options` (ignores upper/lower case)."""
    wanted = str(value).strip().lower()
    for option in options:
        if option.lower() == wanted:
            return option
    raise ValueError(f"Unknown {label}: {value!r}. Choose one of: {', '.join(options)}")


@dataclass
class Post:
    """One lost or found post, created from a user's input."""

    type: str                 # "lost" or "found"
    category: str             # one of CATEGORIES
    campus: str               # one of PLACES
    building: str             # a building of that campus
    date: dt.date             # date lost / found (a date or "YYYY-MM-DD" text)
    details: str = ""         # free text: color, brand, marks...
    contact: str = ""         # how to reach the person
    id: int = 0               # filled in when the post is saved

    def __post_init__(self) -> None:
        # Check and clean every field, so bad input is caught immediately.
        self.type = _canonical(self.type, ("lost", "found"), "type")
        self.category = _canonical(self.category, CATEGORIES, "category")
        self.campus = _canonical(self.campus, list(PLACES), "campus")
        self.building = _canonical(self.building, PLACES[self.campus], "building")

        if isinstance(self.date, dt.datetime):
            self.date = self.date.date()
        elif isinstance(self.date, str):
            try:
                self.date = dt.date.fromisoformat(self.date.strip())
            except ValueError:
                raise ValueError(f"Invalid date {self.date!r}. Use the format YYYY-MM-DD.") from None
        elif not isinstance(self.date, dt.date):
            raise ValueError("date must be a date or text like 2026-11-30.")

        self.details = str(self.details).strip()
        self.contact = str(self.contact).strip()

    def to_dict(self) -> dict:
        data = asdict(self)
        data["date"] = self.date.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Post":
        return cls(**data)


@dataclass(frozen=True)
class ScoreResult:
    """The result of comparing one lost post with one found post."""

    total: float
    date_points: float
    place_points: float
    category_points: float
    details_points: float
    is_match: bool
    reason: str


@dataclass(frozen=True)
class Match:
    """A post that matched, together with its score."""

    post: Post
    result: ScoreResult


# ---------------------------------------------------------------------------
# 4. HELPERS FOR COMPARING DETAILS
# ---------------------------------------------------------------------------

_STOP_WORDS = {
    "the", "and", "with", "has", "have", "had", "was", "were", "for", "from", "that",
    "this", "its", "are", "not", "but", "you", "your", "near", "inside", "small",
    "big", "found", "lost", "item", "some", "one", "there", "which", "also",
}

# Different words that mean the same thing are turned into one word.
_SYNONYMS = {
    "gray": "grey",
    "iphone": "phone", "smartphone": "phone", "cellphone": "phone", "mobile": "phone",
    "backpack": "bag", "rucksack": "bag", "handbag": "bag",
    "jumper": "hoodie", "sweater": "hoodie",
    "earphone": "earbud", "airpod": "earbud", "headphone": "earbud",
}


def extract_words(text: str) -> set:
    """Turn free text into a set of meaningful lowercase words."""
    words = set()
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if len(word) <= 2 or word in _STOP_WORDS:
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]  # "cases" -> "case"
        words.add(_SYNONYMS.get(word, word))
    return words


def categories_related(a: str, b: str) -> bool:
    """True if two categories are the same, related, or one of them is 'Others'."""
    if a == b or "Others" in (a, b):
        return True
    return frozenset((a, b)) in RELATED_CATEGORIES


# ---------------------------------------------------------------------------
# 5. THE SCORING
# ---------------------------------------------------------------------------


def _rejected(reason: str) -> ScoreResult:
    return ScoreResult(0.0, 0.0, 0.0, 0.0, 0.0, False, reason)


def score_pair(lost: Post, found: Post, settings: Settings = DEFAULT_SETTINGS) -> ScoreResult:
    """Compare one LOST post with one FOUND post and return the points."""

    # --- Rules that make a match impossible ---
    if lost.type != "lost" or found.type != "found":
        return _rejected("Needs one lost post and one found post.")

    days_apart = (found.date - lost.date).days
    if days_apart < 0:
        return _rejected("Found before it was lost.")
    if settings.reject_if_too_far_apart and days_apart > settings.max_days_apart:
        return _rejected(f"Too far apart in time ({days_apart} days).")

    same_category = lost.category == found.category
    related = categories_related(lost.category, found.category)
    if settings.reject_unrelated_categories and not related:
        return _rejected("Item types are unrelated.")

    # --- Date: fewer points the further apart ---
    date_share = max(0.0, 1 - days_apart / settings.max_days_apart)
    date_points = settings.points_date * date_share

    # --- Place: same building > same campus > different campus ---
    if lost.campus != found.campus:
        place_share = 0.0
    elif lost.building == found.building:
        place_share = settings.place_same_building
    else:
        place_share = settings.place_same_campus
    place_points = settings.points_place * place_share

    # --- Item type: same = full, related = partial ---
    if same_category:
        category_share = 1.0
    elif related:
        category_share = settings.category_related
    else:
        category_share = 0.0
    category_points = settings.points_category * category_share

    # --- Details: words that appear in both descriptions ---
    shared = len(extract_words(lost.details) & extract_words(found.details))
    details_share = min(1.0, shared / settings.shared_words_for_full_points)
    details_points = settings.points_details * details_share

    total = date_points + place_points + category_points + details_points
    is_match = total >= settings.threshold
    return ScoreResult(
        total=round(total, 1),
        date_points=round(date_points, 1),
        place_points=round(place_points, 1),
        category_points=round(category_points, 1),
        details_points=round(details_points, 1),
        is_match=is_match,
        reason="Possible match." if is_match else "Score below threshold.",
    )


def find_matches(
    new_post: Post,
    all_posts: Sequence[Post],
    settings: Settings = DEFAULT_SETTINGS,
    only_matches: bool = True,
) -> List[Match]:
    """
    Compare `new_post` with every post of the OPPOSITE type.
    Returns the matches, best score first. With only_matches=False it returns
    every comparison, even the ones below the threshold.
    """
    results: List[Match] = []
    for other in all_posts:
        if other is new_post or (other.id and other.id == new_post.id):
            continue  # skip itself
        if other.type == new_post.type:
            continue  # lost only matches found
        lost, found = (new_post, other) if new_post.type == "lost" else (other, new_post)
        result = score_pair(lost, found, settings)
        if result.is_match or not only_matches:
            results.append(Match(other, result))
    results.sort(key=lambda m: m.result.total, reverse=True)
    return results


def find_all_matches(
    posts: Sequence[Post], settings: Settings = DEFAULT_SETTINGS
) -> List[Tuple[Post, Post, ScoreResult]]:
    """Check every lost post against every found post. Returns (lost, found, result), best first."""
    pairs = []
    for lost in (p for p in posts if p.type == "lost"):
        for found in (p for p in posts if p.type == "found"):
            result = score_pair(lost, found, settings)
            if result.is_match:
                pairs.append((lost, found, result))
    pairs.sort(key=lambda item: item[2].total, reverse=True)
    return pairs
