---
name: novel-compliance-rewrite
description: 在接入画布前审查或改写小说文本，按指定平台和项目要求定位风险、维护术语及修改台账，校验改稿。也可单独核对剧名、备案和交付事项。
metadata:
  version: "2.2.1"
---

# 小说合规审查与改写

该技能在制作台外独立使用。按用户要求选择审查、局部改写或完整交付。只审查时报告有原文依据的问题，不批量改稿。只核对剧名或备案时直接查对应参考。

## 判断依据

分别记录适用的法规及版本、平台规则、项目要求和编辑建议。参考资料是历史摘录，优先使用当前适用的文件。不能证实条款来源、发布状态或适用范围时标为待核，避免把建议写成法定义务或承诺过审。

- 正文对照[平台风险目录](references/redline-catalog.md)。根据语境区分危险过程、后果描述、转述、批判和普通词义。词表用于定位，单字命中不直接判违规。
- 涉及申报分类、特殊题材、已备案变更时查[法规与备案](references/regulation-and-filing.md)及[变更核对](references/filing-workflow.md)。区分文字校订、改名和人物定位或故事走向变化。
- 剧名、简介、封面看[标题与内容一致性](references/title-shell-rules.md)。字幕、标识、授权看[成片交付](references/delivery-compliance.md)。

## 修改范围

保留原作因果、人物动机、叙事顺序和能安全保留的细节。优先调整具体呈现。变更人物学段、身份、能力代价、关键关系或结局，须有明确项目依据。若已指定学段迁移，连同年龄、称谓、服装、课程和场景统一核对，保留映射供下游使用。禁止沿用其他作品的专名、禁词表或集数安排。参见[局部改写示例](references/rewrite-playbook.md)。

## 文件处理

原著只读，输出另存。使用 UTF-8。以下命令从技能目录运行，路径和章节取实际项目。`$range` 用实际起止章或 `all`。选章前确认标题能被脚本识别为“第1章”形式，无可识别章节时脚本可能按全文处理。

```powershell
python -X utf8 scripts/scan.py --src $src --chapters $range --out $work
```

读命中行和相邻段落。用 `templates/ledger.template.md` 记录原文物理行、依据、处理与复核结果。按需建立制表符分隔的映射，参见 `templates/` 下同名样例。

- `line_map.tsv` 用从 1 开始的原文物理行号、新全文、规则号。适合需改主语、语序或语义的句子。
- `scene_map.tsv` 用起行、止行、多段新文、规则号。段落用字面量 `\n` 分隔。整行映射优先于场景映射，再处理词句替换。
- `rules.tsv` 用标签、原文、替换文。只写上下文一致的替换。保护短词时用标签 Z 和完整词恒等映射。项目专用词表不改共享默认数据。

只传实际使用的映射。下例使用自选词表和整行映射。默认词表经项目确认适用后才移除 `--no-default-rules`。有场景映射时，构建与报告均追加 `--scenes $scenes`。使用缩进、范围或专用残留词表时两处参数保持一致。

```powershell
python -X utf8 scripts/check_align.py --src $src --lines $lines
python -X utf8 scripts/build.py --src $src --dst $dst --chapters $range --lines $lines --rules $rules --no-default-rules
python -X utf8 scripts/audit.py --file $dst --expect-chapters $count
python -X utf8 scripts/report.py --src $src --dst $dst --chapters $range --lines $lines --rules $rules --no-default-rules --out $report
```

`$count` 取所选范围内实际章节数。无整行映射时省略对齐命令。按[校验要点](references/pitfalls-and-validation.md)复核错位、残留、场景范围和语义。失败项修正后复跑，未解决项说明影响。

完整改写交付改稿、台账与术语表、处理报告和复现所需的映射及检查结果。下游使用确认的处理稿、适用规则和映射，按实际版本核对关键引句。
