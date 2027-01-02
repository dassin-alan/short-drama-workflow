# Short Drama Workflow

[简体中文](README.zh-CN.md) · [Install](docs/installation.md) · [Example](examples/synthetic-episode/README.md) · [Compatibility](docs/compatibility.md)

Find out what is missing before handing a short drama to the next person. The offline [preflight skill](skills/short-drama-preflight/SKILL.md) checks one workstation or episode without installing software, sending prompts, reading draft text or rendering media.

## A good opening can hide a broken ending

The standalone [production audit](skills/production-audit/SKILL.md) compares shot states, asset revisions, continuity, timeline and technical delivery. Use Python 3.10+, FFmpeg and FFprobe on PATH. The generator writes geometric test patterns and silent audio in a new directory.

~~~sh
python examples/export-check/generate.py demo-media
python skills/production-audit/scripts/audit.py examples/export-check/manifest.json demo-media/tail.mp4 --mode sample
python skills/production-audit/scripts/audit.py examples/export-check/manifest.json demo-media/tail.mp4 --mode full
~~~

Expect a passing half-second sample followed by a blocked full decode. Replace tail with ok for 48 decoded frames. Only a clean full run sets `technical_export_verified`. Earlier preflight commands keep their original behavior. See [format and limits](skills/production-audit/references/guide.md).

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

## Plan an episode before decoding

Run `python skills/production-audit/scripts/audit.py examples/export-check/episode.json --plan`. The synthetic handoff covers 48 frames with exclusive stops at 24 and 48. Dependencies must occur earlier in timeline order. A selected take must match the approved asset versions. Failed and superseded work still counts against the illustrative 320-cent ceiling. Mark an older take superseded before replacing it. Reconcile an unknown charge before retrying. This offline planner neither submits jobs nor verifies billing. Removing a ledger entry or changing the coat prevents edit output. Pass a media file and `--mode full` instead of `--plan` to decode the final export. The container check distinguishes MP4, MOV and 3GP by primary brand. Metadata alone cannot certify decodability.
