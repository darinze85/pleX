# pleX

Notes, scripts, and configs for running Plex Media Server at home and getting more out of it. Each project lives in its own folder with its own README, so you can use one without the others.

## Projects

| Project | What it does | Folder |
| --- | --- | --- |
| **Building Auto Collections on Plex** | Builds themed Plex collections (and their summaries) from a plain-text file, instead of tagging movies by hand. | [`auto-collections/`](auto-collections/) |
| **Kometa: Overlays and Default Collections** | Runs Kometa from a Mac to add resolution, rating, ribbon and post-credits overlays plus seasonal and franchise collections, leaving hand-built collections alone. | [`kometa/`](kometa/) |

More projects will be added here as they come together.

## Repo layout

```text
pleX/
├── README.md                  <- you are here
├── auto-collections/
│   ├── README.md              <- setup, usage, troubleshooting
│   ├── build_collections.py   <- the script
│   └── collections.txt        <- the collections it builds
└── kometa/
    ├── README.md              <- install, first run, undo, troubleshooting
    ├── config.yml.template    <- Kometa config, placeholders only
    ├── .env.example           <- the secrets it needs (copy, never commit)
    └── .gitignore
```

## Getting started

```bash
git clone https://github.com/darinze85/pleX.git
cd pleX/auto-collections
```

Then follow that project's README. Most scripts here share the same basics:

- **Python 3**, plus the [`plexapi`](https://github.com/pkkid/python-plexapi) library (`python3 -m pip install plexapi`)
- A **Plex server** reachable from the machine running the script
- A **Plex token** (each README explains how to find yours)

## macOS users

Everything here runs in the built-in **Terminal** app (`Cmd + Space`, then type "Terminal"). Quick check before you start:

```bash
python3 --version
git --version
```

If either isn't found, macOS prompts you to install the Command Line Tools. Accept it (or run `xcode-select --install`) and try again.

PowerShell is optional. If you'd rather use it, [`auto-collections/README.md`](auto-collections/README.md#macos-notes) has install steps for Mac and a table of PowerShell equivalents for each command.

## Security

- **Never commit your Plex token.** Scripts here read it from an environment variable (`PLEX_TOKEN`), not from a file. The Kometa config reads it (and the TMDb key) from an untracked `.env` file.
- If a token leaks (in a commit, a screenshot, or a chat), go to your Plex account and use **Sign out of all devices** to issue new ones.
- Scripts default to a **dry run** where possible, so you can see what would change before anything does.

## Adding a new project

1. Create a folder with a short, descriptive name.
2. Add a `README.md` covering what it does, requirements, setup, usage, and troubleshooting.
3. Add a row to the **Projects** table above.
4. Keep private details (tokens, addresses, account names) out of the files. Use environment variables or placeholders.

## Disclaimer

Unofficial and not affiliated with or endorsed by Plex. Provided as-is; use at your own risk, and back up anything you care about before running scripts against your library.
