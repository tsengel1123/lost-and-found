"""
auth.py - sign up and log in for the Lost & Found program.

Users are saved in users.json. Passwords are never saved as plain text:
we save a random "salt" and a scrambled "hash" of the password instead.
"""

import getpass
import hashlib
import json
import os
import secrets

USERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.json")
ITERATIONS = 200_000


def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        with open(USERS_FILE, encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Could not read {USERS_FILE}: {error}\nFix or delete the file and run again.")


def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as file:
        json.dump(users, file, indent=2)


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERATIONS
    ).hex()


def sign_up():
    users = load_users()
    print("\n--- Sign up ---")
    name = input("Name: ").strip()
    email = input("Email: ").strip().lower()
    if not name or "@" not in email:
        print("  Please enter a name and a valid email.")
        return None
    if email in users:
        print("  That email is already registered.")
        return None
    password = getpass.getpass("Password (6+ characters): ")
    if len(password) < 6:
        print("  Password is too short.")
        return None
    if password != getpass.getpass("Repeat password: "):
        print("  Passwords do not match.")
        return None
    salt = secrets.token_hex(16)
    users[email] = {"name": name, "salt": salt, "hash": hash_password(password, salt)}
    save_users(users)
    print("  Account created.")
    return {"name": name, "email": email}


def log_in():
    users = load_users()
    print("\n--- Log in ---")
    email = input("Email: ").strip().lower()
    password = getpass.getpass("Password: ")
    user = users.get(email)
    if user and secrets.compare_digest(hash_password(password, user["salt"]), user["hash"]):
        print(f"  Welcome, {user['name']}!")
        return {"name": user["name"], "email": email}
    print("  Wrong email or password.")
    return None


def welcome_screen():
    """Keep asking until the user logs in or signs up. Returns the user, or None to quit."""
    while True:
        print("\n1. Log in\n2. Sign up\n3. Quit")
        choice = input("Choose: ").strip()
        if choice == "1":
            user = log_in()
        elif choice == "2":
            user = sign_up()
        elif choice == "3":
            return None
        else:
            print("Please type 1, 2 or 3.")
            continue
        if user:
            return user
