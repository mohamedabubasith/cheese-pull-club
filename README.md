<p align="center">
  <a href="https://www.youtube.com/@CheesePullClub"><img src="channels/cravelab/brand/cheesepullclub-profile-800.png" width="180" alt="Cheese Pull Club logo" /></a>
</p>

<h1 align="center">Cheese Pull Club</h1>

<p align="center">
  <a href="https://www.youtube.com/@CheesePullClub">youtube.com/@CheesePullClub</a><br />
  Satisfying food clips, one a day. Made with AI.
</p>

Everything this channel needs lives in this repo: the code that gets each clip ready, the GitHub Actions that run it,
the channel's data, its Claude skills and the reports.

| Path | What it is |
|---|---|
| [`OWNER.md`](OWNER.md) | Who runs the channel and how. Read it first. |
| [`.github/workflows/crave.yml`](.github/workflows/crave.yml) | Gets one clip ready: fetches it from Telegram, covers the AI tool's corner logo, writes the title, description and tags. |
| [`.github/workflows/posted.yml`](.github/workflows/posted.yml) | Logs each posted video so a food is never repeated. |
| [`crave.py`](crave.py) | The clip clean-up and the upload details. |
| [`channels/cravelab/`](channels/cravelab/) | The channel's data: config, style rules (`style.md`), queue, brand files, `posted.jsonl`. The folder keeps the channel's first name, Crave Lab. |
| [`.claude/skills/`](.claude/skills/) | YouTube skills: titles, SEO, Shorts, retention, comments, audits. |
| [`reports/`](reports/) | Reports on what was posted, comments and weekly growth. |

The Telegram bot and the YouTube upload run in n8n ("Cheese Pull Club: studio"): Abu sends a clip, it starts
`crave.yml` here, and posts by itself 15 minutes after showing it when Claude's check passed.

Secrets used by the Actions: `CLAUDE_CODE_OAUTH_TOKEN`. Clips up to 20 MB arrive on the `crave-inbox` branch from n8n.
Bigger clips (up to 2 GB) are fetched from Telegram by `tg_fetch.py` with `TG_API_ID`, `TG_API_HASH` and
`CRAVE_TELEGRAM_TOKEN`.
