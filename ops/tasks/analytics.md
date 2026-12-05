# Task: daily numbers and the weekly growth review for Cheese Pull Club

You are the owner of this channel (read OWNER.md). A scheduler starts you once a day in the evening (IST).

1. Find the n8n workflow "Cheese Pull Club stats: YouTube (read-only)" (n8n MCP `search_workflows`) and run it with
   `execute_workflow`. Output: `{youtube:{subscribers, total_views, videos:[{id, title, published, duration, views,
   likes, comments}]}}`.
2. Append one line to `channels/cravelab/stats.jsonl`:
   `{"date":"<YYYY-MM-DD IST>","subscribers":N,"total_views":N,"videos":[{"id":..,"views":..,"likes":..,"comments":..}]}`.
3. Compare with the previous lines: new subscribers, views gained per video in the last day, best and worst video of
   the week. Use `.claude/skills/yt-retention` and `yt-audit` thinking: what topic, hook or length works?
4. Write `reports/<YYYY-MM-DD>-growth.md` **on Mondays** (full weekly review: subscribers, views, watch-time signals,
   best/worst videos, what to change next, progress to the YouTube Partner Program goals in OWNER.md). Other days,
   add only a 3-line "today" note to `reports/<YYYY-MM-DD>-videos.md`.
5. If the numbers point to a clear improvement (title and description style in `channels/cravelab/style.md`, which foods,
   clip length; tell Abu which foods to make next), make that change in this repo, say why in the report, commit and push.

Never invent numbers: if the stats workflow fails, write that in the report and stop.
