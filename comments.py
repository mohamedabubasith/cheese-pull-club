"""Backup comment replies for Cheese Pull Club, for when Claude's hourly comment task does not run (e.g. Claude quota used up).

n8n "Other channels comments: backup (OpenCode)" finds YouTube comments still unanswered after 75 minutes and starts
.github/workflows/comments.yml with them (base64 JSON in COMMENTS_B64). This script decides on each one with Claude, or
the free OpenCode model when Claude is unavailable (shorts.pipeline.claude_json), writes them to out/decisions.json
(the run's artifact; n8n fetches it, queues the replies in channel_replies and tells Abu on Telegram) and appends the
report to reports/<date>-comments.md, which the workflow commits.

  python3 comments.py
"""
from __future__ import annotations

import base64
import html
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from shorts import pipeline as p

CHANNEL = "cpc"
NAME = "Cheese Pull Club"
IST = timezone(timedelta(hours=5, minutes=30))

SYSTEM = """You answer YouTube comments for the channel "Cheese Pull Club" (@CheesePullClub): short, satisfying
food clips (cheese pulls, ASMR cooking, sizzling street food) made with an AI video tool and labelled "Made with AI."
You run the channel for its owner; the goal is a loyal, growing audience.

For every comment choose one action:
- "reply": praise, thanks, "I want this", food talk, dish requests, simple questions, friendly remarks. Write in the
  commenter's language, one or two short sentences, warm, playful and food-loving, no hashtags, no links, at most one
  emoji, never the same wording twice. If asked whether it is real or AI, say honestly that the clips are made with AI.
  For a recipe request, say it is a mood clip, not a recipe, and name the dish. For a dish request, thank them and say
  it is noted. Never claim a real restaurant or cook, never invent facts or promises, never argue.
- "flag": complaints, claims the clip is misleading, business or collab offers, anything about money, anything you
  are unsure how to answer. Write a calm, neutral reply for these too: it is
  posted. Thank them, take no side, never argue and never agree to something untrue; for a claim the video was wrong,
  say the team will check it; for a complaint, say sorry and that it is noted; for business or money, say to message
  the channel directly. Leave the reply empty only when any public answer would make things worse.
- "skip": spam, scams, links, bots, gibberish, abuse, hate, or comments that need no answer.

Some comments are follow-ups in a thread where the channel already answered (or replies under the channel's own
comment): "earlier in the thread" shows what was said. Answer the newest message in that context, starting with
@<author>, and do not repeat the earlier reply. Several lines in one comment are several unanswered messages in the
same thread: answer them together in one reply.

For every comment also give: reason (one short line), english (the comment in English if it is not English, else ""),
and for "flag" the calm reply to post (in "reply"). Return one decision per comment."""

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["decisions"],
    "properties": {"decisions": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["comment_id", "action", "reply", "reason", "english"],
        "properties": {"comment_id": {"type": "string"}, "action": {"enum": ["reply", "flag", "skip"]},
                       "reply": {"type": "string"}, "reason": {"type": "string"}, "english": {"type": "string"}}}}},
}


def load_comments() -> list[dict]:
    raw = os.environ.get("COMMENTS_B64", "")
    data = json.loads(base64.b64decode(raw).decode("utf-8")) if raw else []
    return [c for c in data if isinstance(c, dict) and c.get("comment_id")][:40]


def decide(comments: list[dict]) -> list[dict]:
    lines = [f"- comment_id: {c['comment_id']}\n  video: {c.get('video', '')}\n  author: {c.get('author', '')}\n"
             f"  comment: {c.get('comment', '')}"
             + (f"\n  earlier in the thread: {c['thread']}" if c.get("thread") else "") for c in comments]
    data, _ = p.claude_json(SYSTEM, "New comments:\n" + "\n".join(lines), SCHEMA, "comments", p.MODEL, think=False)
    by_id = {d["comment_id"]: d for d in data.get("decisions", [])}
    return [by_id.get(c["comment_id"]) or {"comment_id": c["comment_id"], "action": "flag", "reply": "",
                                           "reason": "no answer for this one", "english": ""} for c in comments]


def post_flags(decisions: list[dict]) -> list[dict]:
    """Flagged comments are answered too (Abu's call, 9 Dec 2026): the calm reply is posted. Only a flag with no reply
    (none would help, or no model answered) still waits for Abu. The send workflow tells Abu every reply it posts."""
    for d in decisions:
        if d["action"] == "flag" and d["reply"].strip():
            d["action"], d["reason"] = "reply", ("sensitive, answered calmly: " + d["reason"])[:300]
        elif d["action"] == "flag" and not d["reason"].startswith("not answered"):
            d["reason"] = ("kept for Abu: " + d["reason"])[:300]  # n8n retries other flags hourly, never these
    return decisions


def report(comments: list[dict], decisions: list[dict]) -> tuple[str, str, str]:
    """(markdown for the repo, Telegram HTML or "" when there is nothing worth a message, report path)."""
    now = datetime.now(IST)
    by_id = {c["comment_id"]: c for c in comments}
    groups = {"flag": [], "reply": [], "skip": []}
    for d in decisions:
        groups[d["action"]].append((by_id[d["comment_id"]], d))
    md = [f"## {now:%d %b, %I:%M %p} IST (backup): {len(comments)} new, {len(groups['flag'])} need you", ""]
    tg = [f"<b>💬 {NAME}: {len(comments)} comment{'s' if len(comments) != 1 else ''} (backup, Claude task did not run)</b>"]
    if groups["flag"]:
        md += [f"### Needs you ({len(groups['flag'])})", ""]
        tg += ["", f"<b>Needs you ({len(groups['flag'])})</b>"]
        for c, d in groups["flag"]:
            eng = f" (English: {d['english']})" if d["english"] else ""
            md += [f"- **{c.get('author')}** on {c.get('video')}: \"{c.get('comment')}\"{eng}",
                   f"  - Why: {d['reason']}", f"  - Suggested reply: {d['reply'] or '-'}"]
            tg += [f"• {html.escape(c.get('author', ''))}: {html.escape(c.get('comment', ''))[:300]}",
                   f"  Why: {html.escape(d['reason'])}", f"  Suggested: {html.escape(d['reply'] or '-')}",
                   f"  {c.get('video', '')}"]
    if groups["reply"]:
        md += ["", f"### Replied automatically ({len(groups['reply'])})", ""]
        for c, d in groups["reply"]:
            md += [f"- **{c.get('author')}**: \"{c.get('comment')}\" → \"{d['reply']}\""]
    if groups["skip"]:
        md += ["", f"### Skipped ({len(groups['skip'])})", ""]
        md += [f"- {c.get('author')}: {d['reason']}" for c, d in groups["skip"]]
    text = "\n".join(tg) if groups["flag"] else ""
    return "\n".join(md) + "\n", text, f"reports/{now:%Y-%m-%d}-comments.md"


def save(comments: list[dict], decisions: list[dict], telegram: str) -> None:
    """out/decisions.json: one channel_replies row per comment, plus the Telegram summary."""
    by_id = {c["comment_id"]: c for c in comments}
    rows = [{"channel": CHANNEL, "platform": "youtube", "comment_id": d["comment_id"],
             "video": by_id[d["comment_id"]].get("video", ""), "author": by_id[d["comment_id"]].get("author", ""),
             "comment": by_id[d["comment_id"]].get("comment", ""), "reply": d["reply"],
             "status": {"reply": "queued", "flag": "flagged", "skip": "skipped"}[d["action"]], "result": d["reason"]}
            for d in decisions]
    Path("out").mkdir(exist_ok=True)
    Path("out/decisions.json").write_text(json.dumps({"channel": CHANNEL, "rows": rows, "telegram": telegram},
                                                     ensure_ascii=False))


def main() -> None:
    comments = load_comments()
    if not comments:
        print("no comments")
        return
    try:
        decisions = post_flags(decide(comments))
    except Exception as e:  # noqa: BLE001 - Claude and the fallback both down: hand every comment to the owner
        print(f"no model answered: {e}", file=sys.stderr)
        decisions = [{"comment_id": c["comment_id"], "action": "flag", "reply": "",
                      "reason": "not answered: no model was available", "english": ""} for c in comments]
    md, telegram, path = report(comments, decisions)
    save(comments, decisions, telegram)
    f = Path(path)
    f.parent.mkdir(exist_ok=True)
    f.write_text((f.read_text() + "\n---\n\n" if f.exists() else f"# Comments, {path[8:18]}\n\n") + md)
    print(f"{len(decisions)} decisions saved; report {path}")


if __name__ == "__main__":
    main()
