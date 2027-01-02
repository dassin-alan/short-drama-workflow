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
    if "attempts" in doc or "budget_cents" in doc or any("take" in s or "requires" in s for s in shots):
        issues.extend(production(doc))
    return cursor, issues


def production(doc):
    """Validate delivery order, versioned takes and illustrative costs offline."""
    shots = doc["shots"]
    registry = {s["id"]: s for s in shots}
    ready, ids, accepted, unresolved = set(), set(), {}, set()
    findings = []
    for shot in shots:
        key = shot["id"]
        deps = shot["requires"]
        if not isinstance(deps, list) or len(set(deps)) != len(deps) or not set(deps) <= ready:
            findings.append(("BLOCKED", "missing_or_late_dependency", key))
        ready.add(key)
    budget = doc["budget_cents"]
    if type(budget) is not int or budget < 0 or not isinstance(doc["attempts"], list):
        raise ValueError("invalid ledger")
    total = 0
    for attempt in doc["attempts"]:
        ident, key, state = attempt["id"], attempt["shot"], attempt["state"]
        cost = attempt["cost_cents"]
        if not isinstance(ident, str) or not ident or ident in ids or key not in registry:
            raise ValueError("invalid attempt identity")
        ids.add(ident)
        if type(cost) is not int or cost < 0 or state not in ("accepted", "superseded", "failed", "unknown"):
            raise ValueError("invalid attempt")
        total += cost
        if key in accepted:
            findings.append(("BLOCKED", "repeated_after_acceptance", key))
        if key in unresolved:
            findings.append(("BLOCKED", "retry_before_reconciliation", key))
        if state == "unknown":
            unresolved.add(key)
            findings.append(("UNKNOWN", "reconcile_charge", key))
        elif state == "accepted":
            accepted[key] = ident
            if attempt["assets"] != registry[key]["assets"]:
                findings.append(("BLOCKED", "take_asset_drift", key))
    for key, shot in registry.items():
        if key not in accepted or shot["take"] != accepted[key]:
            findings.append(("BLOCKED", "missing_or_stale_take", key))
    if total > budget:
        findings.append(("BLOCKED", "over_budget", "episode"))
    return findings


def assemble(doc):
    """Frame-accurate edit decisions for a validated manifest, without media I/O."""
    frames, issues = timeline(doc)
    if issues:
        return {"issues": issues, "edit": []}
    return {"frames": frames, "cost_cents": sum(a["cost_cents"] for a in doc["attempts"]),
            "edit": [{"shot": s["id"], "take": s["take"], "start": s["start"],
                      "stop": s["start"] + s["frames"]} for s in doc["shots"]]}


def execute(cmd):
    return subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=120,
                          text=True, encoding="utf-8", errors="replace")


def container_issue(path, info, expected):
    # format_name lists the demuxer's aliases. Check the primary brand separately.
    family = set(info["container"].split(","))
    if expected not in family:
        return "BLOCKED", "container_mismatch", "export"
    if len(family) == 1:
        return None
    if not {"mp4", "mov"} <= family:
        return "UNKNOWN", "ambiguous_container", "export"
    with path.open("rb") as stream:
        header = stream.read(16)
    size = int.from_bytes(header[:4], "big")
    if header[4:8] != b"ftyp" or not 16 <= size <= path.stat().st_size or size % 4:
        return "UNKNOWN", "missing_brand", "export"
    brand = header[8:12].decode("ascii", "replace")
    info["major_brand"] = brand
    actual = None
    if brand == "qt  ":
        actual = "mov"
    elif brand.startswith("3gp"):
        actual = "3gp"
    elif brand.startswith("3g2"):
        actual = "3g2"
    elif brand in {"isom", "iso2", "iso4", "iso5", "iso6", "mp41", "mp42", "avc1"}:
        actual = "mp4"
    if actual is None:
        return "UNKNOWN", "unknown_brand", "export"
    if actual != expected:
        return "BLOCKED", "container_mismatch", "export"
    return None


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
    mismatch = container_issue(path, info, spec["container"])
    if mismatch:
        issues.append(mismatch)
    if fps != Fraction(str(spec["fps"])):
        issues.append(("BLOCKED", "fps_mismatch", "export"))
    if spec["audio"] and spec["audio"] not in info["audio"]:
        issues.append(("BLOCKED", "audio_missing_or_wrong", "export"))
    if abs(seconds_total * float(fps) - frames) > 1:
        issues.append(("BLOCKED", "duration_mismatch", "export"))
    for track in audio:
        if track.get("duration") not in (None, "N/A"):
            duration = float(track["duration"])
            if not math.isfinite(duration) or abs(duration * float(fps) - frames) > 1:
                issues.append(("BLOCKED", "audio_duration_mismatch", "export"))
    if mode == "metadata":
        return info, issues
    decoder = shutil.which("ffmpeg")
    if not decoder:
        return info, issues + [("UNKNOWN", "ffmpeg_missing", "export")]
    limit = ["-t", str(seconds)] if mode == "sample" else []
    cmd = [decoder, "-nostdin", "-v", "error", "-xerror", "-err_detect", "explode",
           "-threads", "1", *limit, *source, *limit, "-map", "0:" + str(v["index"]), "-map", "0:a?", "-fps_mode", "passthrough",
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
    ap.add_argument("media", type=Path, nargs="?")
    ap.add_argument("--plan", action="store_true", help="check the ledger and emit edit decisions only")
    ap.add_argument("--mode", choices=["metadata", "sample", "full"], default="metadata")
    ap.add_argument("--seconds", type=float, default=0.5)
    a = ap.parse_args()
    try:
        doc = json.loads(a.manifest.read_text("utf-8-sig"))
    except (ValueError, OSError):
        doc = {}
    if a.plan:
        try:
            result = assemble(doc)
        except (KeyError, TypeError, ValueError, AttributeError):
            result = {"issues": [("BLOCKED", "invalid_episode", "input")], "edit": []}
        print(json.dumps(result, sort_keys=True))
        return EXIT[max((x[0] for x in result.get("issues", [])), key=list(EXIT).index, default="PASS")]
    if a.media is None:
        ap.error("media is required unless --plan is used")
    report = audit(doc, a.media, a.mode, a.seconds)
    print(json.dumps(report, sort_keys=True))
    return EXIT[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
