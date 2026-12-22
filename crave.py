"""Cheese Pull Club (folder channels/cravelab, first called Crave Lab): get a food clip Abu made in an AI video tool ready for YouTube. Nothing here posts; n8n does.

  python3 crave.py VIDEO JOB_DIR

Claude looks at frames of the clip: where the AI tool's corner logo is, what the food is, and the upload details in
Cheese Pull Club's style (channels/cravelab/style.md). ffmpeg covers the logo (delogo) and upscales a clip under full HD to 1080 px on its short side
(lanczos + light sharpen); a bigger clip (4K) keeps its own size. Writes JOB_DIR/video.mp4 (cleaned, for YouTube),
JOB_DIR/preview.mp4 (a 1080p copy for the Telegram bot, only when the clip is over full HD or 45 MB),
JOB_DIR/check.jpg (the logo corner before and after) and JOB_DIR/result.json in the same shape channel.py writes, so
the n8n bot can upload it. Claude then checks the finished clip (check): ok or minor posts by itself 15 minutes
after the bot shows it (unless Abu taps Drop); major is held back.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from shorts import pipeline as p

ROOT = Path(__file__).resolve().parent
SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["food", "title", "description", "tags", "logo"],
    "properties": {
        "food": {"type": "string"},
        "title": {"type": "string"},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "logo": {"type": "object", "additionalProperties": False, "required": ["found", "corner", "x", "y", "w", "h"],
                 "properties": {"found": {"type": "boolean"}, "corner": {"type": "string"},
                                "x": {"type": "integer"}, "y": {"type": "integer"}, "w": {"type": "integer"}, "h": {"type": "integer"}}},
    },
}
CORNERS = {"top-left": (0, 0), "top-right": (1, 0), "bottom-left": (0, 1), "bottom-right": (1, 1)}
CW, CH = 0.34, 0.2  # each corner crop: share of the width and height
GRID = 20  # grid spacing in video pixels on the corner crops


def run(*cmd: str) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def size(video: Path) -> tuple[int, int, float]:
    w, h, d = run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                  "-of", "csv=p=0:s=,", str(video)).replace("\n", ",").strip(",").split(",")[:3]
    return int(w), int(h), float(d)


CLIPS = ROOT / "channels/cravelab/clips.jsonl"  # every clip's fingerprint (crave.yml commits it)
POSTED = ROOT / "channels/cravelab/posted.jsonl"


def fingerprint(video: Path, n: int = 8) -> list[str]:
    """n frames spread over the clip, each as a 64-bit difference hash (9x8 grey): the same clip re-sent, re-encoded by
    Telegram, upscaled or with its corner logo covered gives nearly the same hashes; another clip does not."""
    _, _, d = size(video)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={n / max(d, 0.5):.4f},scale=9:8:flags=area,format=gray",
                          "-frames:v", str(n), "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    out = []
    for i in range(len(raw) // 72):
        px = raw[i * 72:(i + 1) * 72]
        out.append(f"{sum(1 << k for k in range(64) if px[k // 8 * 9 + k % 8] < px[k // 8 * 9 + k % 8 + 1]):016x}")
    return out


def same_clip(a: list[str], b: list[str]) -> bool:
    """Same clip: the frames' hashes differ by 14 bits or fewer of 64 on average."""
    if not a or not b:
        return False
    k = min(len(a), len(b))
    return sum(bin(int(x, 16) ^ int(y, 16)).count("1") for x, y in zip(a[:k], b[:k])) / k <= 14  # measured: re-encode 1, 0.4 s trim 9, different clips 28-35


def posted_twin(fp: list[str], job: str) -> str:
    """Why this clip must not be posted: the same clip was posted before, or sent in the last 6 hours (still on its
    way). "" when it is new."""
    posted = {r.get("job"): r for r in (json.loads(x) for x in POSTED.read_text().splitlines() if x.strip())} if POSTED.exists() else {}
    ist = timezone(timedelta(hours=5, minutes=30))  # job ids carry IST time
    recent = (datetime.now(ist) - timedelta(hours=6)).strftime("%Y%m%d-%H%M%S")
    for line in CLIPS.read_text().splitlines() if CLIPS.exists() else []:
        c = json.loads(line) if line.strip() else {}
        if c.get("job") == job or not same_clip(fp, c.get("fp", [])):
            continue
        if c.get("job") in posted:
            r = posted[c["job"]]
            return f"this clip was already posted on {r.get('date')}: {r.get('title')} {r.get('youtube', '')}".strip()
        if c.get("job", "")[3:] >= recent:
            return f"the same clip was sent a moment ago (job {c['job']}); only one copy is posted"
    return ""


def corner_box(name: str, w: int, h: int) -> tuple[int, int, int, int]:
    cx, cy = CORNERS[name]
    bw, bh = int(w * CW), int(h * CH)
    return (w - bw) * cx, (h - bh) * cy, bw, bh


def look(video: Path, stage: Path) -> tuple[dict, dict]:
    """Frames and gridded corner crops for Claude; its answer."""
    w, h, d = size(video)
    for i, t in enumerate((0.15, 0.5, 0.85)):
        run("ffmpeg", "-v", "error", "-y", "-ss", f"{d * t:.2f}", "-i", str(video), "-frames:v", "1",
            "-vf", "scale=540:-2", str(stage / f"frame-{i + 1}.jpg"))
    for name in CORNERS:
        x, y, bw, bh = corner_box(name, w, h)
        # grid lines every GRID video pixels, counted from the crop's own top-left corner
        run("ffmpeg", "-v", "error", "-y", "-ss", f"{d * 0.5:.2f}", "-i", str(video), "-frames:v", "1", "-vf",
            f"crop={bw}:{bh}:{x}:{y},drawgrid=w={GRID}:h={GRID}:t=1:c=red@0.35,scale=iw*2:ih*2:flags=neighbor",
            str(stage / f"corner-{name}.png"))
    style = (ROOT / "channels/cravelab/style.md").read_text()
    crops = "\n".join(f"- corner-{n}.png: video pixels x {corner_box(n, w, h)[0]} to {sum(corner_box(n, w, h)[0::2])}, "
                      f"y {corner_box(n, w, h)[1]} to {sum(corner_box(n, w, h)[1::2])}" for n in CORNERS)
    prompt = (f"The clip is {w}x{h} pixels, {d:.1f} s. Read frame-1.jpg, frame-2.jpg and frame-3.jpg (the clip at "
              f"15, 50 and 85 percent, shown smaller) and the four corner crops, each shown at 2x with a red grid line "
              f"every {GRID} video pixels from the crop's own top-left:\n{crops}\n\n"
              "1. logo: the AI video tool's watermark or logo (a small mark or word, usually in one corner, the same "
              "in every frame). Give its box in VIDEO pixels (x, y from the video's top-left, w, h), tight around the "
              "mark; count the grid lines to place it. found=false if there is none.\n"
              "2. food, title, description, tags: as the style guide says.")
    system = ("You prepare short food videos for the YouTube channel Cheese Pull Club. You only look and answer; the clip is "
              "made by an AI video tool and will be labelled as AI-made.\n\nStyle guide:\n" + style)
    return ask(prompt, system, SCHEMA, stage), {"w": w, "h": h, "d": d}


def ask(prompt: str, system: str, schema: dict, stage: Path) -> dict:
    """Claude reads the pictures in `stage` and answers in JSON matching `schema`."""
    env = {**os.environ, "CLAUDE_CODE_OAUTH_TOKEN": p.claude_token(), "DISABLE_AUTOUPDATER": "1",
           "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "CI": "1"}
    cmd = ["claude", "-p", prompt, "--model", p.MODEL, "--system-prompt", system, "--output-format", "json",
           "--json-schema", json.dumps(schema), "--allowedTools", "Read", "--disallowedTools", "Bash", "Write", "Edit",
           "WebFetch", "WebSearch", "Agent", "--no-session-persistence", "--strict-mcp-config"]
    for _ in range(2):
        done = subprocess.run(cmd, cwd=stage, env=env, capture_output=True, text=True, timeout=600)
        try:
            out = json.loads(done.stdout)
        except json.JSONDecodeError:
            continue
        data = out.get("structured_output")
        if not isinstance(data, dict):
            m = re.search(r"\{.*\}", out.get("result") or "", re.S)
            data = json.loads(m.group(0)) if m else None
        if isinstance(data, dict):
            return data
    # Claude failed (a usage limit, an outage): the free vision model looks at the same pictures
    pics = sorted(x for x in stage.iterdir() if x.suffix in (".jpg", ".png"))
    data, _ = p.opencode_json(system, prompt + "\nThe pictures named above are attached.", schema, "crave", p.FALLBACK_VISION,
                              cwd=stage, files=pics)
    return data


CHECK_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["verdict", "summary", "problems"],
    "properties": {"verdict": {"enum": ["ok", "minor", "major"]}, "summary": {"type": "string"},
                   "problems": {"type": "array", "items": {"type": "string"}}},
}


def check(job: Path, ans: dict, note: str) -> dict:
    """Claude, as the channel's owner, decides whether the cleaned clip is fit to post on its own."""
    video = job / "video.mp4"
    _, _, d = size(video)
    with tempfile.TemporaryDirectory(prefix="crave-check-") as tmp:
        stage = Path(tmp)
        for i, t in enumerate((0.1, 0.35, 0.6, 0.9)):
            run("ffmpeg", "-v", "error", "-y", "-ss", f"{d * t:.2f}", "-i", str(video), "-frames:v", "1",
                "-vf", "scale=540:-2", str(stage / f"frame-{i + 1}.jpg"))
        if (job / "check.jpg").exists():
            run("cp", str(job / "check.jpg"), str(stage / "logo-before-after.jpg"))
        prompt = (f"Read frame-1.jpg to frame-4.jpg (the finished clip at 10, 35, 60 and 90 percent) and "
                  f"logo-before-after.jpg if it is there (the logo corner before and after cleaning). What was done: {note}.\n"
                  f"Title: {ans['title']}\nFood: {ans['food']}\n\n"
                  "verdict: ok = post it; minor = small flaws a viewer would barely notice, still post it; major = do "
                  "not post (an AI logo or watermark still visible, a smeared or blurred patch where the logo was that "
                  "draws the eye, broken or melting food or hands that look disturbing, text or faces that look "
                  "wrong, not food at all, anything unsafe or misleading, or a title that does not match the clip).\n"
                  "summary: one short line. problems: what is wrong, with the frame number; empty when ok.")
        system = ("You own the YouTube channel Cheese Pull Club (satisfying AI-made food clips, labelled as AI-made). "
                  "Decide like an owner who wants viewers to trust the channel. You only look and answer.")
        try:
            r = ask(prompt, system, CHECK_SCHEMA, stage)
        except Exception as e:  # noqa: BLE001 - no verdict: never post on its own
            return {"verdict": "error", "summary": f"the check could not run: {e}", "problems": []}
    r["summary"] = (r.get("summary", "").strip() + f" ({note})").strip()
    return r


PREVIEW_MAX = 45e6  # bytes; Telegram's Bot API refuses to send a video over 50 MB
UPLOAD_MAX = 80e6  # bytes; n8n (1.8 GB server) carries the file to YouTube, so keep it well under its free memory


def video_rate(w: int, h: int, d: float) -> float:
    """Bitrate cap in Mbit/s: 6 for full HD, grown with the picture (4K gets ~4x) so a 4K clip keeps its detail,
    but never so high that the file passes UPLOAD_MAX."""
    hd = max(2.5, min(6.0, 80 / max(d, 1)))
    return max(hd, min(6.0 * max(1.0, w * h / (1080 * 1920)), UPLOAD_MAX * 8 / 1e6 / max(d, 1)))


def upscale(w: int, h: int) -> tuple[str, str]:
    """ffmpeg filters that bring the clip up to full HD (1080 on its short side) with a light sharpen; empty when it
    is already that big. Returns (filters, what was done)."""
    short = min(w, h)
    if short >= 1080:
        return "", ""
    tw, th = (1080, -2) if w <= h else (-2, 1080)
    return (f"scale={tw}:{th}:flags=lanczos,unsharp=5:5:0.6:5:5:0.0",
            f"upscaled from {w}x{h} to full HD (1080 px on the short side) and lightly sharpened")


def clean(video: Path, job: Path, logo: dict, dims: dict) -> str:
    """Cover the logo and upscale to full HD. Returns what was done, for Abu."""
    out = job / "video.mp4"
    w, h = dims["w"], dims["h"]
    filters, notes = [], []
    found = bool(logo.get("found")) and logo.get("w", 0) > 0 and logo.get("h", 0) > 0
    if found:
        pad = 6
        x, y = max(1, logo["x"] - pad), max(1, logo["y"] - pad)
        bw, bh = min(logo["w"] + 2 * pad, w - x - 1), min(logo["h"] + 2 * pad, h - y - 1)
        if bw * bh > 0.06 * w * h:
            raise p.StepError(f"the logo box Claude gave is too big to cover ({bw}x{bh}); send the clip again")
        filters.append(f"delogo=x={x}:y={y}:w={bw}:h={bh}")  # before scaling: the box is in the clip's own pixels
        name = logo.get("corner") if logo.get("corner") in CORNERS else "bottom-right"
        notes.append(f"AI logo covered at {name} (x {x}, y {y}, {bw}x{bh} px)")
    else:
        notes.append("no AI logo found")
    up, up_note = upscale(w, h)
    if up:
        filters.append(up)
        notes.append(up_note)
    rate = video_rate(w, h, dims["d"])
    if not filters:
        run("ffmpeg", "-v", "error", "-y", "-i", str(video), "-c", "copy", "-movflags", "+faststart", str(out))
        notes.append("the clip is unchanged")
    else:
        run("ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", ",".join(filters),
            "-c:v", "libx264", "-crf", "18", "-maxrate", f"{rate:.1f}M", "-bufsize", f"{2 * rate:.1f}M", "-preset", "slow",
            "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart", str(out))
    if min(w, h) > 1080 or out.stat().st_size > PREVIEW_MAX:
        # Telegram bots cannot send a video over 50 MB: the bot shows Abu this 1080p copy; YouTube gets video.mp4
        tw, th = (1080, -2) if w <= h else (-2, 1080)
        run("ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", f"scale={tw}:{th}:flags=lanczos",
            "-c:v", "libx264", "-crf", "20", "-maxrate", "5M", "-bufsize", "10M", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(job / "preview.mp4"))
    if not filters:
        return "; ".join(notes)
    if found:  # before and after of that corner, for a look (the cleaned clip scaled back to the original size)
        cx, cy, cw, chh = corner_box(name, w, h)
        t = f"{dims['d'] * 0.5:.2f}"
        run("ffmpeg", "-v", "error", "-y", "-ss", t, "-i", str(video), "-ss", t, "-i", str(out), "-frames:v", "1",
            "-filter_complex", f"[0]crop={cw}:{chh}:{cx}:{cy}[a];[1]scale={w}:{h},crop={cw}:{chh}:{cx}:{cy}[b];"
            "[a][b]hstack,scale=-2:360", str(job / "check.jpg"))
    return "; ".join(notes)


def main(video: Path, job: Path) -> dict:
    job.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((ROOT / "channels/cravelab/config.json").read_text())
    fp = fingerprint(video)
    twin = posted_twin(fp, job.name)  # a fixed check (no model): the same clip is never posted twice
    with CLIPS.open("a") as f:
        f.write(json.dumps({"job": job.name, "fp": fp}) + "\n")
    with tempfile.TemporaryDirectory(prefix="crave-") as tmp:
        ans, dims = look(video, Path(tmp))
    note = clean(video, job, ans["logo"], dims)
    desc = ans["description"].strip()
    if "made with ai" not in desc.lower():
        desc += "\n\nMade with AI."
    meta = {"title": ans["title"].strip()[:100], "description": desc[:4900], "tags": ans["tags"][:20],
            "category_id": cfg["category_id"], "synthetic": True, "lang": "en"}
    qa = check(job, ans, note)
    if twin:
        qa = {"verdict": "major", "summary": f"Not posted: {twin}.", "problems": [twin]}
    result = {"channel": "cravelab", "job": job.name, "topic": ans["food"], "meta": meta, "qa": qa,
              "upload": bool(cfg.get("upload")) and qa.get("verdict") in ("ok", "minor")}
    (job / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return result


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
