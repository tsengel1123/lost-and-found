# Lost & Found - Korea University

A website where students post lost or found items. The program compares every
lost post with every found post and gives each pair a **match score from 0 to 100**.
Scores are shown at the bottom of each post in the feed, and on the results page
after posting. Users contact each other through a **private chat**, so nobody's
email address is ever shown.

Student project. Not an official Korea University service.

## How the score works

| Factor | Max points | Rule |
|---|---|---|
| Date | 30 | Same day = 30, fewer points each day apart, 0 at 7 days |
| Place | 30 | Same building = 30, same campus = 15, other campus = 0 |
| Item type | 25 | Same = 25, related = 12.5, unrelated = no match |
| Details | 15 | Shared words (color, brand, marks). 3 shared words = 15 |

A pair never matches if the item was found **before** it was lost, the posts are
more than 7 days apart, or the item types are unrelated. A score of **65 or more**
is a "possible match". All numbers are in `Settings` in `matching.py`.

## Files

| File | What it does |
|---|---|
| `app.py` | The website (Flask): signup, login, post form, feed, results |
| `matching.py` | The scoring engine, plus the categories and the campus/building list |
| `chat.py` | The chat: conversations, messages, unread counts (saved in `instance/chats.json`) |
| `main.py` | Saves posts to `posts.json`; also a text-based version of the program |
| `translations.py` | English and Korean text, and Korean building names |
| `templates/` | The web pages (HTML) |
| `test_matching.py`, `test_feed.py`, `test_deploy.py`, `test_chat.py` | Automatic tests |
| `requirements.txt` | Python packages needed (Flask) |

## Run it on your computer

You need Python 3.9 or newer. In a terminal inside this folder:

```
py -m pip install -r requirements.txt     (Windows; use python3 / pip3 on Mac)
py -m unittest -v                         (run the tests, should end with OK)
py app.py                                 (start the website)
```

Open http://127.0.0.1:5000. To try matching, open a normal and a private browser
window, sign up two users, post a lost item with one and a found item with the other.

Posts and users are saved in `posts.json` and `users.json` on your computer
(ignored by Git). If you change the building list, delete the old `posts.json`.

## Chat

Under every post by someone else there is a **Message owner** button (also on the
results page). It opens a private conversation between you and the post's owner.
Only the two people can read it, only names are shown (never emails), your messages
appear on the right and theirs on the left, and new messages appear without
reloading. The **Messages** link in the menu shows a red number for unread messages.
Chats are stored in `instance/chats.json`, which Git ignores.

## Buildings

The campuses and buildings are `PLACES` in `matching.py`. The Korean names are
`NAMES_KO` in `translations.py`. Every building must be in both (a test checks it).
The names come from public campus guides and wiki pages, not an official list:
compare them with the official campus map and fix or add buildings when needed.

## Putting it online (PythonAnywhere, free)

1. Create a free **Beginner** account at pythonanywhere.com.
2. In a Bash console: `git clone <this repo> lost-and-found`, then
   `cd lost-and-found`, `python3 -m venv .venv`, `source .venv/bin/activate`,
   `pip install -r requirements.txt`.
3. Web tab -> Add a new web app -> **Manual configuration** (same Python version).
   Set Source code and Working directory to `/home/USERNAME/lost-and-found` and
   Virtualenv to `/home/USERNAME/lost-and-found/.venv`.
4. Replace the WSGI file contents with:

   ```python
   import os, sys
   path = "/home/USERNAME/lost-and-found"
   if path not in sys.path:
       sys.path.insert(0, path)
   os.environ["COOKIE_SECURE"] = "1"
   from app import app as application
   ```
5. Click **Reload**. To update later: `git pull` in a console, then Reload.
   Free web apps must be extended once a month on the Web tab.

The secret key is created automatically in `instance/secret_key.txt` (never in Git),
or set the `SECRET_KEY` environment variable.

## Known limits / next steps

- Posts are stored in JSON files: fine for a pilot, replace with a database for scale.
- Sign-up does not verify email addresses and login attempts are not rate-limited.
- Chat has no spam limits, blocking or reporting yet, and new messages are checked every 4 seconds (no instant push).
- Planned: notifications (email or push) for new matches and messages.
