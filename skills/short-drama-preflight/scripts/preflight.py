"""Local, read-only discovery of short drama skills and production inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

REF = Path(__file__).resolve().parents[1] / "references"
STATUS = ("PASS", "REVIEW", "BLOCKED", "UNKNOWN")
SKILLS = {"short-drama-" + s for s in ("assets", "storyboard", "video-prompts", "edit", "review")}


def config(name):
    return json.loads((REF / name).read_text(encoding="utf-8"))


def load_lock():
    lock = config("upstream.lock.json")
    entries = lock["skills"]
    if (lock["repository"] != "zenstory-ai/drama-skills" or lock["version"] != "v0.14.0"
            or lock["commit"] != "028d8698c5ce18d66dba4d6e975fa82fb294869e"
            or set(entries) != SKILLS or sum(map(len, entries.values())) != 64):
        raise ValueError("invalid version lock")
    for files in entries.values():
        if "SKILL.md" not in files:
            raise ValueError("missing entry")
        for name, digest in files.items():
            if (not re.fullmatch(r"[a-zA-Z0-9_./\-剪辑单]+", name) or Path(name).is_absolute()
                    or ".." in name.split("/") or not re.fullmatch("[0-9a-f]{64}", digest)):
                raise ValueError("invalid lock entry")
    return lock


def roots(custom):
    if custom:
        return custom
    home = Path.home()
    return [Path(os.getenv("CODEX_HOME") or home / ".codex") / "skills", home / ".agents/skills"]


def locate(name, search):
    found = []
    for parent in search:
        directory = (parent / name).expanduser().resolve()
        try:
            directory.stat()
        except FileNotFoundError:
            continue
        if directory.is_dir() and directory not in found:
            found.append(directory)
    return found


def regular(root, name):
    """Allow linked package roots, but never read a nested target outside them."""
    path = root / name
    if not path.resolve().is_relative_to(root):
        raise ValueError("outside selected directory")
    try:
        stat = path.stat()
    except FileNotFoundError:
        return False
    return path.is_file() and stat.st_size > 0


def has_entry(folder, name):
    if not regular(folder, "SKILL.md"):
        return False
    with (folder / "SKILL.md").open(encoding="utf-8-sig") as stream:
        parts = stream.read(8192).split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        return False
    names = re.findall(r"^name:[ \t]*['\"]?([\w-]+)['\"]?[ \t]*$", parts[1], re.M)
    # The pinned skills use single-line fields. Never borrow a following key
    # as the value of an empty description.
    descriptions = re.findall(r"^description:[ \t]*(.*)$", parts[1], re.M)
    if names != [name] or len(descriptions) != 1:
        return False
    value = descriptions[0].strip()
    return (not value.startswith("#") and value.lower() not in {"null", "~", ">", "|"}
            and bool(value.strip("'\"").strip()))


def compare(folder, expected):
    missing = changed = 0
    for name, digest in expected.items():
        if not regular(folder, name):
            missing += 1
            continue
        sha = hashlib.sha256()
        with (folder / name).open("rb") as file:
            for block in iter(lambda: file.read(65536), b""):
                sha.update(block)
        changed += sha.hexdigest() != digest
    return {"checked": len(expected), "missing": missing, "changed": changed}


def media_available(root):
    media = root / "制作成果"
    if not media.resolve().is_relative_to(root):
        raise ValueError("outside episode")
    if not media.is_dir():
        return False
    # Scan names and sizes only. A video or still plus audio is a candidate.
    kinds = set()
    for folder in [media, *[f for f in media.iterdir() if f.is_dir() and f.resolve().is_relative_to(media.resolve())]]:
        for file in folder.iterdir():
            ext = file.suffix.lower()
            if ext in {".mp4", ".mov", ".mkv", ".webm", ".png", ".jpg", ".jpeg", ".webp",
                       ".wav", ".flac", ".m4a", ".mp3", ".aac"} and regular(root, file.relative_to(root)):
                kinds.add(ext)
    return bool(kinds & {".mp4", ".mov", ".mkv", ".webm"} or
                (kinds & {".png", ".jpeg", ".jpg", ".webp"} and kinds & {".wav", ".mp3", ".flac", ".m4a", ".aac"}))


def inspect(args):
    lock = load_lock()
    profile = config("workflow-profiles.json")[args.profile] if args.profile else None
    selected = [profile["skill"]] if profile else sorted(SKILLS)
    if not set(selected) <= SKILLS:
        raise ValueError("invalid profile")
    tools = {name: shutil.which(name) is not None for name in ("ffmpeg", "ffprobe", "node")}
    tools["python"] = sys.version.split()[0]
    issues, results = [], {}

    def note(code, item, level=2):
        issues.append({"level": STATUS[level], "item": item, "code": code})

    for name in selected:
        found = locate(name, roots(args.skills_root))
        info = results[name] = {"copies": len(found), "valid_entry": False}
        if not found:
            note("missing-skill", name)
            continue
        if len(found) > 1:
            note("duplicate", name, 1)
            continue
        folder = found[0]
        info["valid_entry"] = has_entry(folder, name)
        if not info["valid_entry"]:
            note("invalid-entry", name)
        if name == "short-drama-edit":
            if not regular(folder, "scripts/edit_tool.py"):
                note("missing-script", "edit_tool.py")
            modules = "assets/remotion/node_modules/"
            tools["remotion"] = all(regular(folder, modules + dep + "/package.json")
                                    for dep in ("remotion", "@remotion/cli"))
        if args.verify:
            info.update(compare(folder, lock["skills"][name]))
            if info["missing"] or info["changed"]:
                note("version-drift", name, 1)
    if profile:
        required = profile["tools"] + (["node", "remotion"] if args.overlays else [])
        for tool in required:
            if not tools.get(tool):
                note("missing-tool", tool)
        if args.episode:
            episode = args.episode.expanduser().resolve()
            for doc in profile["documents"]:
                if Path(doc).name != doc or not doc.endswith(".md"):
                    raise ValueError("invalid document")
                if not regular(episode, doc):
                    note("missing-document", doc)
            if args.profile == "render" and not media_available(episode):
                note("missing-media", "制作成果")
    rc = max((STATUS.index(i["level"]) for i in issues), default=0)
    return {"status": STATUS[rc], "profile": args.profile, "episode_checked": bool(args.episode),
            "target": lock["version"], "verification_requested": args.verify, "skills": results,
            "tools": tools, "issues": issues, "scope": "discovery only"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("doctor", "skills", "check"))
    parser.add_argument("--profile", choices=("assets", "storyboard", "video-prompts", "review", "edit-plan", "render"))
    parser.add_argument("--skills-root", action="append", type=Path, help="Repeat to compare several skill roots")
    parser.add_argument("--episode", type=Path, help="Episode folder containing the Markdown documents")
    parser.add_argument("--verify", action="store_true", help="Hash the files listed in the upstream lock")
    parser.add_argument("--overlays", action="store_true", help="Require local Remotion packages for render")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    if (args.command == "check") != bool(args.profile) or (args.episode and not args.profile):
        parser.error("use check with --profile and optionally --episode")
    if args.overlays and args.profile != "render":
        parser.error("--overlays requires check --profile render")
    try:
        report = inspect(args)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, AttributeError) as error:
        report = {"status": "UNKNOWN", "error": type(error).__name__}
    if args.format == "json":
        print(json.dumps(report, sort_keys=True, indent=2))
    else:
        print(report["status"], args.profile or args.command, "· discovery only")
        if "error" in report:
            print(report["error"], "Check file access and the packaged references.")
        else:
            for name, info in report["skills"].items():
                print(name, " ".join(f"{key}={value}" for key, value in info.items()))
            print("Tools", report["tools"])
            print("Episode checked", report["episode_checked"])
            for issue in report["issues"]:
                print(issue["level"], issue["code"], issue["item"])
    return STATUS.index(report["status"])


if __name__ == "__main__":
    sys.exit(main())
