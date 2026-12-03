"""
test_chat.py - checks the chat between a post's owner and someone who thinks it matches.
Run with:   python -m unittest -v
Uses temporary files, so your real data is not touched.
"""

import datetime as dt
import os
import tempfile
import unittest

import app as website
import chat
import main


class ChatLogicTests(unittest.TestCase):
    def test_same_person_and_post_reuse_one_conversation(self):
        chats = []
        first = chat.find_or_create_chat(chats, 1, "a@x", "b@x")
        again = chat.find_or_create_chat(chats, 1, "a@x", "b@x")
        self.assertIs(first, again)
        self.assertEqual(len(chats), 1)

    def test_different_people_get_separate_conversations(self):
        chats = []
        chat.find_or_create_chat(chats, 1, "a@x", "owner@x")
        chat.find_or_create_chat(chats, 1, "c@x", "owner@x")
        self.assertEqual(len(chats), 2)

    def test_cannot_chat_with_yourself(self):
        with self.assertRaises(ValueError):
            chat.find_or_create_chat([], 1, "a@x", "a@x")

    def test_messages_remember_who_sent_them(self):
        c = chat.find_or_create_chat([], 1, "a@x", "b@x")
        chat.add_message(c, "a@x", "hello")
        chat.add_message(c, "b@x", "hi")
        self.assertEqual([m["sender"] for m in c["messages"]], ["a@x", "b@x"])

    def test_empty_long_and_outsider_messages_are_rejected(self):
        c = chat.find_or_create_chat([], 1, "a@x", "b@x")
        for bad in ("", "   ", "x" * (chat.MAX_MESSAGE_LENGTH + 1)):
            with self.assertRaises(ValueError):
                chat.add_message(c, "a@x", bad)
        with self.assertRaises(ValueError):
            chat.add_message(c, "stranger@x", "hello")

    def test_unread_counts(self):
        c = chat.find_or_create_chat([], 1, "a@x", "b@x")
        chat.add_message(c, "a@x", "one")
        chat.add_message(c, "a@x", "two")
        self.assertEqual(chat.unread_count(c, "b@x"), 2)
        self.assertEqual(chat.unread_count(c, "a@x"), 0)   # your own messages are never unread
        chat.mark_read(c, "b@x")
        self.assertEqual(chat.unread_count(c, "b@x"), 0)


class ChatWebsiteTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        main.DATA_FILE = os.path.join(self.folder.name, "posts.json")
        website.USERS_FILE = os.path.join(self.folder.name, "users.json")
        chat.CHATS_FILE = os.path.join(self.folder.name, "chats.json")
        website.app.config["TESTING"] = True
        self.today = dt.date.today().isoformat()
        self.ana, self.cem, self.dan = (website.app.test_client() for _ in range(3))
        for client, name in ((self.ana, "Ana"), (self.cem, "Cem"), (self.dan, "Dan")):
            email = name.lower() + "@korea.ac.kr"
            client.post("/signup", data={"name": name, "email": email, "password": "secret1"})
            client.post("/login", data={"email": email, "password": "secret1"})
        # Cem found keys (post #1); Ana lost keys and wants to message Cem
        self.cem.post("/post", data={"type": "found", "category": "Keys", "place": "Main Campus|Central Library",
                                     "date": self.today, "details": "silver keys red tag"})

    def tearDown(self):
        self.folder.cleanup()

    def start_chat(self, client, post_id=1):
        return client.post("/chat/start/%d" % post_id, follow_redirects=False)

    def test_start_chat_opens_a_conversation(self):
        response = self.start_chat(self.ana)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/chat/1"))
        self.assertTrue(self.start_chat(self.ana).headers["Location"].endswith("/chat/1"))  # reused

    def test_cannot_message_your_own_post(self):
        self.start_chat(self.cem)
        self.assertEqual(chat.load_chats(), [])

    def test_each_person_sees_the_right_sides_and_names(self):
        """The bug we are fixing: messages must show WHO wrote them, not 'user1 / user1'."""
        self.start_chat(self.ana)
        self.ana.post("/chat/1/send", data={"text": "Hi, are these your keys?"})
        self.cem.post("/chat/1/send", data={"text": "Maybe! What colour is the tag?"})
        ana_page = self.ana.get("/chat/1").get_data(as_text=True)
        cem_page = self.cem.get("/chat/1").get_data(as_text=True)
        # Ana's page: her message on the right ("mine"), Cem's on the left, Cem's name shown
        self.assertIn('msg-row mine"><div class="bubble">\n      <div class="meta">You', ana_page)
        self.assertIn('msg-row theirs"><div class="bubble">\n      <div class="meta">Cem', ana_page)
        # Cem's page is the mirror image
        self.assertIn('msg-row theirs"><div class="bubble">\n      <div class="meta">Ana', cem_page)
        self.assertIn('msg-row mine"><div class="bubble">\n      <div class="meta">You', cem_page)

    def test_emails_are_never_shown(self):
        self.start_chat(self.ana)
        self.ana.post("/chat/1/send", data={"text": "hello"})
        pages = [self.ana.get("/chat/1"), self.cem.get("/chat/1"), self.cem.get("/messages"), self.ana.get("/")]
        for page in pages:
            text = page.get_data(as_text=True)
            self.assertNotIn("ana@korea.ac.kr", text)
            self.assertNotIn("cem@korea.ac.kr", text)

    def test_results_page_offers_chat_instead_of_email(self):
        self.ana.post("/post", data={"type": "lost", "category": "Keys", "place": "Main Campus|Central Library",
                                     "date": self.today, "details": "silver keys red tag"})
        page = self.ana.get("/results/2").get_data(as_text=True)
        self.assertIn("Message owner", page)
        self.assertNotIn("cem@korea.ac.kr", page)

    def test_feed_shows_chat_button_only_on_other_peoples_posts(self):
        self.assertIn("Message owner", self.ana.get("/").get_data(as_text=True))
        self.assertNotIn("Message owner", self.cem.get("/").get_data(as_text=True))

    def test_owner_gets_unread_badge_until_chat_is_opened(self):
        self.start_chat(self.ana)
        self.ana.post("/chat/1/send", data={"text": "hello"})
        self.assertIn('badge bg-danger">1<', self.cem.get("/").get_data(as_text=True))
        self.assertIn('badge bg-danger">1<', self.cem.get("/messages").get_data(as_text=True))
        self.cem.get("/chat/1")
        self.assertNotIn('badge bg-danger">1<', self.cem.get("/messages").get_data(as_text=True))

    def test_outsider_cannot_read_or_write(self):
        self.start_chat(self.ana)
        self.ana.post("/chat/1/send", data={"text": "private"})
        self.assertEqual(self.dan.get("/chat/1").status_code, 403)
        self.assertEqual(self.dan.post("/chat/1/send", data={"text": "hi"}).status_code, 403)
        self.assertEqual(self.dan.get("/chat/1/poll").status_code, 403)

    def test_login_is_required(self):
        anonymous = website.app.test_client()
        self.assertEqual(anonymous.get("/messages").status_code, 302)
        self.assertEqual(anonymous.post("/chat/start/1").status_code, 302)

    def test_empty_message_is_not_saved(self):
        self.start_chat(self.ana)
        self.ana.post("/chat/1/send", data={"text": "   "})
        self.assertEqual(chat.load_chats()[0]["messages"], [])

    def test_poll_returns_only_new_messages(self):
        self.start_chat(self.ana)
        self.ana.post("/chat/1/send", data={"text": "first"})
        self.ana.post("/chat/1/send", data={"text": "second"})
        data = self.cem.get("/chat/1/poll?after=1").get_json()
        self.assertEqual(data["count"], 2)
        self.assertEqual([m["text"] for m in data["messages"]], ["second"])
        self.assertFalse(data["messages"][0]["mine"])
        self.assertEqual(data["messages"][0]["name"], "Ana")

    def test_html_in_messages_is_escaped(self):
        self.start_chat(self.ana)
        self.ana.post("/chat/1/send", data={"text": "<script>alert(1)</script>"})
        self.assertNotIn("<script>alert(1)", self.cem.get("/chat/1").get_data(as_text=True))

    def test_unknown_chat_is_404(self):
        self.assertEqual(self.ana.get("/chat/99").status_code, 404)
        self.assertEqual(self.ana.post("/chat/start/99").status_code, 404)


if __name__ == "__main__":
    unittest.main()
