# 末班车的失物箱

这是一份原创的纸面交接示例。两名虚构角色，一个车站，六个镜头共 30 秒。示例使用便于阅读的精简字段，演示材料发现与剪辑计划。镜头文件名是占位引用，目录中没有真实影像或音频。

从仓库根目录运行以下两次检查。需事先安装分镜技能。

```sh
python skills/short-drama-preflight/scripts/preflight.py check --profile storyboard --episode examples/synthetic-episode
python skills/short-drama-preflight/scripts/preflight.py check --profile storyboard --episode examples/synthetic-episode/incomplete
```

第一条应通过。第二条因[缺失视觉设定的样例](incomplete/剧本.md)返回 2。对完整示例做 render 检查也应返回 2，因为没有真实制作成果。不要将这一结果当作自动审片。
