"""
test_sample_data.py - checks that the demo data in sample_data/ is valid and useful.
Run with:   python -m unittest -v
"""

import json
import os
import tempfile
import unittest

import app as website
import main
from load_sample_data import BASE_DIR, load_sample_data
from matching import Post, find_all_matches


def sample_posts():
    with open(os.path.join(BASE_DIR, "sample_data", "sample_posts.json"), encoding="utf-8") as file:
        return [Post.from_dict(item) for item in json.load(file)]


class SampleDataTests(unittest.TestCase):
    def test_every_sample_post_is_valid(self):
        self.assertGreaterEqual(len(sample_posts()), 10)   # building and category names must exist

    def test_sample_data_contains_matches_and_non_matches(self):
        pairs = find_all_matches(sample_posts())
        self.assertGreaterEqual(len(pairs), 3)
        self.assertLess(len(pairs), len([p for p in sample_posts() if p.type == "lost"]))
        self.assertTrue(all(result.total >= 65 for _, _, result in pairs))

    def test_loader_refuses_to_overwrite_unless_forced(self):
        with tempfile.TemporaryDirectory() as folder:
            load_sample_data(folder)
            with self.assertRaises(FileExistsError):
                load_sample_data(folder)
            self.assertEqual(len(load_sample_data(folder, force=True)), 2)

    def test_demo_user_can_log_in_and_sees_scores(self):
        with tempfile.TemporaryDirectory() as folder:
            load_sample_data(folder)
            main.DATA_FILE = os.path.join(folder, "posts.json")
            website.USERS_FILE = os.path.join(folder, "users.json")
            website.app.config["TESTING"] = True
            client = website.app.test_client()
            response = client.post("/login", data={"email": "ana@korea.ac.kr", "password": "demo1234"})
            self.assertEqual(response.status_code, 302)
            page = client.get("/").get_data(as_text=True)
            self.assertIn("Possible match", page)


if __name__ == "__main__":
    unittest.main()
