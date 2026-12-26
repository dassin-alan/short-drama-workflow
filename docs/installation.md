# Install and isolate

Copy only `skills/short-drama-preflight` to a new folder of that name under your agent’s skills directory. Preserve any existing installation. Alternatively ask `$skill-installer` to install that path from `dassin-alan/short-drama-workflow`. Start a new session. Try “Use $short-drama-preflight to check whether this episode can go to editing.”

For the [five upstream packages](upstream-skills.md), use a separate directory and a reviewed checkout. The following optional setup contacts GitHub and creates a new folder. Skip it when a suitable copy exists.

```sh
git clone --branch v0.14.0 --depth 1 https://github.com/zenstory-ai/drama-skills.git drama-reference
git -C drama-reference rev-parse HEAD
python skills/short-drama-preflight/scripts/preflight.py skills --verify --skills-root drama-reference/skills
```

Compare the printed revision with `028d8698c5ce18d66dba4d6e975fa82fb294869e`. Windows checkout line ending conversions can cause a review result. Choose the packages you need. The reference checkout is sufficient for discovery checks without installing the whole suite into a host.

Default search locations are `$CODEX_HOME/skills` (or `~/.codex/skills`) and `~/.agents/skills`. Repeating `--skills-root` replaces both defaults. Use only trusted roots.
