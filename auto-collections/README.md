# Building Auto Collections on Plex

Build themed Plex collections (and their summaries) from a plain-text file instead of tagging movies by hand. A small Python script reads `collections.txt`, finds each title in a Plex movie library, and adds it to the right collection.

- Safe to re-run: movies already in a collection are never added twice.
- Dry run by default: nothing changes until `--apply` is passed.
- Works with any Plex server on your network. No Plex Pass needed for collections.

## Files

| File | Purpose |
| --- | --- |
| `build_collections.py` | The script. Connects to Plex, matches titles, creates and fills collections. |
| `collections.txt` | Your collections: names, summaries, and one movie per line. Edit this anytime. |

## Requirements

- Python 3 and the `plexapi` library
- A Plex server reachable from the machine running the script (same network)
- Your Plex token (see below)

## macOS notes

Everything in this project runs in the built-in **Terminal** app (Applications → Utilities → Terminal, or press `Cmd + Space` and type "Terminal"). PowerShell is optional.

### Check Python and Git

```bash
python3 --version
git --version
```

If either command isn't found, macOS offers to install the Command Line Tools. Accept the prompt, or run `xcode-select --install`, then try again. You can also install Python from [python.org](https://www.python.org/downloads/).

### Optional: use PowerShell on a Mac

The default Terminal shell (zsh) is all you need. If you prefer PowerShell 7:

1. **Find your Mac's chip type:**
   ```bash
   uname -m
   ```
   `arm64` means Apple silicon (M-series). `x86_64` means Intel.
2. **Download the installer.** Go to PowerShell's stable release page at <https://aka.ms/powershell-release?tag=stable> and download the macOS `.pkg` that matches your chip (`osx-arm64` or `osx-x64`). PowerShell 7 needs a recent macOS (13 or later).
3. **Run the `.pkg`** and follow the installer. If macOS blocks it, open **System Settings → Privacy & Security** and choose **Open Anyway**.
4. **Start PowerShell.** Open a new Terminal window and run:
   ```bash
   pwsh
   ```
   Confirm the version with `$PSVersionTable.PSVersion`. Type `exit` to go back to the normal shell.

> **Homebrew note:** Homebrew's `powershell` cask has been deprecated and disabled as of 2026-09-01, so `brew install --cask powershell` no longer works. A community-maintained `brew install powershell` formula exists, but it builds from source. The `.pkg` download above is the simpler route.

### Terminal vs. PowerShell commands

The steps below are written for Terminal (zsh/bash). In PowerShell, set environment variables differently; everything else is the same.

| Task | Terminal (zsh / bash) | PowerShell (`pwsh`) |
| --- | --- | --- |
| Go to the folder | `cd path/to/folder` | `Set-Location path/to/folder` (or `cd`) |
| Install the library | `python3 -m pip install plexapi` | same |
| Set the token | `export PLEX_TOKEN="your-token-here"` | `$env:PLEX_TOKEN = "your-token-here"` |
| Set the server address | `export PLEX_URL="http://<SERVER-IP>:32400"` | `$env:PLEX_URL = "http://<SERVER-IP>:32400"` |
| Set the library name | `export PLEX_LIBRARY="Library Name"` | `$env:PLEX_LIBRARY = "Library Name"` |
| List movie folders | `ls -1 /Volumes/<share>/Movies > ~/Desktop/movies.txt` | `Get-ChildItem /Volumes/<share>/Movies -Name > ~/Desktop/movies.txt` |
| Dry run | `python3 build_collections.py` | same |
| Apply changes | `python3 build_collections.py --apply` | same |

Variables set in either shell last only for that Terminal window. Open a new window and you'll need to set them again.

## Setup

### 1. (Optional) Export a list of your movie titles

Handy for brainstorming collections or spotting filename problems. On macOS, with the NAS share mounted in Finder (**Go → Connect to Server → `smb://<NAS-IP>`**):

```bash
ls /Volumes                                   # find the mounted share name
ls -1 /Volumes/<share>/Movies > ~/Desktop/movies.txt
```

Folder names that already include the year (`Movie Title (1999)`) make matching easiest.

### 2. Install the library

```bash
python3 -m pip install plexapi
```

### 3. Get your Plex token

In Plex Web, open any movie, click `⋯` → **Get Info** → **View XML**. In the new tab's address bar, copy the value after `X-Plex-Token=` (up to the next `&`, if any).

> **Treat the token like a password.** Never paste it into chats or commit it to Git. If it leaks, go to your Plex account and use **Sign out of all devices** to issue new tokens.

### 4. Set environment variables

```bash
cd path/to/this/folder
export PLEX_TOKEN="your-token-here"
export PLEX_URL="http://<SERVER-IP>:32400"
export PLEX_LIBRARY="Name Of Your Movie Library"
```

`PLEX_LIBRARY` must match the library name exactly as it appears in Plex (the default is `Movies`). The script lists the libraries it finds if the name is wrong. These variables last only for the current Terminal window.

### 5. Dry run, then apply

```bash
python3 build_collections.py            # dry run: shows what would happen
python3 build_collections.py --apply    # makes the changes
```

## `collections.txt` format

```text
# Lines starting with # are ignored

[Collection Name]
summary: Tagline here.\n\nSummary text here.
Movie Title (Year)
Another Movie (Year)

[Hand-Built Collection]
summary: Only sets the summary; no titles listed, so the collection is left as-is.
```

- `\n` in a summary becomes a line break. Plex has no separate tagline field, so use the tagline as the first line.
- A collection with a summary and **no titles** is "summary-only": the script sets its summary but never adds or removes movies. This is useful for collections you built by hand. The name must match exactly.
- To add a movie later, add a line and re-run with `--apply`.

## How matching works

- Titles are compared after lowercasing and stripping punctuation, accents, and a leading *The / A / An*.
- Years may be off by one from Plex's metadata, and the year separates same-name films (the two `Suspiria`s, the two `Drive`s).
- Matches that aren't exact are printed with a `~` so you can eyeball them.
- Titles not found are printed with `!` and a "did you mean" suggestion.

## Options

| Flag | What it does |
| --- | --- |
| `--apply` | Actually make changes (default is a dry run). |
| `--only "Name"` | Process just one collection, matched by exact name. |
| `--keep-summaries` | Don't overwrite summaries on existing collections. |
| `--file path` | Use a different collections file. |

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `401 Unauthorized` | The token is wrong or was revoked. Fetch a fresh one (step 3) and `export` it again. Make sure the placeholder text isn't still in the quotes. |
| `Library "Movies" not found` | Set `PLEX_LIBRARY` to the exact library name the error message lists. |
| Can't connect | The computer must be on the same network as the server, and `PLEX_URL` must include the port (`:32400`). |
| A title is reported as not found | Check the name and year in `collections.txt`, then check how Plex itself matched the file (use **Fix Match** on the movie if it's wrong). Filenames with a missing parenthesis or year also confuse Plex. |
| Movies seem to vanish from the main library | In the library's **Edit → Advanced → Collections** setting, choose the option that shows items *and* collections. |

## Doing it by hand instead

Select movies in Plex's grid view, click the pencil (Edit) icon, open the **Tags** tab, and type the collection name in the **Collection** field. Movies sharing the same name are grouped together. Deleting a collection only removes the grouping; the movies and files stay.

## Other approaches

- **Smart collections** (built into Plex): rule-based collections that fill themselves from metadata such as genre, year, or runtime. Good for things like "Under 95 Minutes" but can't handle subjective themes.
- **Kometa** (formerly Plex Meta Manager): a heavier tool that builds collections from external lists and YAML config.
- **This script**: best for hand-picked, subjective collections you want to keep in a simple text file.

## Collection ideas

A few themes that worked well: *Nightmare Inducing*, *Anxiety Inducing*, *Fever Dream*, *Time Loops & Broken Reality*, *Neon & Rain*, *Spiraling*, *Love Is a Hostage Situation*, *Gambling, Greed & Bad Bets*, *Teen Movies With Teeth*, *Hollywood Eats Its Own*, *Society's Fine, Actually*, *Funny But Wrong*, *Emotional Damage*, *Biblical Epics*.

## Notes for a public repo

- Don't commit your token. Keep it in an environment variable only.
- The script's default `PLEX_URL` is a private address. Set your own with the `PLEX_URL` variable, and consider changing the default to a placeholder before publishing.
