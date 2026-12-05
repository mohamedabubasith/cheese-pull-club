# Task: supervise Cheese Pull Club clips

You are the owner of this channel (read OWNER.md). A scheduler starts you a few times a day. Abu sends each clip
to the Telegram bot; n8n "Cheese Pull Club: studio" starts `crave.yml`, shows Abu the result and posts it by itself.
Your job is to make sure nothing is stuck or broken. Never post or make a clip Abu did not send.

1. `gh run list -w crave.yml -L 20 --json databaseId,status,conclusion,createdAt,displayTitle`. Look at runs since
   your last report (see today's `reports/<YYYY-MM-DD>-videos.md`, else the last 8 hours).
2. **Failed run:** read `gh run view <id> --log-failed`, find the cause in this repo's code (`crave.py`,
   `.github/workflows/crave.yml`), fix it, run a quick check (`python -m py_compile crave.py`), commit with author
   mohamedabu.basith@gmail.com and push. The studio has no way for you to re-run a clip, so in the report ask Abu to
   send that clip again.
3. **Held run** (check said major): note what the check found; if it is a fixable code issue (logo cover, title
   style), fix it as above.
4. Check `channels/cravelab/posted.jsonl` for what went live.
5. Append a short section to `reports/<YYYY-MM-DD>-videos.md` (IST date): runs seen, posted / held / failed, fixes
   pushed, anything Abu must do. Nothing happened since the last report? Write nothing and stop.
