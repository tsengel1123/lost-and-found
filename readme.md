# Lost & Found Matching

A Python program that compares lost-item posts with found-item posts and gives
each pair a match score from 0 to 100. When the score reaches the threshold
(65 by default), the owner is notified.

## How the score works

| Factor | Max points | Rule |
|---|---|---|
| Date | 30 | Same day = 30, fewer points each day apart, 0 at 7 days |
| Place | 30 | Same building = 30, same campus = 15, other campus = 0 |
| Item type | 25 | Same = 25, related = 12.5, unrelated = no match |
| Details | 15 | Shared words (color, brand, marks). 3 shared words = 15 |

A pair never matches if the item was found **before** it was lost, the posts are
more than 7 days apart, or the item types are unrelated.

## Files

| File | What it is |
|---|---|
| `matching.py` | The scoring engine (all rules and settings live here) |
| `main.py` | The program you run. Asks questions, shows points |
| `test_matching.py` | Automatic tests that check the scoring |

## How to run

You need Python 3.8 or newer.

```
python main.py                  # start the program
python -m unittest -v           # run the tests
```

On some computers use `python3` or `py` instead of `python`.

## Changing the scoring

Open `matching.py`:

- `Settings` holds every number (threshold, points, days).
- `CATEGORIES` and `RELATED_CATEGORIES` list the item types.
- `PLACES` lists the campuses and buildings. **Replace the example buildings with your real ones.**

## Next steps

- Replace the `notify()` function in `main.py` with real email or SMS sending.
- Replace `posts.json` with a shared database so all users see the same posts.
- Build a web page (for example with Flask) that calls `find_matches()` from `matching.py`.
