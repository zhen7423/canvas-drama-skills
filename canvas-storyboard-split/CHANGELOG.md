# canvas-storyboard-split 版本日志

> 本文件不随工序加载（不在 references/、不由 SKILL.md 必读方法链接）；技能版本以 SKILL.md frontmatter `version` 字段为准。

- **2.3.0（2026-12-11）**：Q版心声同镜共存支持——配合资产层与视频提示词层Q版化身规则。①speaker规范追加Q版心声例外（speaker={本体名}·Q版，characters同时列本体与Q版，action写Q版开口＋本体闭嘴）；②内心独白节新增「Q版心声同镜共存」完整子块（speaker/characters/action/imagePrompt/shotSize/durationSeconds/计数口径/scene/transition/混用规则），硬上限不变；③非开口时长占比追加Q版心声镜例外（计入画内开口）；④说话人归属自检speaker枚举追加Q版条目与归属核对；⑤交付自检独白镜action检查与speaker检查追加Q版模式分支；⑥反模式追加Q版心声两条（本体也开口/Q版未写萌化比例）；⑦dialogue-rhythm §九位置纪律后追加「Q版心声同镜共存表演供给」子节（七种萌化专属动作库＋符号元素写法＋本体闭嘴反应约束）。字段契约/枚举/上限不变。