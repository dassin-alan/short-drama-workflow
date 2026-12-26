# Check an episode

Give `--episode` the folder containing the documents directly, e.g. `剧集/EP001`. Without this option all checks are environment-only. To check one installed skill without requiring all five, use the corresponding profile. Each profile is a checklist for this handoff, not a mandatory production standard.

| Profile | Required when checking an episode |
| --- | --- |
| assets | 剧本.md |
| storyboard | 剧本.md, 视觉设定.md |
| video-prompts | 剧本.md, 视觉设定.md, 分镜.md |
| review | The previous three and 视频提示词.md |
| edit-plan | 剧本.md, 分镜.md, 视频提示词.md, 剪辑单.md |
| render | Edit-plan documents and a media candidate in 制作成果 |

The render profile requires ffmpeg and ffprobe on PATH. Add `--overlays` to require Node.js and local Remotion manifests. Files are checked by name and nonzero size. The media check looks directly in 制作成果 and its immediate subdirectories for a video or a still plus audio. It does not decode media, check every cut, follow story continuity or validate rights.

For deeper validation, use the [upstream editor](https://github.com/zenstory-ai/drama-skills/blob/v0.14.0/skills/short-drama-edit/SKILL.md) with its own documented prerequisites. Its paper mode accepts a plan before footage exists. Full checking and playback are separate steps.
