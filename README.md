# canvas-drama-skills

面向 [影策画布（ddcat-ai/open-ai-canvas）](https://github.com/ddcat-ai/open-ai-canvas) 短剧制作台的四个写作技能，覆盖「小说 → 分集 → 资产 → 分镜 → 视频提示词」的整条结构化管线。

每个技能只负责一道工序，输出画布能直接解析的 JSON 或提示词正文；技能之间通过画布注入的上下文接力，互不越界。

## 技能一览

| 技能 | 工序 | 版本 | 读取 | 产出 |
| --- | --- | --- | --- | --- |
| [`canvas-episode-planning`](canvas-episode-planning/) | 分集规划 | 1.3.0 | 章节原文、上一集结尾悬念、圣经摘要、单集时长 | `episodes[]`：`title` / `chapters` / `synopsis` / `hook` / `cliffhanger`，按章节切分时附 `sourceWindows` |
| [`canvas-asset-extraction`](canvas-asset-extraction/) | 资产提取 | 1.3.0 | 小说抽样或本集原文、已有圣经、待补全名单 | 作品圣经 9 个根字段；补全模式只输出 `characters` / `props` / `scenes` |
| [`canvas-storyboard-split`](canvas-storyboard-split/) | 分镜拆分 | 1.3.0 | 单集素材（小说 / 剧本 / 已有分镜）、角色表、道具表、场景表、世界锚卡 | `shots[]`（14 字段，≤240 镜）与 `cast[]`（本集新登场资产） |
| [`canvas-video-prompt-seedance25`](canvas-video-prompt-seedance25/) | 视频提示词 | 1.3.0 | 段素材稿、可发送参考图清单、声音模式、篇幅额度、上一段末镜记录 | 可直接发送给 Seedance 2.5 的多镜头段提示词正文 |

```
小说章节
  │
  ▼
① 分集规划 ──episodes（title / chapters / synopsis / hook / cliffhanger / sourceWindows）
  │
  ▼
② 资产提取 ──圣经（characters / props / scenes / looks / 世界锚卡）
  │
  ▼
③ 分镜拆分 ──shots（14 字段）+ cast（新资产、新造型）
  │            └─ 新资产外观缺失 → 回到 ② 补全模式
  ▼
④ 视频提示词 ──段提示词正文（段标题 / 参数行 / 五章节 / 镜头块）
```

## 安装

### 方式一：导入 zip 包

[`packages/`](packages/) 内是各技能的最新版导入包，包内为 `SKILL.md` + `references/*.md`：

- `canvas-episode-planning-v1.3.0.zip`
- `canvas-asset-extraction-v1.3.0.zip`
- `canvas-storyboard-split-v1.3.0.zip`
- `canvas-video-prompt-seedance25-v1.3.0.zip`

在画布技能库中逐个导入，然后在项目的制作台设置里，把四道写作工序分别选为对应技能。

### 方式二：从仓库目录导入

每个技能目录都是独立的技能包根目录（`SKILL.md` 在第一层），可直接作为技能包来源使用；也可以只复制需要的那个技能目录。

## 使用要点

- **四个技能按工序各选一个**，不要在同一工序叠多个技能；它们只服务制作台的结构化管线，不是画布 Agent 工具链的技能。
- **输出契约由画布注入**：字段名、枚举、数量上限、素材范围以画布每次提示词为准，技能本身不重复抄写 JSON 契约。
- **`references/` 必须与 `SKILL.md` 一起保留**：画布会按 `SKILL.md` 里的链接递归加载这些方法文件，链接缺失会导致整道工序读取失败。
- **视频提示词技能绑定 Seedance 2.5 的写法**（多镜头时间线、参考图标记、声音模式）；换其他视频模型时，段结构与篇幅规则仍然适用，模型写法部分需要自行调整。

## 输出预检工具

[`_tools/check_canvas_skill_output.py`](_tools/check_canvas_skill_output.py) 是本地预检脚本，按画布解析契约检查模型输出的 JSON 或段提示词（字段、枚举、上限、时间码、外部标签），仅依赖 Python 3.10+ 标准库：

```bash
python _tools/check_canvas_skill_output.py episodes plan.json [--source 小说.txt]
python _tools/check_canvas_skill_output.py bible bible.json [--partial]
python _tools/check_canvas_skill_output.py shots shots.json
python _tools/check_canvas_skill_output.py prompt segment.txt [--max-chars N]
```

用法与校验范围见 [_tools/README.md](_tools/README.md)。它是画布契约的本地镜像，不替代画布后端解析。

## 设计原则

- **先对齐画布代码，再谈方法**：所有字段、枚举、上限均对照画布后端的解析与提示词代码核对，不凭经验新增字段。
- **只借方法，不借格式**：借鉴成熟的短剧编剧、镜头设计与连续性管理方法，但不引入其他工具链的标签体系和外部工序。
- **证据分层**：原文事实、受限的设计补全、画风建议分开记录。角色外观原文没写的，按时代、身份、年龄段设计并做同批差异化核对；道具与场景没写的留空。
- **单轮直接交付**：技能不写提问、等待确认、阶段锁等流程，避免与画布的统一写作策略冲突。

## 版本记录

| 版本 | 说明 |
| --- | --- |
| v1.3.0（四技能统一版本） | 四个技能版本号对齐。分集规划：补充 `sourceWindows` 引句选取规则（15–40 字带人名的完整句、逐字复制、唯一性自查、标点容忍范围），针对画布“取材首尾引句在本章中不存在或不唯一”报错；预检工具新增 `--source` 按画布同一规则核对引句。资产 / 分镜 / 视频：角色外观改为“原文事实 + 受限设计补全”，解决人物描述过简；道具严格入画 ≥2 次才建档；系统面板归道具、意识空间等归场景，并贯通分镜与视频工序的画面文字写法。分镜 / 视频：小说改编允许内心独白——原文心理描写承担观众必须知道、角色说不出口的信息时，保留为出声的心声（改编模式 `speaker` 写角色名、逐字模式按原文有无引号分流），数量跟剧情走不设硬配额，只禁交代前情、复述画面、替代冲突与连排；独白镜 `action` 写明嘴唇不动，视频工序据此按画外心声写、不对口型。 |
| v1.2.x | 终审修订：对齐画布代码契约（时长分流、`voice` 留空、`cast` 造型校验、`sourceWindows` 规则）；精简上下文；新增内容红线词改写规则；修正视频篇幅口径（画布【篇幅】已是硬上限九成）。 |
| v1.1.0 / v1.2.0 | 前期优化版本，仅在本地保留，未随仓库发布。 |

## 说明

本仓库是独立于影策画布项目维护的技能包。画布的解析契约可能随版本调整，如遇字段或校验不一致，以画布当前代码为准，并同步更新技能与预检脚本。
