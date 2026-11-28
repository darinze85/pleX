#!/usr/bin/env python3
"""Build Plex collections from a plain-text file (collections.txt).

Setup (once):
    python3 -m pip install plexapi

Usage:
    export PLEX_TOKEN="your-token-here"
    python3 build_collections.py            # DRY RUN: shows what would happen
    python3 build_collections.py --apply    # actually makes the changes

Safe to re-run: movies already in a collection are not added twice.
"""
import argparse
import difflib
import os
import re
import sys
import unicodedata

PLEX_URL = os.environ.get("PLEX_URL", "http://localhost:32400")
PLEX_TOKEN = os.environ.get("PLEX_TOKEN", "")
LIBRARY_NAME = os.environ.get("PLEX_LIBRARY", "Movies")

TITLE_RE = re.compile(r"^(.*?)\s*\((\d{4})\)\s*$")
ARTICLE_RE = re.compile(r"^(the|a|an) ")


# --------------------------------------------------------------------------
# Parsing and matching (no Plex needed for these)
# --------------------------------------------------------------------------
def norm(text):
    """Lowercase, strip accents and punctuation."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return text.strip()


def key(text):
    """norm() without a leading The / A / An."""
    return ARTICLE_RE.sub("", norm(text))


def parse_file(path):
    """Return a list of {"name", "summary", "titles"} dicts."""
    collections = []
    current = None
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            header = re.match(r"^\[(.+)\]$", line)
            if header:
                current = {"name": header.group(1).strip(), "summary": "", "titles": []}
                collections.append(current)
                continue
            if current is None:
                continue
            if line.lower().startswith("summary:"):
                text = line.split(":", 1)[1].strip()
                current["summary"] = text.replace("\\n", "\n")
                continue
            current["titles"].append(line)
    return collections


def split_title(line):
    m = TITLE_RE.match(line)
    if m:
        return m.group(1).strip(), int(m.group(2))
    return line.strip(), None


def build_index(movies):
    return [
        {"item": m, "key": key(m.title), "year": getattr(m, "year", None)}
        for m in movies
    ]


def year_gap(entry, year):
    if year is None or entry["year"] is None:
        return 0
    return abs(entry["year"] - year)


def find_movie(title, year, index):
    """Return (entry, how) or (None, None). Years may be off by one."""
    q = key(title)
    cands = [e for e in index if year_gap(e, year) <= 1]

    exact = [e for e in cands if e["key"] == q]
    if exact:
        return min(exact, key=lambda e: year_gap(e, year)), "exact"

    prefix = [e for e in cands if e["key"].startswith(q + " ")]
    if len(prefix) == 1:
        return prefix[0], "close"

    best, best_score = None, 0.0
    for e in cands:
        score = difflib.SequenceMatcher(None, q, e["key"]).ratio()
        if score > best_score:
            best, best_score = e, score
    if best is not None and best_score >= 0.88:
        return best, "close"
    return None, None


def suggestions(title, index):
    keys = {e["key"]: e for e in index}
    close = difflib.get_close_matches(key(title), list(keys), n=2, cutoff=0.6)
    return [f"{keys[k]['item'].title} ({keys[k]['year']})" for k in close]


# --------------------------------------------------------------------------
# Plex actions
# --------------------------------------------------------------------------
def set_summary(col, summary):
    try:
        col.editSummary(summary)
    except Exception:
        col.edit(**{"summary.value": summary, "summary.locked": 1})


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Build Plex collections from a text file.")
    ap.add_argument("--file", default=os.path.join(here, "collections.txt"))
    ap.add_argument("--apply", action="store_true", help="make changes (default is a dry run)")
    ap.add_argument("--only", help="only process the collection with this exact name")
    ap.add_argument("--keep-summaries", action="store_true",
                    help="do not overwrite summaries on existing collections")
    args = ap.parse_args()

    if not PLEX_TOKEN:
        sys.exit('PLEX_TOKEN is not set. Run:  export PLEX_TOKEN="your-token-here"')

    from plexapi.server import PlexServer  # imported late so the file parses without it

    wanted = parse_file(args.file)
    if args.only:
        wanted = [c for c in wanted if c["name"] == args.only]
        if not wanted:
            sys.exit(f'No collection named "{args.only}" in {args.file}')

    print(f"Connecting to {PLEX_URL} ...")
    plex = PlexServer(PLEX_URL, PLEX_TOKEN, timeout=60)
    names = [s.title for s in plex.library.sections()]
    if LIBRARY_NAME not in names:
        sys.exit(f'Library "{LIBRARY_NAME}" not found. Libraries on this server: {names}\n'
                 f'Set PLEX_LIBRARY to the right name.')
    section = plex.library.section(LIBRARY_NAME)
    index = build_index(section.all())
    existing = {c.title: c for c in section.collections()}
    print(f"Found {len(index)} movies and {len(existing)} collections in '{LIBRARY_NAME}'.")
    print("MODE:", "APPLY (changes will be made)" if args.apply else "DRY RUN (nothing will change)")

    total_missing = 0
    for spec in wanted:
        name = spec["name"]
        print(f"\n=== {name} ===")
        matched, missing = [], []
        for line in spec["titles"]:
            title, year = split_title(line)
            entry, how = find_movie(title, year, index)
            if entry is None:
                missing.append((line, suggestions(title, index)))
            else:
                matched.append(entry["item"])
                if how != "exact":
                    print(f"  ~ '{line}' matched to '{entry['item'].title} ({entry['year']})'")
        total_missing += len(missing)

        col = existing.get(name)
        if spec["titles"]:
            have = {i.ratingKey for i in col.items()} if col is not None else set()
            new = [m for m in matched if m.ratingKey not in have]
            verb = "Would add" if not args.apply else "Adding"
            where = "to existing collection" if col is not None else "to NEW collection"
            print(f"  {verb} {len(new)} movie(s) {where} ({len(matched) - len(new)} already there)")
            if args.apply and new:
                if col is None:
                    col = section.createCollection(title=name, items=new)
                    existing[name] = col
                else:
                    col.addItems(new)
        elif col is None:
            print("  (summary-only entry, but no collection with this exact name exists yet)")

        if spec["summary"] and col is not None and not args.keep_summaries:
            print("  " + ("Setting summary" if args.apply else "Would set summary"))
            if args.apply:
                set_summary(col, spec["summary"])
        elif spec["summary"] and col is None and spec["titles"] and args.apply:
            print("  (summary not set: collection was not created)")

        for line, sugg in missing:
            hint = f"  -- did you mean: {', '.join(sugg)}" if sugg else ""
            print(f"  ! not found in library: {line}{hint}")

    print(f"\nDone. {total_missing} title(s) were not found" +
          (" - fix the names in collections.txt and run again." if total_missing else "."))
    if not args.apply:
        print("This was a dry run. Re-run with --apply to make the changes.")


if __name__ == "__main__":
    main()
