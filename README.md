# Lost & Found - Korea University

A website where students post lost or found items. The program compares every
lost post with every found post and gives each pair a **match score from 0 to 100**.
Scores are shown at the bottom of each post in the feed. Users contact each other
through a **private chat**, so nobody's email address is ever shown.

Student project. Not an official Korea University service.

- **Live website:** <<ADD THE PYTHONANYWHERE ADDRESS, e.g. https://michidmaa.pythonanywhere.com>>
- **Team:** <<Lost and found>>
- **Course:** <<Computer Programming II>>

## Screenshots

| Feed with match scores | Chat |
|---|---|
| ![Feed](docs/screenshots/01-feed.png) | ![Chat](docs/screenshots/04-chat.png) |

More screenshots are listed in [`docs/screenshots/README.md`](docs/screenshots/README.md).

## Features

- Sign up and log in (passwords are stored hashed)
- Post lost or found items: type, category, campus and building, date, details
- Automatic **match score** between lost and found posts (see below)
- Feed that shows the score on every post
- **Private chat** with the owner of a post, with unread-message notifications
- English and Korean interface, Korea University campus and building list
- Automatic tests (55 tests) and demo data

## How the score works

| Factor | Max points | Rule |
|---|---|---|
| Date | 30 | Same day = 30, fewer points each day apart, 0 at 7 days |
| Place | 30 | Same building = 30, same campus = 15, other campus = 0 |
| Item type | 25 | Same = 25, related = 12.5, unrelated = no match |
| Details | 15 | Shared words (color, brand, marks). 3 shared words = 15 |

A pair never matches if the item was found **before** it was lost, the posts are
more than 7 days apart, or the item types are unrelated. A score of **65 or more**
is a "possible match". Full explanation with an example: [`docs/SCORING.md`](docs/SCORING.md).

## Project structure

```
lost-and-found/
├── app.py              the website (Flask): signup, login, post form, feed, results, chat pages
├── matching.py         the scoring engine, plus the categories and the campus/building list
├── chat.py             chat logic: conversations, messages, unread counts
├── main.py             saves posts to posts.json; also a text-based version of the program
├── translations.py     English and Korean text, and Korean building names
├── load_sample_data.py fills the site with demo posts and users
├── requirements.txt    Python packages needed
├── templates/          the web pages (HTML)
├── sample_data/        demo posts and users
├── docs/               scoring explanation, user guide, screenshots
└── test_*.py           automatic tests
```

## Installation

You need **Python 3.9 or newer**. In a terminal inside the project folder:

```
py -m pip install -r requirements.txt        (Windows)
python3 -m pip install -r requirements.txt   (Mac / Linux)
```

The only dependency is **Flask** (see `requirements.txt`).

## Running the application

```
py app.py            (Windows; use python3 on Mac / Linux)
```

Open **http://127.0.0.1:5000** in your browser. Stop the site with Ctrl+C.

### Try it with the demo data

```
py load_sample_data.py
py app.py
```

Log in with `ana@korea.ac.kr`, `cem@korea.ac.kr`, `dan@korea.ac.kr` or
`eun@korea.ac.kr` (password for all: `demo1234`). The feed shows 11 sample posts with
4 matching pairs. To see the chat, open a private browser window, log in as a second
user and click **Message owner** under a post.

The loader refuses to overwrite existing data; use `py load_sample_data.py --force`
to replace your `posts.json` and `users.json`.

### Try it from scratch

Sign up two users (one normal and one private browser window), post a lost item with
one and a found item with the other (same type, building and date), then look at the
feed and the results page.

## Running the tests

```
py -m unittest -v
```

It should end with `OK` (55 tests: scoring rules, feed, chat, privacy, deployment
settings and sample data).

### Text-based version

`py main.py` runs the same matching in the terminal: it asks questions and prints
the points. It uses the same `matching.py`.

## Data and privacy

- Posts and users are saved in `posts.json` and `users.json`; chats and the secret
  key are in `instance/`. All of these are ignored by Git and never uploaded.
- Emails are never shown; chats show only names.

## Buildings

The campuses and buildings are `PLACES` in `matching.py`. The Korean names are
`NAMES_KO` in `translations.py`. Every building must be in both (a test checks it).
The names come from public campus guides and wiki pages, not an official list.
If you change the list, delete the old `posts.json`.

## Putting it online (PythonAnywhere, free)

1. Create a free **Beginner** account at pythonanywhere.com.
2. In a Bash console: `git clone <this repo> lost-and-found`, then
   `cd lost-and-found`, `python3 -m venv .venv`, `source .venv/bin/activate`,
   `pip install -r requirements.txt`.
3. Web tab -> Add a new web app -> **Manual configuration** (same Python version as
   the virtualenv). Set Source code and Working directory to
   `/home/USERNAME/lost-and-found` and Virtualenv to `/home/USERNAME/lost-and-found/.venv`.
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

The secret key is created automatically in `instance/secret_key.txt`, or set the
`SECRET_KEY` environment variable.

## Known limits / next steps

- Posts are stored in JSON files: fine for a pilot, replace with a database for scale.
- Sign-up does not verify email addresses and login attempts are not rate-limited.
- Chat has no blocking or reporting yet, and new messages are checked every 4 seconds.
- Planned: email or push notifications for new matches and messages.
