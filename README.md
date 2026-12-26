# Short Drama Workflow

[简体中文](README.zh-CN.md) · [Install](docs/installation.md) · [Example](examples/synthetic-episode/README.md) · [Compatibility](docs/compatibility.md)

Find out what is missing before handing a short drama to the next person. The offline [preflight skill](skills/short-drama-preflight/SKILL.md) checks one workstation or episode without installing software, sending prompts, reading draft text or rendering media.

## Try a handoff

Use Python 3.10+ from the repository root. The tool uses only the standard library.

```sh
python skills/short-drama-preflight/scripts/preflight.py doctor
python skills/short-drama-preflight/scripts/preflight.py skills --verify --format json
python skills/short-drama-preflight/scripts/preflight.py check --profile storyboard --episode examples/synthetic-episode
python -m unittest discover -s tests
```

A clean machine without the optional upstream skills will report missing packages. The tests supply their own fixtures. With the storyboard skill installed, the example passes the storyboard check. Try adding `/incomplete` to the episode path to see the missing visual brief reported. The sample intentionally lacks footage.

## Choose the right check

| Goal | Command after the script name |
| --- | --- |
| Inspect the selected packages without a draft | `doctor` |
| Compare five upstream packages against 64 pinned files | `skills --verify` |
| Plan an edit without footage | `check --profile edit-plan --episode DIR` |
| Check media candidates and local tools | `check --profile render --episode DIR` |

Exit codes are 0 for pass, 1 for review, 2 for blocked or invalid arguments and 3 for unknown. See [workflow](docs/workflow.md) for limits.

## Attribution

The original contribution here is a preflight tool, workflow guidance, fixtures and tests. Five external skills come from [Drama Skills](https://github.com/zenstory-ai/drama-skills/tree/v0.14.0). They are installed separately. See [upstream skills](docs/upstream-skills.md) and [notices](THIRD_PARTY_NOTICES.md).
