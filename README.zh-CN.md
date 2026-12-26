# 短剧制作工作流

[English](README.md) · [安装](docs/installation.md) · [上游技能](docs/upstream-skills.md) · [兼容范围](docs/compatibility.md)

换电脑、接手项目或准备剪辑前，先确认缺少哪些技能、工具和材料。这个仓库提供原创的 `short-drama-preflight`。它使用 Python 3.10+ 标准库，默认离线，只读检查，不会安装软件、改稿、生成媒体或启动剪辑。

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
