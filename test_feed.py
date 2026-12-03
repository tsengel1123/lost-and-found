"""
test_feed.py - checks the match scores shown in the feed.
Run with:   python -m unittest -v
Uses temporary files, so your real posts.json / users.json are not touched.
"""

import datetime as dt
import os
import tempfile
import unittest

import app as website
import main


class FeedTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        main.DATA_FILE = os.path.join(self.folder.name, "posts.json")
        website.USERS_FILE = os.path.join(self.folder.name, "users.json")
        website.app.config["TESTING"] = True
        self.today = dt.date.today().isoformat()
        self.anonymous = website.app.test_client()
        self.ana, self.cem = website.app.test_client(), website.app.test_client()
        for client, name in ((self.ana, "ana"), (self.cem, "cem")):
            email = name + "@korea.ac.kr"
            client.post("/signup", data={"name": name, "email": email, "password": "secret1"})
            client.post("/login", data={"email": email, "password": "secret1"})

    def tearDown(self):
        self.folder.cleanup()

    def post_item(self, client, kind, category="Keys", place="Main Campus|Central Library"):
        client.post("/post", data={"type": kind, "category": category, "place": place,
                                   "date": self.today, "details": "silver keys red tag"})

    def feed(self, client):
        return client.get("/").get_data(as_text=True)

    def test_feed_shows_score_against_my_posts(self):
        self.post_item(self.ana, "lost")
        self.post_item(self.cem, "found")
        page = self.ana.get("/").get_data(as_text=True)
        self.assertIn("100.0 / 100", page)
        self.assertIn("Possible match", page)

    def test_both_sides_see_the_score(self):
        self.post_item(self.ana, "lost")
        self.post_item(self.cem, "found")
        self.assertIn("100.0 / 100", self.cem.get("/").get_data(as_text=True))

    def test_unrelated_item_shows_not_a_match(self):
        self.post_item(self.ana, "lost")
        self.post_item(self.cem, "found", category="Clothing")
        self.assertIn("Not a match", self.ana.get("/").get_data(as_text=True))

    def test_user_without_posts_is_asked_to_post(self):
        self.post_item(self.cem, "found")
        self.assertIn("Post your own", self.ana.get("/").get_data(as_text=True))

    def test_logged_out_visitor_sees_login_hint_not_scores(self):
        self.post_item(self.ana, "lost")
        self.post_item(self.cem, "found")
        page = self.feed(self.anonymous)
        self.assertIn("Log in to see", page)
        self.assertNotIn("/ 100", page)

    def test_contact_is_not_shown_in_the_feed(self):
        self.post_item(self.ana, "lost")
        self.post_item(self.cem, "found")
        self.assertNotIn("cem@korea.ac.kr", self.ana.get("/").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
