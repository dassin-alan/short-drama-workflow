---
name: production-audit
description: Check production handoffs, shot continuity, asset versions and local video exports with FFprobe and FFmpeg. Use for technical review before delivery.
---

# Production Audit

Run `python scripts/audit.py MANIFEST VIDEO --mode metadata` on trusted local inputs. Select `sample --seconds 0.5` to decode an opening interval, or `full` for the complete file. Use Python 3.10+, FFmpeg and FFprobe.

Review each finding. Resume draft shots, reconcile versions, explain discontinuities or repair the export independently. Never infer complete playback from metadata or sampling. Report artistic review separately. Do not modify source footage.

[Format and limits](references/guide.md)
