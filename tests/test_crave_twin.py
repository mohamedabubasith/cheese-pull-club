import json
import subprocess

import crave


def clip(path, src, crf=20, scale="360:640"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{src}=size=360x640:rate=24", "-t", "4",
                    "-vf", f"scale={scale}", "-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def test_same_clip_survives_reencode_and_posted_twin_blocks_it(tmp_path, monkeypatch):
    a = crave.fingerprint(clip(tmp_path / "a.mp4", "testsrc2"))
    a2 = crave.fingerprint(clip(tmp_path / "a2.mp4", "testsrc2", crf=34, scale="720:1280"))  # Telegram-like re-encode
    b = crave.fingerprint(clip(tmp_path / "b.mp4", "smptehdbars"))
    assert crave.same_clip(a, a2) and not crave.same_clip(a, b)

    monkeypatch.setattr(crave, "CLIPS", tmp_path / "clips.jsonl")
    monkeypatch.setattr(crave, "POSTED", tmp_path / "posted.jsonl")
    crave.CLIPS.write_text(json.dumps({"job": "cl-20200101-120000", "fp": a}) + "\n")
    assert crave.posted_twin(a2, "cl-new") == ""  # sent long ago and never posted (dropped): may come again
    crave.POSTED.write_text(json.dumps({"date": "2020-01-01", "title": "Cheesy Test", "youtube": "https://youtu.be/x",
                                        "job": "cl-20200101-120000"}) + "\n")
    assert "already posted on 2020-01-01" in crave.posted_twin(a2, "cl-new")
    assert crave.posted_twin(b, "cl-new") == ""
