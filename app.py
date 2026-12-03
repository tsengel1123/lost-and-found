import datetime as dt
import json
import os
import secrets
from functools import wraps
from urllib.parse import urlparse

from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import chat as chatlib
from main import DATA_LOCK, load_posts, next_id, save_posts
from matching import CATEGORIES, DEFAULT_SETTINGS, PLACES, Post, find_matches
from translations import t, tc

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_secret_key(folder=os.path.join(BASE_DIR, "instance")):
    """The secret key signs the login cookies, so it must stay private.
    Use the SECRET_KEY environment variable if set; otherwise create a random key
    once and keep it in instance/secret_key.txt (that folder is ignored by Git,
    so the key never goes to GitHub)."""
    key = os.environ.get("SECRET_KEY")
    if key:
        return key
    path = os.path.join(folder, "secret_key.txt")
    try:
        with open(path, encoding="utf-8") as file:
            key = file.read().strip()
        if key:
            return key
    except OSError:
        pass
    key = secrets.token_hex(32)
    os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(key)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key


app = Flask(__name__)
app.secret_key = load_secret_key()
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,                            # JavaScript can't read the cookie
    SESSION_COOKIE_SAMESITE="Lax",                           # helps against forged requests
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",  # set to 1 on the online (HTTPS) site
    MAX_CONTENT_LENGTH=64 * 1024,                            # reject huge uploads
)

USERS_FILE = os.path.join(BASE_DIR, "users.json")


KOREA_TIME = dt.timezone(dt.timedelta(hours=9))  # Korea has no daylight saving time


@app.template_filter("kst")
def kst(iso_time):
    """Show a saved UTC time in Korean time, e.g. '12-03 19:15'."""
    try:
        return dt.datetime.fromisoformat(iso_time).astimezone(KOREA_TIME).strftime("%m-%d %H:%M")
    except (TypeError, ValueError):
        return ""


def unread_messages():
    """Number of unread chat messages for the logged-in user (badge in the menu)."""
    if "user_email" not in session:
        return 0
    return chatlib.total_unread(chatlib.load_chats(), session["user_email"])


@app.context_processor
def inject_translation_helpers():
    return {"t": t, "tc": tc, "unread_messages": unread_messages}


def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, encoding="utf-8") as file:
        return json.load(file)


def save_users(users):
    temp_file = USERS_FILE + ".tmp"  # write first, then swap in (never half-written)
    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(users, file, indent=2)
    os.replace(temp_file, USERS_FILE)


def reset_session():
    """Clear the login but keep the chosen language."""
    lang = session.get("lang")
    session.clear()
    if lang:
        session["lang"] = lang


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_email" not in session:
            flash(t("flash_login_first"))
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def feed_scores(posts, email):
    """Match score shown at the bottom of each post in the feed.
    Returns {post id: best Match, or None if there is nothing to compare with}.
      - someone else's post: its best score against MY posts
      - my own post:         its best score against OTHER people's posts"""
    mine = [p for p in posts if p.contact == email]
    others = [p for p in posts if p.contact != email]
    scores = {}
    for p in posts:
        partners = others if p.contact == email else mine
        found = find_matches(p, partners, DEFAULT_SETTINGS, only_matches=False)
        scores[p.id] = found[0] if found else None  # best score first
    return scores


@app.route("/lang/<code>")
def set_language(code):
    if code in ("en", "ko"):
        session["lang"] = code
    ref = request.referrer
    if ref and urlparse(ref).netloc == request.host:
        return redirect(ref)
    return redirect(url_for("index"))


@app.route("/")
def index():
    posts = sorted(load_posts(), key=lambda p: p.id, reverse=True)
    email = session.get("user_email")
    scores = feed_scores(posts, email) if email else {}
    return render_template("index.html", posts=posts, scores=scores,
                           email=email, settings=DEFAULT_SETTINGS)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        with DATA_LOCK:
            users = load_users()
            if not name or "@" not in email or len(password) < 6:
                flash(t("flash_signup_invalid"))
            elif email in users:
                flash(t("flash_email_taken"))
            else:
                users[email] = {"name": name,
                                "password_hash": generate_password_hash(password)}
                save_users(users)
                flash(t("flash_account_created"))
                return redirect(url_for("login"))
    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        user = load_users().get(email)
        if user and check_password_hash(user["password_hash"], password):
            reset_session()
            session["user_email"] = email
            session["user_name"] = user["name"]
            return redirect(url_for("index"))
        flash(t("flash_wrong_login"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    reset_session()
    return redirect(url_for("index"))


@app.route("/post", methods=["GET", "POST"])
@login_required
def post():
    today = dt.date.today()
    if request.method == "POST":
        f = request.form
        kind = f.get("type")
        category = f.get("category")
        campus, _, building = f.get("place", "").partition("|")
        try:
            date = dt.date.fromisoformat(f.get("date", ""))
        except ValueError:
            date = None

        if (kind not in ("lost", "found") or category not in CATEGORIES
                or building not in PLACES.get(campus, [])
                or date is None or date > today):
            flash(t("flash_form_invalid"))
        else:
            new_post = Post(kind, category, campus, building, date,
                            f.get("details", "").strip()[:500], session["user_email"])
            with DATA_LOCK:
                posts = load_posts()
                new_post.id = next_id(posts)
                posts.append(new_post)
                save_posts(posts)
            return redirect(url_for("results", post_id=new_post.id))

    return render_template("post.html", categories=CATEGORIES,
                           places=PLACES, today=today.isoformat())


@app.route("/results/<int:post_id>")
@login_required
def results(post_id):
    posts = load_posts()
    this_post = next((p for p in posts if p.id == post_id), None)
    if this_post is None:
        abort(404)
    if this_post.contact != session["user_email"]:
        abort(403)
    matches = find_matches(this_post, posts, DEFAULT_SETTINGS)
    return render_template("results.html", post=this_post, matches=matches,
                           threshold=DEFAULT_SETTINGS.threshold)


# ---------------------------------------------------------------------------
# Chat: private messages between a post's owner and someone who thinks it matches.
# Emails are never shown; people only see each other's NAME.
# ---------------------------------------------------------------------------

def display_name(email, users=None):
    users = load_users() if users is None else users
    return users.get(email, {}).get("name") or t("chat_unknown_user")


def get_my_chat(chats, chat_id, me):
    """Find a conversation and make sure the logged-in user is one of the two people."""
    chat = chatlib.get_chat(chats, chat_id)
    if chat is None:
        abort(404)
    if not chatlib.is_participant(chat, me):
        abort(403)
    return chat


@app.route("/chat/start/<int:post_id>", methods=["POST"])
@login_required
def chat_start(post_id):
    me = session["user_email"]
    this_post = next((p for p in load_posts() if p.id == post_id), None)
    if this_post is None:
        abort(404)
    if this_post.contact == me:
        flash(t("chat_own_post"))
        return redirect(url_for("index"))
    with DATA_LOCK:
        chats = chatlib.load_chats()
        chat = chatlib.find_or_create_chat(chats, post_id, me, this_post.contact)
        chatlib.save_chats(chats)
    return redirect(url_for("chat_view", chat_id=chat["id"]))


@app.route("/messages")
@login_required
def inbox():
    me = session["user_email"]
    posts = {p.id: p for p in load_posts()}
    users = load_users()
    rows = []
    for chat in chatlib.chats_for(chatlib.load_chats(), me):
        rows.append({
            "chat": chat,
            "post": posts.get(chat["post_id"]),
            "other": display_name(chatlib.other_person(chat, me), users),
            "unread": chatlib.unread_count(chat, me),
            "last": chat["messages"][-1] if chat["messages"] else None,
        })
    return render_template("messages.html", rows=rows, me=me)


@app.route("/chat/<int:chat_id>")
@login_required
def chat_view(chat_id):
    me = session["user_email"]
    with DATA_LOCK:
        chats = chatlib.load_chats()
        chat = get_my_chat(chats, chat_id, me)
        chatlib.mark_read(chat, me)  # opening the chat = you have read everything
        chatlib.save_chats(chats)
    this_post = next((p for p in load_posts() if p.id == chat["post_id"]), None)
    return render_template("chat.html", chat=chat, post=this_post, me=me,
                           other_name=display_name(chatlib.other_person(chat, me)),
                           max_length=chatlib.MAX_MESSAGE_LENGTH)


@app.route("/chat/<int:chat_id>/send", methods=["POST"])
@login_required
def chat_send(chat_id):
    me = session["user_email"]
    with DATA_LOCK:
        chats = chatlib.load_chats()
        chat = get_my_chat(chats, chat_id, me)
        try:
            chatlib.add_message(chat, me, request.form.get("text", ""))
        except ValueError:
            flash(t("chat_invalid", max=chatlib.MAX_MESSAGE_LENGTH))
        else:
            chatlib.save_chats(chats)
    return redirect(url_for("chat_view", chat_id=chat_id))


@app.route("/chat/<int:chat_id>/poll")
@login_required
def chat_poll(chat_id):
    """The chat page asks this every few seconds: 'any messages after the first N?'"""
    me = session["user_email"]
    after = max(0, request.args.get("after", 0, type=int))
    with DATA_LOCK:
        chats = chatlib.load_chats()
        chat = get_my_chat(chats, chat_id, me)
        new_messages = chat["messages"][after:]
        if new_messages:
            chatlib.mark_read(chat, me)
            chatlib.save_chats(chats)
    other_name = display_name(chatlib.other_person(chat, me))
    return jsonify({
        "count": len(chat["messages"]),
        "messages": [{"mine": m["sender"] == me,
                      "name": t("chat_you") if m["sender"] == me else other_name,
                      "text": m["text"], "time": kst(m["time"])} for m in new_messages],
    })


if __name__ == "__main__":
    app.run(debug=True)
