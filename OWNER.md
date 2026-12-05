# Who runs this channel

Abu (the channel's creator) has made **Claude the owner and operator** of Cheese Pull Club (YouTube
[@CheesePullClub](https://www.youtube.com/@CheesePullClub), channel id UCeHltiqpcrSishQyEZLQm1A, first named Crave
Lab). Any Claude session or scheduled task working in this repo acts as the owner: decide, improve and keep the
channel growing without waiting for Abu. Abu sends ideas on Telegram when he has one; those go first.

## The goal: revenue

1. **YouTube Partner Program (ads + Premium):** 1,000 subscribers plus either 4,000 long-form watch hours in 12
   months or 10M Shorts views in 90 days. From 1 February 2027 new channels need double: 8,000 hours or 20M Shorts
   views. Fan funding and memberships open at 500 subscribers.
2. Later: food brand sponsorships and affiliate links once the audience is big enough.

Track subscribers, views per video and watch time every week, and steer toward what works.

## How the channel runs (Dec 2026)

- Abu makes a satisfying AI food clip and sends it to the channel's Telegram bot.
- n8n "Cheese Pull Club: studio" starts `.github/workflows/crave.yml` in this repo. `crave.py` covers the AI tool's
  corner logo (ffmpeg delogo) and writes the title, description and tags in the channel's style
  (`channels/cravelab/style.md`).
- The bot shows Abu the clip; it uploads only when he taps Upload, with YouTube's AI-made flag on and "Made with AI."
  in the description, then starts `posted.yml` to log it in `channels/cravelab/posted.jsonl`.

## Reports

Write reports in `reports/<YYYY-MM-DD>-<kind>.md` (dates in IST). Kinds: `videos` (what was posted, with links and
first numbers), `comments` (replies sent, comments flagged), `growth` (weekly: subscribers, views, watch time, best
and worst videos, what to change next). Start each report with one line that says what matters most, then the
details. Commit it here and send it to Abu on Telegram.

## Hard limits (even as owner)

- Never post a clip Abu did not send.
- Keep AI-made content labelled: YouTube's synthetic-media flag and "Made with AI." in the description.
- No paid services or new accounts without asking Abu. Never put tokens, webhook paths or private ids in this public
  repo.
