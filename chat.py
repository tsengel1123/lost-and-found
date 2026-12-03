"""
chat.py - private messages between two people.

Someone who thinks a post matches their item can message the post's owner
WITHOUT either of them ever seeing the other's email address.

One conversation exists for every (post, person who started the chat) pair.
Conversations are saved in instance/chats.json (the instance/ folder is ignored
by Git, so private messages never end up on GitHub). A conversation looks like:

    {"id": 1, "post_id": 3,
     "starter": "ana@korea.ac.kr",     # who clicked "Message owner"
     "owner":   "cem@korea.ac.kr",     # who wrote the post
     "created": "2026-12-03T10:15:00+00:00",
     "messages": [{"sender": "ana@korea.ac.kr", "text": "Hi!", "time": "..."}],
     "read": {"ana@korea.ac.kr": 1, "cem@korea.ac.kr": 0}}   # messages each person has seen

Every message stores WHO SENT IT (the `sender` email). The pages compare that
with the logged-in user to decide if a message is "mine" (right side) or
"theirs" (left side).
"""

import datetime as dt
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHATS_FILE = os.path.join(BASE_DIR, "instance", "chats.json")

MAX_MESSAGE_LENGTH = 1000
MAX_MESSAGES_PER_CHAT = 500


# ---------------------------------------------------------------------------
# Saving and loading
# ---------------------------------------------------------------------------

def load_chats():
    if not os.path.exists(CHATS_FILE):
        return []
    with open(CHATS_FILE, encoding="utf-8") as file:
        return json.load(file)


def save_chats(chats):
    os.makedirs(os.path.dirname(CHATS_FILE), exist_ok=True)
    temp_file = CHATS_FILE + ".tmp"  # write first, then swap in (never half-written)
    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(chats, file, indent=2)
    os.replace(temp_file, CHATS_FILE)


# ---------------------------------------------------------------------------
# Working with conversations (these change the list you pass in; the caller saves it)
# ---------------------------------------------------------------------------

def now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def get_chat(chats, chat_id):
    return next((chat for chat in chats if chat["id"] == chat_id), None)


def find_or_create_chat(chats, post_id, starter, owner):
    """Return the conversation about `post_id` started by `starter`, creating it if needed."""
    if starter == owner:
        raise ValueError("You can't start a chat with yourself.")
    for chat in chats:
        if chat["post_id"] == post_id and chat["starter"] == starter:
            return chat
    chat = {
        "id": max((c["id"] for c in chats), default=0) + 1,
        "post_id": post_id,
        "starter": starter,
        "owner": owner,
        "created": now_iso(),
        "messages": [],
        "read": {starter: 0, owner: 0},
    }
    chats.append(chat)
    return chat


def is_participant(chat, email):
    return email in (chat["starter"], chat["owner"])


def other_person(chat, email):
    return chat["owner"] if email == chat["starter"] else chat["starter"]


def add_message(chat, sender, text):
    """Add a message from `sender`. Raises ValueError if it is empty, too long, or the chat is full."""
    text = str(text).strip()
    if not text or len(text) > MAX_MESSAGE_LENGTH:
        raise ValueError("Message is empty or too long.")
    if len(chat["messages"]) >= MAX_MESSAGES_PER_CHAT:
        raise ValueError("This conversation is full.")
    if not is_participant(chat, sender):
        raise ValueError("Not part of this conversation.")
    message = {"sender": sender, "text": text, "time": now_iso()}
    chat["messages"].append(message)
    chat["read"][sender] = len(chat["messages"])  # you have seen your own message
    return message


def mark_read(chat, email):
    chat["read"][email] = len(chat["messages"])


def unread_count(chat, email):
    """How many messages from the OTHER person this user has not opened yet."""
    seen = chat["read"].get(email, 0)
    return sum(1 for m in chat["messages"][seen:] if m["sender"] != email)


def total_unread(chats, email):
    return sum(unread_count(c, email) for c in chats if is_participant(c, email))


def chats_for(chats, email):
    """The conversations of one user, most recent activity first."""
    mine = [c for c in chats if is_participant(c, email)]
    return sorted(mine, key=lambda c: c["messages"][-1]["time"] if c["messages"] else c["created"], reverse=True)
