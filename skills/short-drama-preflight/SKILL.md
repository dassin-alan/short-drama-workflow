---
name: short-drama-preflight
description: Check a short drama workstation or episode handoff for missing skills, mixed versions, incomplete paperwork and editing dependencies. Use before storyboarding, writing video prompts or rendering, or after moving workstations. 适用于短剧制作环境恢复、技能版本核对、分镜与剪辑交接预检。
---

# Short Drama Preflight

Run `python -B scripts/preflight.py` from this skill directory with Python 3.10+. Select a narrow check when the user needs only one stage. Read the report before suggesting changes. Never install tools, rewrite a draft or start production as part of this check.

1. For a machine handoff use `doctor`. For pin verification use `skills --verify`. Supply `--skills-root DIR` once per directory containing skill folders to override default discovery. A duplicate needs a decision about which root to use.
2. For a single stage use `check --profile storyboard --episode EPISODE_DIR`. Profiles are `assets`, `storyboard`, `video-prompts`, `review`, `edit-plan` and `render`. See [required inputs](references/workflow-profiles.json). Without an episode, only the environment is checked. Add `--overlays` to render when complex screen text needs Remotion.
3. Interpret `PASS` as a discovery result for the requested scope. File presence cannot establish editorial quality, rights, valid media or renderability. Only `--verify` reads the [pinned files](references/upstream.lock.json) for byte comparisons. Report unverified parts and name the next step.
4. For sharing, append `--format json`. The report contains generic item names, dependency availability and counts. Do not append private paths or draft content. Handle failures using [troubleshooting](references/troubleshooting.md).

For paper plans, distinguish `edit-plan` from the upstream editor's deeper `check --plan-only`. For final work, require a real media check and playback review. Stop at diagnosis unless further work was requested.
