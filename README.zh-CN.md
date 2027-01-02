# 短剧制作工作流

[English](README.md) · [安装](docs/installation.md) · [上游技能](docs/upstream-skills.md) · [兼容范围](docs/compatibility.md)

换电脑、接手项目或准备剪辑前，先确认缺少哪些技能、工具和材料。这个仓库提供原创的 `short-drama-preflight`。它使用 Python 3.10+ 标准库，默认离线，只读检查，不会安装软件、改稿、生成媒体或启动剪辑。

## 成片验收 · 开头正常，片尾损坏

[独立生产检查](skills/production-audit/SKILL.md)核对镜头状态、资产版本、连戏、时间线和成片规格。需要 Python 3.10+、FFmpeg、FFprobe。生成器只在新目录中生成几何图案和静音轨。

~~~sh
python examples/export-check/generate.py demo-media
python skills/production-audit/scripts/audit.py examples/export-check/manifest.json demo-media/tail.mp4 --mode sample
python skills/production-audit/scripts/audit.py examples/export-check/manifest.json demo-media/tail.mp4 --mode full
~~~

前半秒抽检通过，完整解码预期退出 2。换成 ok.mp4 后全片应有 48 帧。只有全片通过才标记为技术验收通过。原资料预检不变，艺术审片仍由人完成。

## 试用《末班车的失物箱》

从仓库根目录运行。已安装上游分镜技能时，前两次分镜检查分别应通过和报告缺失视觉设定。

```sh
python skills/short-drama-preflight/scripts/preflight.py check --profile storyboard --episode examples/synthetic-episode
python skills/short-drama-preflight/scripts/preflight.py check --profile storyboard --episode examples/synthetic-episode/incomplete
python skills/short-drama-preflight/scripts/preflight.py check --profile edit-plan --episode examples/synthetic-episode
python skills/short-drama-preflight/scripts/preflight.py skills --verify --format json
```

[合成示例](examples/synthetic-episode/README.md)包含两位角色、一个场景和六个镜头，共 30 秒。没有实际视频。准备渲染时应提示缺少制作成果。未安装对应上游技能时也会列出缺项。

用 `--skills-root` 指定技能父目录，重复传入可比较多个位置。`--verify` 逐字节核对上游 v0.14.0 的五项技能，未开启时只检查入口等基本条件。输出默认隐藏本机路径。0 表示当前范围通过，1 表示待复核，2 表示阻塞或参数错误，3 表示无法判定。

五个上游技能按需单独安装。详见[使用边界](docs/workflow.md)及[来源声明](THIRD_PARTY_NOTICES.md)。

## 生成剪辑清单

运行 `python skills/production-audit/scripts/audit.py examples/export-check/episode.json --plan`，核对镜头依赖、服装与场景版本、选用素材和模拟费用。两段镜头共 48 帧，结束帧不计入区间。未确认扣费时不得重试，已通过的素材必须先明确标为已替代才能换版。计划检查不访问生成服务。把 `--plan` 换成媒体路径与 `--mode full` 才会验证容器并完整解码。
