# Compatibility

The reference is [Drama Skills v0.14.0](https://github.com/zenstory-ai/drama-skills/releases/tag/v0.14.0). Only the five listed skills are inspected. A hash difference asks for review. No installed version is replaced. Added files outside the manifest do not affect the hash result.

Python 3.10+ is the target. Windows with Python 3.13 was used for development. Other systems require separate testing. Executable discovery does not establish codec support, a working renderer, model access or a successful export. Remotion detection looks for local package manifests in the editing skill’s `assets/remotion/node_modules`. Use the dependency’s own installation and licensing instructions.

Entry discovery expects a matching name and a nonempty single-line description in the header, as in the pinned packages. It checks these fields with the standard library. It cannot validate general YAML syntax or confirm that a particular host loaded the skill.

The CLI runs locally without account access. No browser, editor, paid service or model is invoked.
