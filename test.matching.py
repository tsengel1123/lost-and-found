"""
test_matching.py - automatic checks for matching.py.

Run with:   python -m unittest -v
Every test builds posts, scores them, and checks the points are what we expect.
"""

import unittest

from matching import (
    PLACES,
    Post,
    Settings,
    extract_words,
    find_all_matches,
    find_matches,
    score_pair,
)

PHONE = "Electronic devices"
JACKET = "Clothing"
CAMPUS_A, CAMPUS_B = list(PLACES)[:2]
BUILDING_A1, BUILDING_A2 = PLACES[CAMPUS_A][:2]
BUILDING_B1 = PLACES[CAMPUS_B][0]


def make_post(kind, **changes):
    """Create a post with sensible defaults; override any field with keyword arguments."""
    fields = dict(
        type=kind, category=PHONE, campus=CAMPUS_A, building=BUILDING_A1,
        date="2026-11-10", details="Black phone with blue case", contact="x@school.edu",
    )
    fields.update(changes)
    return Post(**fields)


class ScoringTests(unittest.TestCase):
    def test_perfect_match_scores_100(self):
        result = score_pair(make_post("lost"), make_post("found"))
        self.assertEqual(result.total, 100)
        self.assertTrue(result.is_match)

    def test_date_points_shrink_as_days_grow(self):
        lost = make_post("lost")
        scores = [score_pair(lost, make_post("found", date=d)).date_points
                  for d in ("2026-11-10", "2026-11-12", "2026-11-15")]
        self.assertEqual(scores[0], 30)
        self.assertGreater(scores[0], scores[1])
        self.assertGreater(scores[1], scores[2])

    def test_found_before_lost_never_matches(self):
        result = score_pair(make_post("lost"), make_post("found", date="2026-11-09"))
        self.assertEqual(result.total, 0)
        self.assertFalse(result.is_match)

    def test_too_far_apart_never_matches(self):
        result = score_pair(make_post("lost"), make_post("found", date="2026-11-30"))
        self.assertEqual(result.total, 0)

    def test_unrelated_categories_never_match(self):
        result = score_pair(make_post("lost"), make_post("found", category=JACKET))
        self.assertEqual(result.total, 0)

    def test_related_category_gets_half_points(self):
        result = score_pair(make_post("lost", category="Accessories"), make_post("found", category=JACKET))
        self.assertEqual(result.category_points, 12.5)

    def test_place_points_by_distance(self):
        lost = make_post("lost")
        self.assertEqual(score_pair(lost, make_post("found")).place_points, 30)
        self.assertEqual(score_pair(lost, make_post("found", building=BUILDING_A2)).place_points, 15)
        self.assertEqual(
            score_pair(lost, make_post("found", campus=CAMPUS_B, building=BUILDING_B1)).place_points, 0)

    def test_below_threshold_is_not_a_match(self):
        far = make_post("found", date="2026-11-13", campus=CAMPUS_B, building=BUILDING_B1, details="phone")
        result = score_pair(make_post("lost"), far)
        self.assertFalse(result.is_match)
        self.assertGreater(result.total, 0)

    def test_two_lost_posts_cannot_be_compared(self):
        self.assertEqual(score_pair(make_post("lost"), make_post("lost")).total, 0)

    def test_custom_threshold(self):
        strict = Settings(threshold=99)
        result = score_pair(make_post("lost"), make_post("found", building=BUILDING_A2), strict)
        self.assertFalse(result.is_match)


class DetailsTests(unittest.TestCase):
    def test_plurals_and_synonyms(self):
        self.assertEqual(extract_words("Grey iPhone cases"), extract_words("gray phone case"))

    def test_stop_words_ignored(self):
        self.assertEqual(extract_words("the and with"), set())

    def test_no_shared_words_gives_zero(self):
        result = score_pair(make_post("lost", details="red wallet"), make_post("found", details="green keys"))
        self.assertEqual(result.details_points, 0)


class FindMatchesTests(unittest.TestCase):
    def setUp(self):
        self.lost_phone = make_post("lost", id=1)
        self.lost_far = make_post("lost", id=2, date="2026-10-01")
        self.found_phone = make_post("found", id=3, date="2026-11-11")
        self.posts = [self.lost_phone, self.lost_far, self.found_phone]

    def test_finds_only_opposite_type_that_pass_threshold(self):
        matches = find_matches(self.found_phone, self.posts)
        self.assertEqual([m.post.id for m in matches], [1])

    def test_results_sorted_best_first(self):
        better = make_post("lost", id=4, date="2026-11-11")
        matches = find_matches(self.found_phone, self.posts + [better])
        totals = [m.result.total for m in matches]
        self.assertEqual(totals, sorted(totals, reverse=True))

    def test_only_matches_false_returns_everything_opposite(self):
        matches = find_matches(self.found_phone, self.posts, only_matches=False)
        self.assertEqual(len(matches), 2)

    def test_find_all_matches(self):
        pairs = find_all_matches(self.posts)
        self.assertEqual([(l.id, f.id) for l, f, _ in pairs], [(1, 3)])


class PostTests(unittest.TestCase):
    def test_invalid_values_are_rejected(self):
        with self.assertRaises(ValueError):
            make_post("lost", category="Spaceship")
        with self.assertRaises(ValueError):
            make_post("lost", building="Nonexistent Hall")
        with self.assertRaises(ValueError):
            make_post("lost", date="10/11/2026")
        with self.assertRaises(ValueError):
            make_post("misplaced")

    def test_input_is_not_case_sensitive(self):
        post = make_post("LOST", category="electronic DEVICES")
        self.assertEqual((post.type, post.category), ("lost", PHONE))

    def test_dict_round_trip(self):
        post = make_post("lost", id=7)
        self.assertEqual(Post.from_dict(post.to_dict()), post)

    def test_settings_must_add_up_to_100(self):
        with self.assertRaises(ValueError):
            Settings(points_date=50)


if __name__ == "__main__":
    unittest.main()
