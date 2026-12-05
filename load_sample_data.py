"""
load_sample_data.py - fill the website with demo posts and demo users.

    python load_sample_data.py            (refuses to overwrite existing data)
    python load_sample_data.py --force    (replaces posts.json and users.json)

It copies sample_data/sample_posts.json -> posts.json and
sample_data/sample_users.json -> users.json. Then start the site with
`python app.py` and log in as one of the demo users (password for all: demo1234):
ana@korea.ac.kr, cem@korea.ac.kr, dan@korea.ac.kr or eun@korea.ac.kr.
"""

import os
import shutil
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COPIES = [("sample_posts.json", "posts.json"), ("sample_users.json", "users.json")]


def load_sample_data(target_dir=BASE_DIR, force=False):
    """Copy the sample files into `target_dir`. Returns the list of files written."""
    existing = [name for _, name in COPIES if os.path.exists(os.path.join(target_dir, name))]
    if existing and not force:
        raise FileExistsError(", ".join(existing))
    written = []
    for source, name in COPIES:
        destination = os.path.join(target_dir, name)
        shutil.copyfile(os.path.join(BASE_DIR, "sample_data", source), destination)
        written.append(destination)
    return written


if __name__ == "__main__":
    try:
        files = load_sample_data(force="--force" in sys.argv)
    except FileExistsError as error:
        sys.exit(f"Not changed: {error} already exist(s). Run again with --force to replace them.")
    print("Demo data written:", ", ".join(os.path.basename(f) for f in files))
    print("Start the site with: python app.py")
    print("Log in as ana@korea.ac.kr (password demo1234)")
