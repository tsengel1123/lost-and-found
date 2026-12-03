"""
main.py - the Lost & Found program you run.

    python main.py

It asks the user questions, creates a post from the answers, saves it in
posts.json, scores it against all opposite posts using matching.py, and
shows the points. Matches at or above the threshold trigger a notification.
"""

import datetime as dt
import json
import os
import threading

from matching import (
    CATEGORIES,
    DEFAULT_SETTINGS,
    PLACES,
    Match,
    Post,
    ScoreResult,
    find_all_matches,
    find_matches,
)

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "posts.json")
SETTINGS = DEFAULT_SETTINGS

# Used by the website so two people saving at the same moment cannot overwrite each other.
DATA_LOCK = threading.Lock()


# ---------------------------------------------------------------------------
# Saving and loading posts (a simple JSON file; a database can replace this later)
# ---------------------------------------------------------------------------

def load_posts():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, encoding="utf-8") as file:
            return [Post.from_dict(item) for item in json.load(file)]
    except (OSError, ValueError, TypeError) as error:
        # Stop instead of continuing, so we never overwrite data we couldn't read.
        raise SystemExit(f"Could not read {DATA_FILE}: {error}\nFix or delete the file and run again.")


def save_posts(posts):
    # Write to a temporary file first, then swap it in. If the server stops in the
    # middle of saving, the old posts.json is still intact (never half-written).
    temp_file = DATA_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump([post.to_dict() for post in posts], file, indent=2)
    os.replace(temp_file, DATA_FILE)


def next_id(posts):
    return max((post.id for post in posts), default=0) + 1


# ---------------------------------------------------------------------------
# Asking the user for input (each question repeats until the answer is valid)
# ---------------------------------------------------------------------------

def ask_text(prompt, required=True):
    while True:
        answer = input(prompt).strip()
        if answer or not required:
            return answer
        print("  Please type something.")


def ask_choice(prompt, options):
    print(prompt)
    for number, option in enumerate(options, 1):
        print(f"  {number}. {option}")
    while True:
        answer = input("Number: ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]
        print(f"  Please type a number from 1 to {len(options)}.")


def ask_date(prompt):
    while True:
        answer = input(f"{prompt} (YYYY-MM-DD, press Enter for today): ").strip()
        if not answer:
            return dt.date.today()
        try:
            value = dt.date.fromisoformat(answer)
        except ValueError:
            print("  Invalid date. Example: 2026-11-30")
            continue
        if value > dt.date.today():
            print("  The date can't be in the future.")
            continue
        return value


def ask_post():
    """Ask all the questions and build a Post from the answers."""
    kind = ask_choice("\nDid you lose or find the item?", ["lost", "found"])
    category = ask_choice("\nItem type:", CATEGORIES)
    campus = ask_choice("\nCampus:", list(PLACES))
    building = ask_choice("\nBuilding:", PLACES[campus])
    date = ask_date("\nDate it was " + kind)
    details = ask_text("Details (color, brand, marks, what's inside): ", required=False)
    contact = ask_text("Your contact (email or phone): ")
    return Post(kind, category, campus, building, date, details, contact)


# ---------------------------------------------------------------------------
# Showing results
# ---------------------------------------------------------------------------

def describe(post):
    return f"{post.type.upper()} #{post.id}: {post.category} at {post.building} ({post.campus}) on {post.date}"


def print_points(result: ScoreResult):
    s = SETTINGS
    print(f"      Date      {result.date_points:5.1f} / {s.points_date:g}")
    print(f"      Place     {result.place_points:5.1f} / {s.points_place:g}")
    print(f"      Item type {result.category_points:5.1f} / {s.points_category:g}")
    print(f"      Details   {result.details_points:5.1f} / {s.points_details:g}")


def print_match(match: Match):
    print(f"\n  Score {match.result.total:.1f} / 100  ->  POSSIBLE MATCH")
    print(f"    {describe(match.post)}")
    if match.post.details:
        print(f"    Details: {match.post.details}")
    print(f"    Contact: {match.post.contact}")
    print_points(match.result)


def notify(contact, message):
    """
    Placeholder notification. Right now it only prints.
    Later, replace the print with code that sends an email, SMS or app notification.
    """
    print(f"  [NOTIFICATION to {contact}] {message}")


# ---------------------------------------------------------------------------
# Menu actions
# ---------------------------------------------------------------------------

def add_post(posts):
    post = ask_post()
    post.id = next_id(posts)
    posts.append(post)
    save_posts(posts)
    print(f"\nSaved as post #{post.id}.")

    matches = find_matches(post, posts, SETTINGS)
    if not matches:
        print(f"No matches at or above {SETTINGS.threshold:g} yet. "
              "You will be notified when a matching post appears.")
        return

    print(f"\nFound {len(matches)} possible match(es) (threshold {SETTINGS.threshold:g}):")
    for match in matches:
        print_match(match)
        # Tell the owner of the older post that a new matching post exists.
        notify(
            match.post.contact,
            f"A new {post.type} post (#{post.id}) may match your {match.post.type} "
            f"post #{match.post.id} (score {match.result.total:.1f}/100).",
        )


def list_posts(posts):
    if not posts:
        print("\nNo posts yet.")
        return
    print()
    for post in posts:
        print(describe(post))
        print(f"    Details: {post.details or '-'} | Contact: {post.contact}")


def show_all_matches(posts):
    pairs = find_all_matches(posts, SETTINGS)
    if not pairs:
        print(f"\nNo lost/found pairs reach the threshold of {SETTINGS.threshold:g}.")
        return
    for lost, found, result in pairs:
        print(f"\nScore {result.total:.1f} / 100")
        print(f"  {describe(lost)}")
        print(f"  {describe(found)}")
        print_points(result)


def delete_post(posts):
    list_posts(posts)
    if not posts:
        return
    answer = input("\nNumber of the post to delete (Enter to cancel): ").strip()
    if not answer.isdigit():
        return
    for post in posts:
        if post.id == int(answer):
            posts.remove(post)
            save_posts(posts)
            print(f"Deleted post #{post.id}.")
            return
    print("No post with that number.")


def main():
    posts = load_posts()
    actions = {
        "1": ("Add a post and find matches", add_post),
        "2": ("List all posts", list_posts),
        "3": ("Show all matches", show_all_matches),
        "4": ("Delete a post", delete_post),
    }
    print("=== Lost & Found Matching ===")
    try:
        while True:
            print("\nMenu")
            for key, (label, _) in actions.items():
                print(f"  {key}. {label}")
            print("  5. Quit")
            choice = input("Choose: ").strip()
            if choice == "5":
                break
            if choice in actions:
                actions[choice][1](posts)
            else:
                print("Please type 1, 2, 3, 4 or 5.")
    except (KeyboardInterrupt, EOFError):
        pass
    print("\nGoodbye!")


if __name__ == "__main__":
    main()
