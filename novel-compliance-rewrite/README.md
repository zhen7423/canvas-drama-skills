# 小说合规改造

使用 [SKILL.md](SKILL.md) 中的审查或改写流程。脚本从本目录执行，完整交付需保留 scripts、scripts/data、templates 和 references。单独审查无需生成改稿。

脚本只识别“第1章”形式的数字章节。项目表默认追加到内置表；只用项目表时为 build.py 和 report.py 同时指定 `--no-default-rules`。报告按实际使用的参数生成复现命令，不能从正文反推构建选项。
