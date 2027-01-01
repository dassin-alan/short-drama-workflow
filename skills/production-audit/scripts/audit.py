"""Offline production handoff and technical media checks."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

EXIT = {"PASS": 0, "REVIEW": 1, "UNKNOWN": 3, "BLOCKED": 2}


def timeline(doc):
    issues = []
    shots = doc["shots"]
    if not shots or not isinstance(shots, list):
        raise ValueError("empty timeline")
    cursor, state, seen = 0, None, set()
    for s in shots:
        key = s["id"]
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("invalid shot")
        seen.add(key)
        if s["state"] != "approved":
            issues.append(("REVIEW", "resume_shot", key))
        if any(type(s[k]) is not int for k in ("start", "frames")) or s["frames"] <= 0:
            raise ValueError("invalid frames")
        if s["start"] != cursor:
            issues.append(("BLOCKED", "timeline_gap_or_overlap", key))
        cursor = s["start"] + s["frames"]
        if not isinstance(s["assets"], dict) or not s["assets"] or not isinstance(doc["versions"], dict):
            raise ValueError("missing assets")
        for asset, version in s["assets"].items():
            if not version or doc["versions"].get(asset) != version:
                issues.append(("BLOCKED", "asset_version", key))
        if state is not None and state != s["in"] and not s.get("cut_reason", "").strip():
            issues.append(("REVIEW", "continuity", key))
        state = s["out"]
    return cursor, issues


def execute(cmd):
    return subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=120,
                          text=True, encoding="utf-8", errors="replace")


def inspect(path, mode, spec, frames, seconds):
    info = {"requested": mode, "coverage": "none"}
    issues = []
    if not path.is_file() or not path.stat().st_size:
        return info, [("BLOCKED", "missing_media", "export")]
    probe = shutil.which("ffprobe")
    if not probe:
        return info, [("UNKNOWN", "ffprobe_missing", "export")]
    source = ["-protocol_whitelist", "file", "-i", str(path.resolve())]
    result = execute([probe, "-v", "error", "-show_format", "-show_streams", "-of", "json", *source])
    if result.returncode or result.stderr.strip():
        return info, [("BLOCKED", "probe_failed", "export")]
    data = json.loads(result.stdout)
    video = [s for s in data["streams"] if s["codec_type"] == "video"
             and not s.get("disposition", {}).get("attached_pic")]
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    if len(video) != 1:
        return info, [("BLOCKED", "expected_one_video", "export")]
    v = video[0]
    fps = Fraction(v["avg_frame_rate"])
    seconds_total = float(data["format"]["duration"])
    if fps <= 0 or not math.isfinite(seconds_total) or seconds_total <= 0:
        raise ValueError("invalid duration")
    info.update(coverage="metadata", width=v["width"], height=v["height"],
                fps=str(fps), codec=v["codec_name"], container=data["format"]["format_name"],
                audio=[a["codec_name"] for a in audio], seconds=seconds_total)
    for field in ("width", "height", "codec"):
        if info[field] != spec[field]:
            issues.append(("BLOCKED", field + "_mismatch", "export"))
    if spec["container"] not in info["container"].split(","):
        issues.append(("BLOCKED", "container_mismatch", "export"))
    if fps != Fraction(str(spec["fps"])):
        issues.append(("BLOCKED", "fps_mismatch", "export"))
    if spec["audio"] and spec["audio"] not in info["audio"]:
        issues.append(("BLOCKED", "audio_missing_or_wrong", "export"))
    if abs(seconds_total * float(fps) - frames) > 1:
        issues.append(("BLOCKED", "duration_mismatch", "export"))
    if mode == "metadata":
        return info, issues
    decoder = shutil.which("ffmpeg")
    if not decoder:
        return info, issues + [("UNKNOWN", "ffmpeg_missing", "export")]
    limit = ["-t", str(seconds)] if mode == "sample" else []
    cmd = [decoder, "-nostdin", "-v", "error", "-xerror", "-err_detect", "explode",
           "-threads", "1", *limit, *source, *limit, "-map", "0:" + str(v["index"]), "-map", "0:a?", "-vsync", "0",
           "-progress", "pipe:1", "-f", "null", "-"]
    decoded = execute(cmd)
    counts = [int(x.split("=")[1]) for x in decoded.stdout.splitlines() if x.startswith("frame=")]
    info["decoded_frames"] = counts[-1] if counts else 0
    if mode == "sample":
        info["requested_seconds"] = seconds
    if decoded.returncode or decoded.stderr.strip() or not info["decoded_frames"]:
        issues.append(("BLOCKED", "decode_failed", "export"))
    elif mode == "full" and info["decoded_frames"] != frames:
        issues.append(("BLOCKED", "frame_count_mismatch", "export"))
    elif mode == "sample" and info["decoded_frames"] < math.floor(min(seconds, seconds_total) * float(fps)):
        issues.append(("BLOCKED", "short_sample", "export"))
    else:
        info["coverage"] = mode
    return info, issues


def audit(doc, path, mode, seconds=0.5):
    media = {"requested": mode, "coverage": "none"}
    findings = []
    try:
        frames, findings = timeline(doc)
        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError("invalid sample")
        spec = doc["export"]
        if (not isinstance(spec, dict) or mode not in ("metadata", "sample", "full")
                or any(type(spec[k]) is not int or spec[k] <= 0 for k in ("width", "height"))
                or any(not isinstance(spec[k], str) or not spec[k] for k in ("codec", "container"))
                or not (spec["audio"] is None or isinstance(spec["audio"], str) and spec["audio"])):
            raise ValueError("invalid specification")
        media, problems = inspect(path, mode, spec, frames, seconds)
        findings.extend(problems)
    except subprocess.TimeoutExpired:
        findings += [("UNKNOWN", "probe_or_decode_timeout", "export")]
    except (KeyError, AttributeError, TypeError, ValueError, ZeroDivisionError, OverflowError):
        findings += [("BLOCKED", "invalid_handoff_or_stream", "input")]
    except OSError:
        findings += [("UNKNOWN", "unavailable", "input")]
    status = max((x[0] for x in findings), key=list(EXIT).index, default="PASS")
    return {"status": status, "media": media, "findings": findings,
            "technical_export_verified": status == "PASS" and media["coverage"] == "full",
            "artistic_review": "NOT_RUN"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("media", type=Path)
    ap.add_argument("--mode", choices=["metadata", "sample", "full"], default="metadata")
    ap.add_argument("--seconds", type=float, default=0.5)
    a = ap.parse_args()
    try:
        doc = json.loads(a.manifest.read_text("utf-8-sig"))
    except (ValueError, OSError):
        doc = {}
    report = audit(doc, a.media, a.mode, a.seconds)
    print(json.dumps(report, sort_keys=True))
    return EXIT[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
