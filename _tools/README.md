# 画布技能输出检查器（外部工具）

`check_canvas_skill_output.py` 是四个工序技能（分集规划 / 资产提取 / 分镜拆分 / 视频提示词）交接时的**本地机械预检**工具。它只校验 JSON / 提示词是否满足画布解析契约（字段、枚举、数量上限、明显越界），**不替代画布后端解析，也不判断创作质量**。

> 本工具是外部流程，**不被画布技能装配加载**，也不写进任何技能成品正文。技能 SKILL.md 内不再引用本工具；用法统一收敛到本文件。

## 运行环境

- 任意 Python 3.10+（仅用标准库，无第三方依赖）。
- 文件一律按 UTF-8 读取。

## 用法

```bash
python check_canvas_skill_output.py <kind> <path> [--partial] [--max-chars N] [--source 小说.txt]
```

`--source` 仅用于 `episodes`：给出小说原文 txt 后，按画布 `source_window.go` 的同一规则核对章节是否存在、提示批内可能的缺章，并逐条核对 `sourceWindows` 引句——优先逐字匹配，未能唯一定位时容忍空白、引号样式、逗号句号顿号及省略号差异、章内唯一、尾句不早于起句、多集不重叠、拆多集不漏范围。原文按“第X章/节/回/集”或“Chapter N”标题行切章，出现顺序即画布章节序号；引句归一后不足 8 字会提示引句偏短（不判失败）。

| kind | 输入 | 校验内容 |
| --- | --- | --- |
| `episodes` | 分集规划 JSON | 顶层仅 `episodes`；每集 `title`(6–12字)/`chapters`/`synopsis`(80–150字)/`hook`/`cliffhanger`；`chapters` 接受整数、整数值浮点或字符串数字（拒布尔），须升序；按章节切分时 `sourceWindows` 的 `startQuote`/`endQuote` 必填、仅允许 `revisitReason` 额外字段；各集首章升序。 |
| `bible` | 作品圣经 JSON | 完整模式校验 9 个根字段；`characters`≤24、`props`≤20、`scenes`≤16；角色 `role`∈{主角,反派,配角}、`gender`∈{男,女,空}；初建允许外观留空，补全时缺角色外观只提示；`looks`≤6 且每套含 `name`/`appearance`；禁止 `source`/`frozen`/`sourceLine`/`evidence` 等画布未定义字段；初建时 `characters` 与 `scenes` 至少一个非空，补全可只给道具。 |
| `shots` | 分镜 JSON | 顶层仅 `shots`/`cast`/`episode`；单集≤240 镜；每镜 14 字段齐全；`shotSize` 五枚举、`camera` 九枚举、`transition`∈{cut,fadeblack,fadewhite}；`durationSeconds` 在 1–60（小说/剧本模式另须不低于节奏档下限，由画布按素材类型判定）；`sourceQuote`≤300 字；`cast` 的 `kind`∈{character,prop,scene,look}，`look` 类须含造型名与非空 `appearance`，非 `look` 类不得填造型名；**本集有台词的 cast 新角色 `voice` 非空**（v1.3.1 追加三：按 shots 的 speaker+dialogue 汇总发声名单核对；旁白除外）。 |
| `prompt` | 段提示词纯文本 | 首行段标题、第二行参数行（总时长/画幅/画风/声音模式/无字幕/镜头数）；可省略共用章节，总秒数可带小数，镜头数与参数行一致；镜头块时间码 `SS.hh—SS.hh秒` 自零开始且相邻连续；禁止 `@图片`/`@视频`/`@音频`/`REF-`/`PLAN-` 等本画布不支持的标签。 |

### 选项

- `--partial`：仅 `bible` 有效。补全模式（LateAsset）只校验 `characters`/`props`/`scenes` 三数组，不要求完整 9 根字段。
- `--max-chars N`：仅 `prompt` 有效，按实际注入的【篇幅】检查整段字符数，未传时不限制。

## 退出码与输出

- 通过：打印 `PASS  <path>`，退出码 `0`。
- 不通过：打印 `FAIL  <path>：N 个问题` 及逐条原因，退出码 `1`。
- JSON 解析失败或顶层非对象：直接 `FAIL`，退出码 `1`。

## 与画布契约的关系

字段名、枚举值、数量上限以画布后端 `backend/internal/production/parse.go`、`prompts.go` 及分镜/时长校验代码为准。本工具是这些契约的本地镜像，便于交接前自查；若画布契约调整，应同步更新本工具，而不是反过来以本工具臆造字段。

## 回归检查

在仓库根目录执行 `python -X utf8 _tools/verify_v180.py`，校验六个技能的引用以及四道写作工序的本地样例。文件名沿用旧命令。
