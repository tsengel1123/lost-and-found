import datetime as dt
import json
import os
import threading
from functools import wraps
from urllib.parse import urlparse

from flask import (Flask, abort, flash, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from main import load_posts, next_id, save_posts
from matching import CATEGORIES, DEFAULT_SETTINGS, PLACES, Post, find_matches
from translations import t, tc

app = Flask(__name__)
app.secret_key = "change-this-to-a-long-random-string"

USERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.json")
DATA_LOCK = threading.Lock()  # makes simultaneous requests take turns when saving


@app.context_processor
def inject_translation_helpers():
    return {"t": t, "tc": tc}


def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, encoding="utf-8") as file:
        return json.load(file)


def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as file:
        json.dump(users, file, indent=2)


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
    return render_template("index.html", posts=posts)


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
                            f.get("details", "").strip(), session["user_email"])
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


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False)











