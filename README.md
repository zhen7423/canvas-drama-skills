# canvas-drama-skills

影策画布短剧制作台使用四个独立写作技能。每道工序选一个，导入时保留同目录的 `SKILL.md` 和整套 `references/`。各技能的版本在入口的 `metadata.version` 中。

| 工序 | 技能 | 输出 |
| --- | --- | --- |
| 分集 | [canvas-episode-planning](canvas-episode-planning/SKILL.md) · 2.7.1 | episodes，同章分用时带 sourceWindows |
| 资产 | [canvas-asset-extraction](canvas-asset-extraction/SKILL.md) · 2.7.1 | 作品圣经，或补全部分的三个数组 |
| 分镜 | [canvas-storyboard-split](canvas-storyboard-split/SKILL.md) · 2.8.0 | shots、cast，按请求补 episode |
| 视频 | [canvas-video-prompt-seedance25](canvas-video-prompt-seedance25/SKILL.md) · 2.8.0 | 段标题、参数行、必要的共用信息和定时镜头块 |

[封面提示词](canvas-cover-prompt/SKILL.md) 2.7.1 单独使用。[小说合规改造](novel-compliance-rewrite/SKILL.md) 2.2.1 在制作台外处理原文，需带上 scripts 和 templates。已确认的改稿和术语表随作品交给下游。

## 使用说明

- 素材、对白权限、项目设置和本次输出格式优先。对白密度用于估时，允许连续无词镜。剧本保留全量台词，已有分镜逐镜转录。
- 角色可按开关补全，关键道具可只出现一次。首镜人物站位保留画布识别的间隔号。打戏增强和惊悚氛围按作品设置生效。
- 视频按本段清单区分编号参考、普通附件和无图。共用说明按需保留，标题、参数行、切点、台词及收势按素材稿。
- 新编分镜先核对位置、动作可行性、信息来源与可用时长。视频提示词按定稿机位写清可见结果，分别延续各处状态与声源。已有分镜仍按原稿转录。
- [本地预检](_tools/README.md) 检查结构和取材，不判断创作质量。

### 已导入技能怎么升版本

画布技能库里**重新上传同名技能会生成一条新技能（新 ID）**，旧条目仍在，工序里选的还是旧的那条。三条路的差别：

| 路径 | 技能 ID | 适用来源 | 已有作品是否自动生效 | 注意 |
| --- | --- | --- | --- | --- |
| 在线编辑 | 不变，只加新版本 | 上传/本地来源 | 是 | **GitHub 来源的技能禁止在线编辑**，画布会拒绝并提示「请在仓库修改后执行同步」 |
| GitHub 同步 | 不变，只加新版本 | 仅 GitHub 来源 | 是 | 开了自动更新的条目每 6 小时同步一次；也可手动触发 |
| 重新上传 | **新 ID** | 任意 | **否** | 必须回到每部作品的制作设置，把四道工序重新指到新条目 |

- 在线编辑与同步都要求基于当前版本保存；别处已改过时会报「技能已在其他地方更新，请重新加载后再保存」，重新加载再存即可。
- 版本号取自 `SKILL.md` frontmatter 里 `metadata:` 下的 `version:` 键；缺这个键时在线编辑会用时间戳当版本标签，所以画布技能都显式写了 `metadata.version`。
