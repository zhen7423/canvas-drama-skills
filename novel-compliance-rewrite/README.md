# novel-compliance-rewrite · 小说合规改造

把网文原著改造成**可过审的漫剧/微短剧改编底稿**。不是删减敏感词，而是在保住情绪强度的前提下更换违规载体。

## 何时用

- 拿到一部网文，要做漫剧/短剧改编，需要先出一份合规底稿；
- 已有剧本/小说被平台退审，要定位并修复违规点；
- 要判断书名、简介、封面是否踩 9.1 / 9.2 红线；
- **已备案项目想改名/改设定，要判断是否触发重新备案**；
- **成片送审前自查字幕、片头标注、AI 标识**。

## 快速起手

```powershell
$PY = "C:\Users\Zzhen\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$S  = "D:\Workspace\AI漫剧\SKILL\canvas-drama-skills\novel-compliance-rewrite\scripts"

# ① 扫描定位（只读，产出逐章标记 + 高危行清单）
& $PY -X utf8 "$S\scan.py" --src "<原著.txt>" --chapters 1-83 --out "~work"

# ② 人工建台账后，构建改写稿
& $PY -X utf8 "$S\build.py" --src "<原著.txt>" --dst "<小说-改.txt>" `
    --chapters 1-83 --rules "~work\rules.tsv" --lines "~work\line_map.tsv"

# ③ 双闸门校验
& $PY -X utf8 "$S\check_align.py" --src "<原著.txt>" --lines "~work\line_map.tsv"
& $PY -X utf8 "$S\audit.py" --file "<小说-改.txt>"

# ④ 生成报告
& $PY -X utf8 "$S\report.py" --src "<原著.txt>" --dst "<小说-改.txt>" `
    --lines "~work\line_map.tsv" --rules "~work\rules.tsv" --out "<合规处理报告.md>"
```

**通过判据**：`疑似错位 0` + `残留 {}` + `重复行号 []`，且已人工抽读重灾章。
有历史定稿时追加**逐行 diff**（判据：差异行数 0）——语感别扭、子串污染、术语混用只有比对能发现。

## 回归验收

已用《无限复活》1–83 章真实数据（11,001 行 / 21.6 万字 / 83 章）跑通全套脚本：
整行重写 163 条、词表命中 939、改动 679 行、残留 0、对齐错位 0、**与人工定稿逐行差异 0**。
详见 `examples/case-wuxian-fuhuo.md` §九。

## 目录

```
novel-compliance-rewrite/
├── SKILL.md                          # 主流程与硬约束（先读这个）
├── references/
│   ├── redline-catalog.md            # 平台红线全表 2.1–9.2 + 机检关键词
│   ├── regulation-and-filing.md      # 最新版自查表：禁拍13/备案1/压量5 + 25条十一项 + 罚则
│   ├── filing-workflow.md            # ★备案流程与变更闸门（第16条）
│   ├── delivery-compliance.md        # ★成片交付合规（第26/27/34条）
│   ├── rewrite-playbook.md           # 六大改写手法 + 前后对照实例
│   ├── title-shell-rules.md          # 剧名/简介/封面判定与五处同改
│   └── pitfalls-and-validation.md    # 六个真实坑 + 校验闸门总表（A/B/C/D）
├── scripts/
│   ├── scan.py                       # ① 扫描定位
│   ├── build.py                      # ② 三层引擎构建
│   ├── check_align.py                # ③ 闸门A：行号对齐
│   ├── audit.py                      # ③ 闸门B：残留/格式
│   ├── report.py                     # ④ 交付报告
│   └── data/
│       ├── rules.default.tsv         # 默认词句映射（含 L0 保护规则）
│       ├── residue.default.txt       # 强禁词表（必须清零）
│       └── watch.default.txt         # 观察词表（只看密度）
├── templates/
│   ├── line_map.template.tsv         # 整行重写模板
│   ├── rules.template.tsv            # 项目专属词表模板
│   └── ledger.template.md            # 改编红线台账模板
└── examples/
    └── case-wuxian-fuhuo.md          # 完整实战案例（验收基准）
```

## 三层引擎

| 层 | 文件 | 粒度 | 优先级 |
|---|---|---|---|
| L1 | `line_map.tsv` | 整行重写 | 最高 |
| L2 | `scene_map.tsv` | 多行段落替换 | 中 |
| L3 | `rules.tsv` | 词句互斥最长匹配 | 最低 |
| L0 | `rules.tsv` 中 `Z` 标签 | 恒等保护映射 | 在 L3 内最优先 |

L0 存在的理由：`妈` 是「妈妈」的子串，不加保护会把"妈妈的耳朵"改成"妈该死耳朵"。

## 权威依据

- `D:\Workspace\AI漫剧\合规参考\动画微短剧（漫剧）内容创作建议·平台合规红线.md`（432 行）
- **《微短剧剧本自查表（完整版重建）(1)(1).xlsx》**（最新版，3 表：剧本自查19项 / 特殊题材备案13项 / 法规红线与播出合规23项）
  - 路径：`D:\Documents\xwechat_files\wxid_cglouwzwmckt22_5afe\msg\file\2026-12\`
  - 旧版《微短剧剧本合规自查表.xlsx》已被取代，差异见 `references/regulation-and-filing.md` §八
- 《微短剧发展管理办法》（总局令第16号，2026-09-01 施行）

## v2 升级要点（依据最新版自查表）

| 新增 | 内容 | 为什么重要 |
|---|---|---|
| `filing-workflow.md` | 备案时间轴、特殊题材判定、材料清单、**第16条变更速查表**、罚则 | **改名要办变更、改人物定位/走向要重新备案**——决定合规改造必须在备案前做 |
| `delivery-compliance.md` | 第26条中文字幕、第27条片头标注、第34条AI每集标识、第10条素材授权 | 文本合格 ≠ 能上线；系统面板英文标识是漫剧高频雷区 |
| Step 0 备案判定 | 流水线前置闸门 | 先判时机再动文本，避免白改 |
| watch 词表扩充 | 外文词/炫富词/擦边剧名词/封建糟粕/特殊题材触发词 | 覆盖新表新增雷点 |
| 台账模板 §六§七 | 备案状态栏 + 交付合规栏 | 把行政流程纳入台账，不再只管文本 |

## 环境要求

Windows + PowerShell 5.1。**一律写 .py 文件再执行**，不要内联嵌套引号跑中文 Python。
内置运行时（库齐全）：`C:\Users\Zzhen\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`，统一加 `-X utf8`。