# Kometa: Overlays and Default Collections

Set up [Kometa](https://github.com/Kometa-Team/Kometa) (formerly Plex Meta Manager) to add poster overlays and a few automatic collections to a Plex movie library, without touching collections you built by hand.

- **Overlays:** resolution (4K / 1080p, HDR, Dolby Vision), rating badges (IMDb, TMDb, Rotten Tomatoes), award/top-list ribbons, and a post-credits-scene badge.
- **Collections:** seasonal (Christmas, Halloween, ...) and franchise collections.
- **Runs on a Mac**, against Plex on the NAS. The NAS only serves Plex; Kometa does the work on the Mac.
- **Secrets stay out of Git.** The config references `<<plextoken>>` and `<<tmdbkey>>`; the real values live in an untracked `.env` file.

Written against **Kometa 2.5.5** (November 2026).

## Files

| File | Purpose |
| --- | --- |
| `config.yml.template` | The Kometa config, with placeholders only. Copy it to `~/Kometa/config/config.yml`. |
| `.env.example` | The three values Kometa needs (NAS IP, Plex token, TMDb key). Copy it to `~/Kometa/config/.env` and fill it in. |
| `.gitignore` | Blocks `.env`, `config.yml`, logs and overlay images from this folder, in case one ever lands here. |

## How it fits together

```text
~/pleX/kometa/                  this repo: templates only, safe to push
~/Kometa/                       Kometa itself (git clone), never pushed
└── config/
    ├── config.yml              copied from config.yml.template
    ├── .env                    copied from .env.example, real secrets
    └── overlays/               Kometa's backups of your original posters (don't delete)
```

Kometa's own `.gitignore` ignores everything in `~/Kometa/config/`, so the real config and `.env` can't be committed there either.

## Requirements

- A Mac on the same network as the NAS
- **Python 3.12 or newer.** Kometa dropped 3.10 and 3.11; it's tested on 3.12 to 3.14. macOS's built-in `python3` is usually too old, but `uv` (below) downloads a suitable one for you.
- Git (`git --version`; if missing, accept the Command Line Tools prompt)
- Your **Plex token** (see [`auto-collections/README.md`](../auto-collections/README.md#3-get-your-plex-token) for how to find it)
- A free **TMDb v3 API key**: sign up at themoviedb.org, then **Settings → API → Create**, and copy the **API Key** (the short v3 key, not the long "Read Access Token").

Plex Pass isn't needed for overlays or collections. It is what fills the Edition field used by the edition badges.

## Setup

### 1. Install uv and Kometa

Kometa's install guide now uses [uv](https://docs.astral.sh/uv/) to manage Python and dependencies. In Terminal:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Open a new Terminal window, then:

```bash
cd ~
git clone https://github.com/Kometa-Team/Kometa
cd ~/Kometa
uv sync
```

`uv sync` creates a `.venv` inside `~/Kometa` and installs everything. Always run Kometa from `~/Kometa`, since it looks for fonts and defaults relative to that folder.

<details>
<summary>Prefer a plain venv and pip?</summary>

That still works, as long as Python is 3.12 or newer (for example from python.org or `brew install python@3.13`):

```bash
cd ~/Kometa
python3.13 -m venv kometa-venv
source kometa-venv/bin/activate
python -m pip install -r requirements.txt
```

Then use `python kometa.py ...` instead of `uv run python kometa.py ...` in the commands below.
</details>

### 2. Add the config and secrets

```bash
cp ~/pleX/kometa/config.yml.template ~/Kometa/config/config.yml
cp ~/pleX/kometa/.env.example ~/Kometa/config/.env
open -e ~/Kometa/config/.env
```

Fill in the three lines and save:

```env
KOMETA_PLEXIP=192.168.1.50
KOMETA_PLEXTOKEN=your-plex-token
KOMETA_TMDBKEY=your-tmdb-v3-key
```

Kometa loads `config/.env` at startup and turns each `KOMETA_<NAME>` into `<<name>>` in the config. Keep the names free of extra underscores (`<<plextoken>>` works, `<<plex_token>>` doesn't).

If the path to your clone of this repo isn't `~/pleX`, adjust the `cp` commands.

### 3. Turn off Plex's automatic collections

The franchise collections replace the ones Plex builds automatically from TMDb, and you'd otherwise end up with duplicates ("Alien Collection" from Plex next to "Alien" from Kometa).

1. In Plex Web, hover over **daniel's movies → ⋯ → Edit → Advanced**.
2. Set **Minimum automatic collection size** to its off setting (wording varies a little between Plex versions) and save.
3. Delete any automatic collections Plex already made. Do this **by hand** in Plex Web, one at a time, so you can see each one before it goes.

Kometa's docs suggest the `delete_collections` operation for step 3. **Don't use it here.** It matches on rules like "not managed by Kometa", which also describes Nightmare Inducing, Chemical Descent and the rest.

### 4. First run: overlays only

Start small. From `~/Kometa`:

```bash
uv run python kometa.py -r -ov -rl "daniel's movies"
```

- `-r` runs once now instead of waiting for a schedule.
- `-ov` runs overlay files only.
- `-rl` limits the run to one library.

The first overlay run touches every poster and can take a while. Check a few posters in Plex when it finishes.

### 5. Then collections

```bash
uv run python kometa.py -r -co -rl "daniel's movies"
```

`-co` runs collection files only. Seasonal collections only exist during their date window (so in December you'll see Christmas and New Year's, not Halloween). Franchise collections appear for any franchise where you own at least two movies.

### 6. Regular runs

After the first two passes, one command does everything:

```bash
uv run python kometa.py -r
```

Re-run whenever you add movies. Kometa only redraws posters whose overlay changed, so later runs are much faster.

## What's configured

### Overlays

| Overlay | Default file | Where on the poster | Data source |
| --- | --- | --- | --- |
| Resolution / HDR / Edition | `resolution` | Top left | Your media files (Plex's media info) and the Plex Edition field |
| Ratings | `ratings` | Left, centered vertically | IMDb, TMDb, and Plex's own Rotten Tomatoes score |
| Ribbon | `ribbon` | Bottom right | IMDb Top 250, Oscars, RT Certified Fresh, and other top lists |
| MediaStinger | `mediastinger` | Top right | TMDb keywords for after- and during-credits scenes |

### Ratings, and why your star ratings are safe

Plex has three rating fields per movie: **critic**, **audience**, and **user** (your own stars). Older Kometa setups had to copy outside scores into those fields with `mass_*_rating_update` operations before the ratings overlay could show them.

Kometa 2.5.5 can **fetch** scores directly while drawing the overlay. The template uses that:

```yaml
rating1: imdb            # fetched
rating2: tmdb            # fetched
rating3: plex_tomatoes   # read from the RT score Plex's agent already stored
```

So there are **no operations at all**, and nothing writes to any Plex rating field. `rating1/2/3` are just the three badge positions on the poster; they're unrelated to Plex's "user" field.

If you ever switch to the operations approach (commented out at the bottom of the library block in the template), only fill `critic` and `audience`. **Never add a `user:` entry** or a `mass_user_rating_update`; that would overwrite your own star ratings across the whole library.

Rotten Tomatoes through **MDBList** (`mdb_tomatoes`) or **OMDb** (`omdb_tomatoes`) needs an extra free API key. `plex_tomatoes` needs none, but only shows for movies where Plex has an RT score.

### Collections

| Collection set | Default file | Notes |
| --- | --- | --- |
| Seasonal | `seasonal` | 19 holidays and observances. Each appears only during its window and is deleted after. Disable one with `use_<key>: false` (for example `use_independence: false`). |
| Franchise | `franchise` | One collection per TMDb collection with 2+ owned movies. Sorted by release date. |

`use_separator: false` stops Kometa from adding divider collections like "Seasonal Collections" to the library.

### How your hand-built collections stay untouched

Kometa only changes collections that are defined in its config. It tags those with a `Kometa` label. Your collections from the `auto-collections` script aren't defined here and don't have that label, so Kometa lists them in the log as "unmanaged" and leaves them alone. The template is set up to keep it that way:

- **No `delete_collections` operation.** It's the one setting that can delete collections Kometa didn't make.
- **`delete_below_minimum` and `delete_not_scheduled`** only act on Kometa's own collections.
- **No name clashes.** None of the default seasonal or franchise names match your collection names. If you ever add a Kometa collection with the same name as one of yours, Kometa will take it over, so check names first.

Running the `auto-collections` script after Kometa is fine too. It only edits the collections in `collections.txt`.

## Undo overlays

Kometa keeps each original poster in `~/Kometa/config/overlays/` before drawing on it. To put the originals back:

1. In `~/Kometa/config/config.yml`, set `remove_overlays: true`.
2. Run `uv run python kometa.py -r -ov -rl "daniel's movies"`.
3. Set it back to `false`. While it's `true`, overlays are removed on **every** run.

Notes:

- **Don't delete `config/overlays/`.** Without those backups Kometa can't restore the originals.
- **Don't remove the `Overlay` label** Kometa puts on movies in Plex. It uses it to track which posters it has changed.
- **Changing a poster by hand while it has an overlay:** pick the new poster in Plex, then run overlays again. Kometa notices the new image and draws on it.

## Updating Kometa

```bash
cd ~/Kometa
git pull
uv sync
```

Your `config/` folder is untouched by updates. After a major version bump, check Kometa's release notes for renamed settings.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Install fails with Python version or dependency errors | You're on macOS's older Python. Use the `uv` commands above, or a Python 3.12+ venv. |
| Can't connect to Plex | Check `KOMETA_PLEXIP` in `~/Kometa/config/.env` is just the IP (no `http://`, no port), and the Mac is on the same network as the NAS. |
| Plex rejects the token (401 Unauthorized) | Plex token is wrong or was revoked. Get a fresh one and update `.env`. |
| TMDb says the API key is invalid | Use the short **v3 API Key**, not the long Read Access Token. |
| `<<plextoken>>` appears literally in the log | `.env` isn't in `~/Kometa/config/`, or the variable name is misspelled. |
| Library not found | The name in `config.yml` must match Plex exactly, including the apostrophe and capitalization. |
| Overlays look wrong after editing the config | Just run overlays again; Kometa redraws any poster whose overlay changed. `reapply_overlays: true` forces every poster, but is almost never needed. |
| Run is very slow | Normal for the first overlay run on a big library. Later runs are incremental. |
| Too many franchise collections | Raise the minimum: add `template_variables: {minimum_items: 3}` under `- default: franchise`. |

## Security

- The real token and TMDb key live only in `~/Kometa/config/.env`. Never paste them into `config.yml.template` or a commit.
- Kometa masks the token and API keys in its logs, but read a log before sharing it anyway.
- If a token leaks, go to your Plex account and use **Sign out of all devices** to issue new ones. A leaked TMDb key can be regenerated under **Settings → API**.

## References

- Kometa: <https://github.com/Kometa-Team/Kometa>
- Kometa docs: <https://kometa.wiki> (Defaults → Overlays / Collections, Config → Operations, Kometa → Run Commands & Environment Variables)
