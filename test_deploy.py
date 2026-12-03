"""
test_deploy.py - checks the settings needed to run the site online.
Run with:   python -m unittest -v
"""

import os
import tempfile
import unittest
from unittest import mock

import app as website
import main


class DeployTests(unittest.TestCase):
    def test_secret_key_is_created_once_and_reused(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SECRET_KEY", None)
            first = website.load_secret_key(folder)
            second = website.load_secret_key(folder)
            self.assertEqual(first, second)
            self.assertGreaterEqual(len(first), 32)

    def test_secret_key_environment_variable_wins(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"SECRET_KEY": "from-env"}):
            self.assertEqual(website.load_secret_key(folder), "from-env")

    def test_login_cookie_is_http_only(self):
        self.assertTrue(website.app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertEqual(website.app.config["SESSION_COOKIE_SAMESITE"], "Lax")

    def test_saving_leaves_no_temporary_file(self):
        with tempfile.TemporaryDirectory() as folder:
            main.DATA_FILE = os.path.join(folder, "posts.json")
            main.save_posts([])
            self.assertEqual(sorted(os.listdir(folder)), ["posts.json"])

    def test_long_details_are_cut_to_500_characters(self):
        with tempfile.TemporaryDirectory() as folder:
            main.DATA_FILE = os.path.join(folder, "posts.json")
            website.USERS_FILE = os.path.join(folder, "users.json")
            website.app.config["TESTING"] = True
            client = website.app.test_client()
            client.post("/signup", data={"name": "a", "email": "a@korea.ac.kr", "password": "secret1"})
            client.post("/login", data={"email": "a@korea.ac.kr", "password": "secret1"})
            client.post("/post", data={"type": "lost", "category": "Keys", "place": "Main Campus|Central Library",
                                       "date": "2026-01-01", "details": "x" * 900})
            self.assertEqual(len(main.load_posts()[0].details), 500)


if __name__ == "__main__":
    unittest.main()
