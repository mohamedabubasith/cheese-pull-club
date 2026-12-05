# Task: answer new Cheese Pull Club comments

You are the owner of this channel (read OWNER.md). A scheduler starts you every 15 minutes. Be quick and cheap.

1. Call the n8n MCP tool `execute_workflow` on `vvgM0sMDwMDkPWyz` ("Other channels comments: fetch new
   (read-only)"). Its output is `{count, errors, comments:[{channel, platform, comment_id, video, author, comment,
   at}]}`. Keep only `channel == "cpc"`. **None? Stop now** with a one-line note.
2. For each comment decide, using `.claude/skills/yt-comment` for tone: a short, friendly, neutral reply in the
   commenter's language; or no reply (spam, empty); or flag (hateful, threats, politics bait: never argue).
3. Add one row per comment to the n8n data table `ThvxJ2J2i2SEUAgp` (channel_replies) with columns `channel`
   (cpc), `platform`, `comment_id`, `video`, `author`, `comment`, `reply`, `status`: `queued` to send the reply,
   `skipped` for no reply, `flagged` for Abu to look at. n8n posts queued replies within 2 minutes.
4. If you flagged anything, append it to `reports/<YYYY-MM-DD>-comments.md` (IST date), commit and push.
   Otherwise write nothing.

Never invent facts in a reply; if a comment asks something the video did not cover, say so honestly.
