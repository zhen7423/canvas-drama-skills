# canvas-drama-skills

面向 [影策画布（ddcat-ai/open-ai-canvas）](https://github.com/ddcat-ai/open-ai-canvas) 短剧制作台的四个写作技能，覆盖「小说 → 分集 → 资产 → 分镜 → 视频提示词」的整条结构化管线。

每个技能只负责一道工序，输出画布能直接解析的 JSON 或提示词正文；技能之间通过画布注入的上下文接力，互不越界。

## 技能一览

| 技能 | 工序 | 版本 | 读取 | 产出 |
| --- | --- | --- | --- | --- |
| [`canvas-episode-planning`](canvas-episode-planning/) | 分集规划 | 1.5.0 | 章节原文、上一集结尾悬念、圣经摘要、单集时长 | `episodes[]`：`title` / `chapters` / `synopsis` / `hook` / `cliffhanger`，按章节切分时附 `sourceWindows` |
| [`canvas-asset-extraction`](canvas-asset-extraction/) | 资产提取 | 1.5.0 | 小说抽样或本集原文、已有圣经、待补全名单 | 作品圣经 9 个根字段；补全模式只输出 `characters` / `props` / `scenes` |
| [`canvas-storyboard-split`](canvas-storyboard-split/) | 分镜拆分 | 1.5.0 | 单集素材（小说 / 剧本 / 已有分镜）、角色表、道具表、场景表、世界锚卡 | `shots[]`（14 字段，≤240 镜）与 `cast[]`（本集新登场资产） |
| [`canvas-video-prompt-seedance25`](canvas-video-prompt-seedance25/) | 视频提示词 | 1.5.0 | 段素材稿、可发送参考图清单、声音模式、篇幅额度、上一段末镜记录 | 可直接发送给 Seedance 2.5 的多镜头段提示词正文 |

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

- `canvas-episode-planning-v1.5.0.zip`
- `canvas-asset-extraction-v1.5.0.zip`
- `canvas-storyboard-split-v1.5.0.zip`
- `canvas-video-prompt-seedance25-v1.5.0.zip`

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

## 方法参考来源

四个技能的方法层细化参考了以下两个开源短剧技能库（只吸收创作与镜头方法，输出格式、字段契约与工序边界完全独立，技能文件内不含任何第三方标签体系）：

| 参考库 | GitHub |
| --- | --- |
| 漫剧老李技能套装（manju-laoli-skill） | <https://github.com/lixiaoxiao9888-create/manju-laoli-skill> |
| drama-skills 短剧技能集 | <https://github.com/zenstory-ai/drama-skills> |

## 版本记录

### v1.5.0（当前版本）

围绕**并行出片**（同一段内的多段提示词同时独立生成、段间不接力直接硬切）统一站位口径，并修复三路复查发现的口径漂移。四个技能版本号统一为 1.5.0。

**视频提示词 `canvas-video-prompt-seedance25`**

- [SKILL.md](canvas-video-prompt-seedance25/SKILL.md) 新增「并行出片站位规范」：段首一行式站位声明（每人「画面位置＋依托物＋朝向＋姿态＋手头事务」、附轴线行、全员原位无位移）、单一方位权威（镜行只写依托物锚与位移增量，不再复述绝对画面左右）、首镜人物锚带归属局部（禁悬空指代）、摆位必入画、站位恒定（跨段硬切不重掷：素材稿写了位移按稿渲染，没写位移则位置朝向依托物沿用素材稿的跨段站位账）。
- [模型行为对策](canvas-video-prompt-seedance25/references/model-behavior.md)「位置不合并」补并行段例外：绝对画面左右由段首站位声明承担，镜行只写前后景与间隔陈设。
- 交付自检与反模式同步：并行段 5 项额外自检；新增反模式"镜行复述段首绝对画面左右"；跨段收势承接注明并行段不适用。

**分镜拆分 `canvas-storyboard-split`**

- `imagePrompt` 站位起幅升级为「画面位置（左/右/中）＋依托物＋朝向」粒度（如"画面左·背靠石柱·侧身朝右"），禁"站在旁边"类悬空描述；多人同场写明各人画面位置，供下游视频提示词按站位声明直接渲染。
- 转场节明确：同场景不连续节拍同样默认 `cut`，不写接力或走位衔接镜（配合并行出片各段独立生成）。

**资产提取 `canvas-asset-extraction`**

- `looks` 收录口径与边缘实体细则对齐：只收原文明示且被叙事明确标记或跨多场持续/反复重现的造型变化，一次性场景级小改动不进。
- 道具建档判据明确：入画 ≥2 次必要，功能判据仅用于 ≥20 件时的保留取舍。
- 方法清单"角色六要素"更正为"角色四要素"；设计项归属表述补全（设计只落在角色 `appearance` 与发声角色的 `voice`）。

**分集规划 `canvas-episode-planning`**

- 主文补齐跨集长线悬念账：任一集结束时 ≥2 条未解长线问题、本集至少新增或推进 1 条、跨度 ≥5 集、不得连续 ≥8 集不提醒，与分集决策手册口径一致。

### v1.4.0

针对实拍反馈的两类高频废片——**两人同框被合成一张脸**、**打戏切镜动作断掉**——补上跨镜身份锁与动作接力，四个技能版本号统一。

**视频提示词 `canvas-video-prompt-seedance25`**

- [模型行为对策](canvas-video-prompt-seedance25/references/model-behavior.md) 新增「双人同框身份锁」：同句双点名（各带参考图编号，首次指代禁"他／她／两人／双方／对方"）、一人一个不同维度的可见区分锚、写明画面左右与前后景及两人间隔的具体陈设；并锁定"同一角色同段只挂一张编号""不写两人扭打成一团"。
- 同文件新增「跨镜动作接力」：镜尾状态锚（谁在哪／手在哪／持物在谁手里／面朝哪）、镜首承接句、接触点只演一次（出招镜收在"将中未中"，受击镜从"已受力"起手，2–3 帧命中顿拍只归受击镜）、跨镜三不变（攻守方向／持械手／两人距离），反打必须写明"过肩反打、机位换到受击方斜后方"。
- [SKILL.md](canvas-video-prompt-seedance25/SKILL.md)：`【角色与参考图】` 节补区分锚与左右站位要求；「多镜头时间线」与交付自检各补三条／两条对应项；`description` 去掉 8000 字符硬编码，改为画布注入的【篇幅】额度。

**分镜拆分 `canvas-storyboard-split`**

- [动作与打戏](canvas-storyboard-split/references/action-and-fight.md) 一、动作顺接新增「打戏跨镜接触点分配」与「同回合三不变」：出招镜收在将中未中、受击镜从已受力起手，顿拍归受击镜；反打镜在 `camera`／`imagePrompt` 写明机位换边，换手镜在 `action` 写交接动作，切镜不默认改变两人距离。
- 同文件四、打戏分镜新增「同框两人各带区分锚」：两人在画时各写一个跨镜不变的可见差异，并写明画面左右与前后景，禁用"两人对峙""二人同框"这类聚合词。

**资产提取 `canvas-asset-extraction`**

- [设计补全与反撞脸](canvas-asset-extraction/references/design-completion.md) 二、差异矩阵新增「同框常客指定区分锚」：常打对手戏的两人在 `appearance` 里各指定一个不同维度的可见差异，保证下游分镜与视频提示词能一句复述。

**分集规划 `canvas-episode-planning`**

- 本版无内容变更，仅对齐版本号。

### v1.3.1

四技能方法层细化（方法来源见上方「方法参考来源」，只借方法不借格式），并经真实小说前 20 章全链路跑测与全面复查修订。按技能分列：

**分集规划 `canvas-episode-planning`**

- 新增 [题材追看与反转手册](canvas-episode-planning/references/genre-playbook.md)：题材三问速查、实权三角、四种易混戏剧动作、揭秘五筛、因果反转六式、升级真伪四问、反派基线与受挫配额。
- 新增 [首集特殊处理](canvas-episode-planning/references/first-episode.md)：择点五条件、开场钩子六路、观众缘四选一、开篇爬坡五证明。
- [分集决策手册](canvas-episode-planning/references/episode-craft.md) 扩充：信息负荷拆分与删减次序、钩子支付账、载体三问、因果三连与人情依据、跨章合并次序、故事框架与排集策略、主动制造型悬念账。
- 容量初始刻度（字数／事件回合 → 集数换算）；断章新增循环激励型与规则半揭型（死亡循环／规则怪谈题材）；同章拆集判定与跨章拼接边界写法；多线交织单集以主视角为主线。
- `sourceWindows` 引句唯一性补充「原文本章自带整段重复」的成因与处理。

**资产提取 `canvas-asset-extraction`**

- 新增 [设计补全与反撞脸](canvas-asset-extraction/references/design-completion.md)：套话黑名单五维、全剧视觉差异矩阵、唯一记忆点互斥、亲缘外观联动、体态轮廓、佩戴兼容与引用闭环。
- 新增 [边缘实体与写法细则](canvas-asset-extraction/references/edge-cases.md)：媒介中介四类、带字道具字迹五选一、群体角色建档（占角色名额）、场景方位基准与状态变体、带屏默认面、氛围转写、参照做旧与知情分离、灵异与非人实体建档（非血腥可拍化三法）、同貌分身区分点。
- 外貌检索面扩到五类并新增指代核清；声线改为两步法（先检索原文线索，再受限设计）。
- **空值杜绝硬规则**：入镜角色 `appearance` 一律非空；有发声台词的角色（含对白、喊叫、心声、画外音）`voice` 一律非空——声线从「原文未写明留空」改为受限设计补全（主要角色写全音域质地＋语速停顿＋紧绷特征，次要配角一行简写，同剧相近声线拉开听感区分点）。此改动对齐画布视频提示词的角色参考行机制：声线文字直接进入配音参考，留空会导致每段随机换嗓。新增声线写法示例五则。

**分镜拆分 `canvas-storyboard-split`**

- 新增 [对话节奏与表演供给](canvas-storyboard-split/references/dialogue-rhythm.md)：回合制切镜、开口密度与发言长度（高潮长台词豁免）、台词重音标定、景别三段律与特写配额、表演供给库、口型纪律。
- [动作与打戏](canvas-storyboard-split/references/action-and-fight.md) 重写扩充：渲染负载护栏（独立动作单元判定与每镜上限）、打戏四拍与贴脸档配比、受击借位三拍法、技能链镜档、大幅劈砍头顶留空间。
- [镜头设计与覆盖](canvas-storyboard-split/references/shot-craft.md) 扩充：镜头间衔接（180°／30°／视线引导切）、镜头经济与冗余删除、群像数人头与三级分工、画面三要素、角度语义速查、摄影机行为句式库、戏剧落点秒数换算、惊悚节拍档（细节锚点链／悬置时长／惊吓一瞬拆两镜）。
- 道具账四必写；台词镜神态允许从供给库合法补全；`sourceQuote` 允许省略号跳读；内容偏短时的合规填充方向。
- 同步空值硬规则：有台词的新角色 `voice` 不留空（cast 示例已更新）；新角色 `appearance` 仍须原文依据，设计补全归资产工序。

**视频提示词 `canvas-video-prompt-seedance25`**

- 新增 [模型行为对策](canvas-video-prompt-seedance25/references/model-behavior.md)：Seedance 2.5 已知行为对策句、方向词消歧、同框口型防串、小道具朝向与单实例锁、无图段五要素复述（非人实体换身份气质＋异常点）、空间与人群细则。
- [写法手册](canvas-video-prompt-seedance25/references/seedance-writing.md) 扩充：台词发声窗口两级核算（实际情绪档语速优先，7 字/秒仅作下限粗筛）、反应镜结构与多人差异化、末镜可承接性自检、打戏打击感三件套、恐怖物在场与惊吓镜写法、音效纵深（事件链／远近两层／死寂转余响）。
- 无分镜降级路径（仅原文直投时自建最小镜序）；氛围惊悚声型与喊声归类；段内镜数健康区间（4–8 镜为宜）；精简取舍判据。

**配套**：预检工具新增两条非空检查（圣经角色外观、分镜 cast 有台词角色声线）；全面复查修复 5 处表述矛盾与滞后（详见 [核对报告 v1.3.1](核对报告-v1.3.1.md)）。

### 历史版本

| 版本 | 说明 |
| --- | --- |
| v1.3.0 | 四技能版本号对齐。分集规划：补充 `sourceWindows` 引句选取规则（15–40 字带人名的完整句、逐字复制、唯一性自查、标点容忍范围），针对画布"取材首尾引句在本章中不存在或不唯一"报错；预检工具新增 `--source` 按画布同一规则核对引句。资产 / 分镜 / 视频：角色外观改为"原文事实 + 受限设计补全"；道具严格入画 ≥2 次才建档；系统面板归道具、意识空间归场景。分镜 / 视频：小说改编允许内心独白（出声的心声，独白镜嘴唇不动、不对口型），只禁交代前情、复述画面、替代冲突与连排。 |
| v1.2.x | 终审修订：对齐画布代码契约（时长分流、`cast` 造型校验、`sourceWindows` 规则）；精简上下文；新增内容红线词改写规则；修正视频篇幅口径。当时的 `voice` 留空策略已在 v1.3.1 改为有台词必填。 |
| v1.1.0 / v1.2.0 | 前期优化版本，仅在本地保留，未随仓库发布。 |

## 说明

本仓库是独立于影策画布项目维护的技能包。画布的解析契约可能随版本调整，如遇字段或校验不一致，以画布当前代码为准，并同步更新技能与预检脚本。
