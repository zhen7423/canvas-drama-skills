#!/usr/bin/env python3
"""画布四个工序技能的本地输出检查器。

用途：在技能之间交接时，机械校验 JSON/提示词是否满足画布解析契约。
它检查字段、枚举、数量与明显越界，不替代画布后端解析，也不判断创作质量。

用法：
  python check_canvas_skill_output.py episodes out.json [--source 小说.txt]
  python check_canvas_skill_output.py bible out.json [--partial]
  python check_canvas_skill_output.py shots out.json
  python check_canvas_skill_output.py prompt out.txt [--max-chars 8000]

--source 给出小说原文时，会按画布 source_window.go 的同一规则核对 sourceWindows 引句：
逐字（只容忍空白、引号样式、逗号句号顿号差异）、章内唯一、尾句不早于起句、多集不重叠。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SHOT_SIZES = {"特写", "近景", "中景", "全景", "远景"}
CAMERAS = {"固定", "推", "拉", "摇", "横移", "跟", "环绕", "升降", "手持"}
TRANSITIONS = {"cut", "fadeblack", "fadewhite"}
ROLES = {"主角", "反派", "配角"}
GENDERS = {"男", "女", ""}
CAST_KINDS = {"character", "prop", "scene", "look"}
SOUND_MODES = {"中文对白", "中文旁白", "静音画面", "有声·无台词"}
# 基础模式（去掉语言前缀后的核心），用于带语言前缀的写法如「中文通话对白」「粤语旁白」
BASE_SOUND_MODES = {"对白", "旁白", "静音画面", "有声·无台词"}
# 声音模式允许语言前缀（SKILL.md：语言前缀随作品设置，默认「中文通话对白」）
LANG_PREFIXES = {
    "", "中文", "中文普通话", "普通话", "粤语", "英语", "日语", "韩语",
    "法语", "德语", "俄语", "西班牙语", "葡萄牙语", "意大利语", "阿拉伯语",
    "泰语", "越南语",
}


def parse_sound_mode(text: str) -> str | None:
    """返回命中的模式（带前缀时返回对应标准枚举），非法返回 None。"""
    raw = (text or "").strip()
    if raw in SOUND_MODES:
        return raw
    for base in BASE_SOUND_MODES:
        if len(raw) > len(base) and raw.endswith(base):
            prefix = raw[: len(raw) - len(base)]
            if prefix in LANG_PREFIXES:
                return f"{prefix}{base}"
    return None


BIBLE_ROOT = {
    "logline", "tone", "visualRules", "eraAnchor", "forbiddenElements",
    "allowedExceptions", "characters", "props", "scenes",
}
PARTIAL_ROOT = {"characters", "props", "scenes"}

# A6·总纲§9 验收：结构维度区分锚（遮掉发型配饰仍可辨的脸部结构项）。
# 仅作 advisory 警告——appearance 未见任何结构维度词时提示同框撞脸风险，不阻断契约。
STRUCTURAL_ANCHOR_TERMS = (
    "中下庭", "下庭", "上庭", "后颌", "下颌", "颌宽", "眼睑", "眼窝", "人中",
    "发际", "痣", "唇峰", "颧", "眉骨", "鼻梁", "鼻翼", "瞳距", "脸型", "脸最宽",
    "折叠度", "骨相", "轮廓", "眼裂", "山根", "下巴", "腮",
)
UNVERIFIABLE_MARK = "无法验证"


def collect_unverifiable(data, warnings: list[str], path: str = "") -> None:
    """总纲§9 无法验证纪律：技能标『无法验证』的项不静默放行，集中提示人工复核缺项。"""
    if isinstance(data, dict):
        for k, v in data.items():
            collect_unverifiable(v, warnings, f"{path}.{k}" if path else str(k))
    elif isinstance(data, list):
        for i, v in enumerate(data, 1):
            collect_unverifiable(v, warnings, f"{path}[{i}]")
    elif isinstance(data, str) and UNVERIFIABLE_MARK in data:
        warnings.append(
            f"{path or '根'} 标『无法验证』，需人工复核缺项、不得推断补判：{data.strip()[:60]}"
        )


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def check_episodes(data: dict) -> list[str]:
    errors: list[str] = []
    if set(data) != {"episodes"}:
        fail(errors, f"顶层只能有 episodes，实际 {sorted(data)}")
    episodes = data.get("episodes")
    if not isinstance(episodes, list) or not episodes:
        return errors + ["episodes 必须是非空数组"]
    first_chapters: list[int] = []
    for i, ep in enumerate(episodes, 1):
        if not isinstance(ep, dict):
            fail(errors, f"第{i}集不是对象")
            continue
        required = {"title", "chapters", "synopsis", "hook", "cliffhanger"}
        missing = required - set(ep)
        if missing:
            fail(errors, f"第{i}集缺字段 {sorted(missing)}")
        title = str(ep.get("title", ""))
        if not 6 <= len(title) <= 12:
            fail(errors, f"第{i}集 title 建议 6–12 字，实际 {len(title)}")
        synopsis = str(ep.get("synopsis", ""))
        if not 80 <= len(synopsis) <= 150:
            fail(errors, f"第{i}集 synopsis 建议 80–150 字，实际 {len(synopsis)}")
        chapters = ep.get("chapters")
        if not isinstance(chapters, list) or not chapters:
            fail(errors, f"第{i}集 chapters 必须是非空数组")
        else:
            numbers: list[int] = []
            for ch in chapters:
                if isinstance(ch, bool):
                    fail(errors, f"第{i}集 chapters 元素须为整数或字符串数字，实际 {ch!r}")
                elif isinstance(ch, int):
                    numbers.append(ch)
                elif isinstance(ch, float) and ch.is_integer():
                    numbers.append(int(ch))
                elif isinstance(ch, str) and ch.strip().isdigit():
                    numbers.append(int(ch.strip()))
                else:
                    fail(errors, f"第{i}集 chapters 元素须为整数或字符串数字，实际 {ch!r}")
            if numbers != sorted(numbers):
                fail(errors, f"第{i}集 chapters 未按升序：{chapters}")
            first_chapters.append(numbers[0] if numbers else 0)
        extra = set(ep) - required - {"sourceWindows"}
        if extra:
            fail(errors, f"第{i}集有画布未定义字段 {sorted(extra)}")
        windows = ep.get("sourceWindows")
        if windows is not None:
            if not isinstance(windows, dict):
                fail(errors, f"第{i}集 sourceWindows 必须是对象")
                continue
            for chapter, window in windows.items():
                if not isinstance(window, dict):
                    fail(errors, f"第{i}集章节 {chapter} 的 window 不是对象")
                    continue
                if not window.get("startQuote") or not window.get("endQuote"):
                    fail(errors, f"第{i}集章节 {chapter} 缺 startQuote/endQuote")
                extra_w = set(window) - {"startQuote", "endQuote", "revisitReason"}
                if extra_w:
                    fail(errors, f"第{i}集章节 {chapter} 有额外字段 {sorted(extra_w)}")
    if first_chapters and first_chapters != sorted(first_chapters):
        fail(errors, f"episodes 未按首章升序：{first_chapters}")
    return errors


def check_bible(data: dict, partial: bool, warnings: list[str] | None = None) -> list[str]:
    errors: list[str] = []
    expected = PARTIAL_ROOT if partial else BIBLE_ROOT
    if partial:
        if set(data) != PARTIAL_ROOT:
            fail(errors, f"补全模式只能有 {sorted(PARTIAL_ROOT)}，实际 {sorted(data)}")
    else:
        missing = BIBLE_ROOT - set(data)
        if missing:
            fail(errors, f"完整圣经缺字段 {sorted(missing)}")
        extra = set(data) - BIBLE_ROOT
        if extra:
            fail(errors, f"完整圣经有画布未定义字段 {sorted(extra)}")
    for key, limit in (("characters", 24), ("props", 20), ("scenes", 16)):
        items = data.get(key, [])
        if not isinstance(items, list):
            fail(errors, f"{key} 必须是数组")
            continue
        if len(items) > limit:
            fail(errors, f"{key} 超过上限 {limit}，实际 {len(items)}")
        for i, item in enumerate(items, 1):
            if not isinstance(item, dict):
                fail(errors, f"{key}[{i}] 不是对象")
                continue
            if not item.get("name"):
                fail(errors, f"{key}[{i}] 缺 name")
            aliases = item.get("aliases", [])
            if not isinstance(aliases, list) or not all(isinstance(a, str) for a in aliases):
                fail(errors, f"{key}[{i}] aliases 必须是字符串数组")
            for forbidden in ("source", "frozen", "sourceLine", "evidence"):
                if forbidden in item:
                    fail(errors, f"{key}[{i}] 含画布未定义字段 {forbidden}")
            if key == "characters":
                if item.get("role") not in ROLES:
                    fail(errors, f"角色 {item.get('name')} role 非法：{item.get('role')!r}")
                if item.get("gender", "") not in GENDERS:
                    fail(errors, f"角色 {item.get('name')} gender 非法：{item.get('gender')!r}")
                # v1.3.1 追加三：入镜角色外观一律非空（画外音角色无法机械判别，留人工复核）
                appearance = str(item.get("appearance", ""))
                if not appearance.strip():
                    fail(errors, f"角色 {item.get('name')} appearance 为空（入镜角色须有可生图外观；仅从未露面的画外音角色允许留空，请人工确认）")
                elif warnings is not None and "·Q版" not in str(item.get("name", "")):
                    # A2/A6·区分锚 advisory：appearance 应含一条互斥结构维度锚，同框角色落不同维度。
                    # 未见任何结构维度词只警告（不阻断），Q版化身与本体面部一致豁免。
                    if not any(t in appearance for t in STRUCTURAL_ANCHOR_TERMS):
                        warnings.append(
                            f"角色 {item.get('name')} appearance 未见结构维度区分锚（中下庭/后颌宽/眼睑开合/发际/痣位等），"
                            "同框易撞脸，请人工确认区分锚已写入且同框角色落不同维度（Q版化身豁免）"
                        )
                looks = item.get("looks", [])
                if not isinstance(looks, list):
                    fail(errors, f"角色 {item.get('name')} looks 必须是数组")
                elif len(looks) > 6:
                    fail(errors, f"角色 {item.get('name')} looks 超过 6 套")
                else:
                    for j, look in enumerate(looks, 1):
                        if not isinstance(look, dict):
                            fail(errors, f"角色 {item.get('name')} looks[{j}] 不是对象")
                            continue
                        if not look.get("name") or not look.get("appearance"):
                            fail(errors, f"角色 {item.get('name')} looks[{j}] 缺 name/appearance")
                        extra_l = set(look) - {"name", "appearance", "fromChapter", "toChapter"}
                        if extra_l:
                            fail(errors, f"角色 {item.get('name')} looks[{j}] 有额外字段 {sorted(extra_l)}")
    has_chars = isinstance(data.get("characters"), list) and len(data["characters"]) > 0
    has_scenes = isinstance(data.get("scenes"), list) and len(data["scenes"]) > 0
    if not has_chars and not has_scenes:
        fail(errors, "characters 与 scenes 至少有一个非空")
    return errors


def check_shots(data: dict) -> list[str]:
    errors: list[str] = []
    allowed_root = {"shots", "cast", "episode"}
    extra = set(data) - allowed_root
    if extra:
        fail(errors, f"顶层有画布未定义字段 {sorted(extra)}")
    shots = data.get("shots")
    if not isinstance(shots, list) or not shots:
        return errors + ["shots 必须是非空数组"]
    if len(shots) > 240:
        fail(errors, f"单集镜头数超过 240，实际 {len(shots)}")
    required = {
        "scene", "characters", "looks", "props", "speaker", "dialogue",
        "action", "shotSize", "camera", "durationSeconds", "transition",
        "imagePrompt", "videoPrompt", "sourceQuote",
    }
    for i, shot in enumerate(shots, 1):
        if not isinstance(shot, dict):
            fail(errors, f"第{i}镜不是对象")
            continue
        missing = required - set(shot)
        if missing:
            fail(errors, f"第{i}镜缺字段 {sorted(missing)}")
        if not isinstance(shot.get("characters"), list):
            fail(errors, f"第{i}镜 characters 必须是数组")
        if not isinstance(shot.get("props"), list):
            fail(errors, f"第{i}镜 props 必须是数组")
        if not isinstance(shot.get("looks"), dict):
            fail(errors, f"第{i}镜 looks 必须是对象 {{角色名:造型名}}")
        if len(str(shot.get("sourceQuote", ""))) > 300:
            fail(errors, f"第{i}镜 sourceQuote 超过 300 字")
        if shot.get("shotSize") not in SHOT_SIZES:
            fail(errors, f"第{i}镜 shotSize 非法：{shot.get('shotSize')!r}")
        if shot.get("camera") not in CAMERAS:
            fail(errors, f"第{i}镜 camera 非法：{shot.get('camera')!r}")
        if shot.get("transition") not in TRANSITIONS:
            fail(errors, f"第{i}镜 transition 非法：{shot.get('transition')!r}")
        duration = shot.get("durationSeconds")
        if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not 1 <= duration <= 60:
            fail(errors, f"第{i}镜 durationSeconds 必须在 1–60（小说/剧本模式另须不低于节奏档下限），实际 {duration!r}")
        if not shot.get("imagePrompt"):
            fail(errors, f"第{i}镜 imagePrompt 不能为空")
        if not shot.get("action"):
            fail(errors, f"第{i}镜 action 不能为空")
        # 说话人归属机械兜底：speaker 与 dialogue 同镜同源、speaker 须出镜（画外音须写明画外来源）
        speaker = str(shot.get("speaker", "")).strip()
        dialogue = str(shot.get("dialogue", "")).strip()
        if dialogue and not speaker:
            fail(errors, f"第{i}镜有 dialogue 但 speaker 为空（有词必有说话人）")
        if speaker and not dialogue:
            fail(errors, f"第{i}镜有 speaker 但 dialogue 为空（speaker 与 dialogue 须同镜同源）")
        if speaker and speaker != "旁白":
            characters = shot.get("characters") or []
            if speaker not in characters:
                payload = f"{shot.get('action', '')} {shot.get('videoPrompt', '')}"
                if "画外" not in payload:
                    fail(errors, f"第{i}镜 speaker {speaker!r} 不在本镜 characters 中，且未在 action/videoPrompt 写明画外来源（画外音须写明，否则按归属错误处理）")
    # v1.3.1 追加三：有台词的角色声线不留空（圣经与 cast 合并核对）
    speaking: set[str] = set()
    for shot in shots:
        if isinstance(shot, dict):
            speaker = str(shot.get("speaker", "")).strip()
            dialogue = str(shot.get("dialogue", "")).strip()
            if speaker and dialogue and speaker != "旁白":
                speaking.add(speaker)
    cast = data.get("cast", [])
    if not isinstance(cast, list):
        fail(errors, "cast 必须是数组")
        return errors
    for i, item in enumerate(cast, 1):
        if not isinstance(item, dict):
            fail(errors, f"cast[{i}] 不是对象")
            continue
        if item.get("kind") not in CAST_KINDS:
            fail(errors, f"cast[{i}] kind 非法：{item.get('kind')!r}")
        if not item.get("name"):
            fail(errors, f"cast[{i}] 缺 name")
        if item.get("kind") == "look":
            if not item.get("look"):
                fail(errors, f"cast[{i}] 是 look 但缺 look 名")
            if not item.get("appearance"):
                fail(errors, f"cast[{i}] 是 look 但缺 appearance（画布会丢弃无外观的新造型）")
        elif item.get("look"):
            fail(errors, f"cast[{i}] 填了 look 名但 kind 不是 look：{item.get('kind')!r}")
        if item.get("kind") == "character" and str(item.get("name", "")).strip() in speaking:
            if not str(item.get("voice", "")).strip():
                fail(errors, f"cast[{i}] 角色 {item.get('name')} 在本集有台词但 voice 为空（声线进入视频提示词角色参考行，留空会导致配音随机换嗓）")
    return errors


def check_prompt(text: str, max_chars: int | None) -> list[str]:
    errors: list[str] = []
    if max_chars and len(text) > max_chars:
        fail(errors, f"正文 {len(text)} 字符，超过额度 {max_chars}")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return ["提示词为空"]
    if not re.match(r"^第\d+段视频《.+》$", lines[0]):
        fail(errors, f"首行不是段标题：{lines[0]!r}")
    if len(lines) < 2 or lines[1].count("｜") < 5:
        fail(errors, f"第二行不像参数行：{lines[1] if len(lines) > 1 else ''!r}")
    else:
        params = [p.strip() for p in lines[1].split("｜")]
        if not re.match(r"^\d+秒$", params[0]):
            fail(errors, f"参数行第一段应是总时长『X秒』：{params[0]!r}")
        # 声音模式允许语言前缀（如「中文普通话对白」「粤语对白」），SKILL.md 明示语言前缀随作品设置
        if parse_sound_mode(params[3]) is None:
            fail(errors, f"参数行声音模式非法：{params[3]!r}（应为 {sorted(SOUND_MODES)} 之一，可带语言前缀如「中文普通话」）")
        if params[4] != "无字幕":
            fail(errors, f"参数行第五段应为『无字幕』：{params[4]!r}")
        if not re.match(r"^\d+个镜头$", params[5]):
            fail(errors, f"参数行第六段应是『N个镜头』：{params[5]!r}")
    core_sections = ["【视觉与首帧】", "【场景布局、人物站位与机位轴线】", "【声音】"]
    for sec in core_sections:
        if not any(line.startswith(sec) for line in lines):
            fail(errors, f"缺少核心章节：{sec}")
    headers = [line for line in lines if re.match(r"^【\d{2,}\.\d{2}—\d{2,}\.\d{2}秒｜镜头[^】]+】$", line)]
    if not headers:
        fail(errors, "没有找到【起—止秒｜镜头名】镜头块")
    else:
        seen_starts = []
        for h in headers:
            m = re.match(r"^【(\d+)\.(\d+)—(\d+)\.(\d+)秒｜", h)
            if m:
                start = int(m.group(1)) * 100 + int(m.group(2))
                end = int(m.group(3)) * 100 + int(m.group(4))
                if end <= start:
                    fail(errors, f"镜头块时间码起止异常：{h!r}")
                seen_starts.append(start)
        ordered = True
        for a, b in zip(seen_starts, seen_starts[1:]):
            if b < a:
                ordered = False
        if not ordered:
            fail(errors, "镜头块起始时间码不是递增连续")
    if "@图片" in text or "@视频" in text or "@音频" in text or "REF-" in text or "PLAN-" in text:
        fail(errors, "出现本画布不支持的参考图标签")
    return errors


QUOTE_RUNES = set("“”‘’\"'「」『』`")
CLAUSE_RUNES = set("。．.，,、")
SOURCE_HEADING = re.compile(
    r"^\s*(?:第\s*[0-9０-９零一二三四五六七八九十百千万两]+\s*(?:章|节|回|集)|Chapter\s+[0-9]+)"
)


def normalize_for_match(text: str) -> list[str]:
    """镜像画布 source_window.go 的归一化：忽略空白、字面量 \\n、引号样式，
    逗号/句号/顿号（含全角）连续出现时归并为一个断句标记；其余字符原样保留。"""
    out: list[str] = []
    collapsed = False
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in "nrt":
            i += 2
            continue
        if ch.isspace() or ch in QUOTE_RUNES:
            i += 1
            continue
        if ch in CLAUSE_RUNES:
            if not collapsed:
                out.append("|")
                collapsed = True
            i += 1
            continue
        out.append(ch)
        collapsed = False
        i += 1
    return out


def index_all(hay: list[str], needle: list[str]) -> list[int]:
    size = len(needle)
    if size == 0 or len(hay) < size:
        return []
    return [i for i in range(len(hay) - size + 1) if hay[i:i + size] == needle]


def load_source_chapters(path: Path) -> dict[int, str]:
    """按标题行切章，顺序号（从 1 起）即画布章节序号；标题行本身不计入正文。"""
    chapters: dict[int, str] = {}
    current, buffer = 0, []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if SOURCE_HEADING.match(line):
            if current:
                chapters[current] = "\n".join(buffer)
            current, buffer = current + 1, []
            continue
        if current:
            buffer.append(line)
    if current:
        chapters[current] = "\n".join(buffer)
    return chapters


def check_episode_windows(data: dict, chapters: dict[int, str]) -> tuple[list[str], list[str]]:
    """镜像画布 validatePlanWindows / SourceWindow.Bounds 的校验。"""
    errors: list[str] = []
    warnings: list[str] = []
    episodes = data.get("episodes")
    if not isinstance(episodes, list):
        return errors, warnings

    def numbers(ep: dict) -> list[int]:
        result: list[int] = []
        for ch in ep.get("chapters") or []:
            if isinstance(ch, bool):
                continue
            if isinstance(ch, int):
                result.append(ch)
            elif isinstance(ch, float) and ch.is_integer():
                result.append(int(ch))
            elif isinstance(ch, str) and ch.strip().isdigit():
                result.append(int(ch.strip()))
        return result

    uses: dict[int, int] = {}
    for ep in episodes:
        if isinstance(ep, dict):
            for n in numbers(ep):
                uses[n] = uses.get(n, 0) + 1
    last_end: dict[int, int] = {}
    for i, ep in enumerate(episodes, 1):
        if not isinstance(ep, dict):
            continue
        own = numbers(ep)
        windows = ep.get("sourceWindows")
        if windows is None:
            windows = {}
        if not isinstance(windows, dict):
            continue
        window_chapters: set[int] = set()
        for key, window in windows.items():
            try:
                n = int(str(key).strip())
            except ValueError:
                fail(errors, f"第{i}集 sourceWindows 的键 {key!r} 不是章节序号")
                continue
            window_chapters.add(n)
            if n not in own:
                fail(errors, f"第{i}集的取材范围引用了不属于本集的第 {n} 章")
                continue
            if not isinstance(window, dict):
                continue
            start = str(window.get("startQuote", "")).strip()
            end = str(window.get("endQuote", "")).strip()
            if not start or not end:
                continue  # 已由 check_episodes 报错
            if n not in chapters:
                fail(errors, f"第{i}集第 {n} 章：--source 里没有第 {n} 章，无法核对引句")
                continue
            hay = normalize_for_match(chapters[n])
            start_key, end_key = normalize_for_match(start), normalize_for_match(end)
            if min(len(start_key), len(end_key)) < 8:
                warnings.append(
                    f"第{i}集第 {n} 章引句偏短（归一后 {min(len(start_key), len(end_key))} 字），"
                    "章内重复会被画布判为“不唯一”，建议换成 15–40 字、带人名或具体名词的完整句"
                )
            start_hits, end_hits = index_all(hay, start_key), index_all(hay, end_key)
            if not start_hits:
                fail(errors, f"第{i}集第 {n} 章：startQuote 在本章中不存在 →「{start[:30]}」")
            elif len(start_hits) > 1:
                fail(errors, f"第{i}集第 {n} 章：startQuote 在本章出现 {len(start_hits)} 次，不唯一 →「{start[:30]}」")
            if not end_hits:
                fail(errors, f"第{i}集第 {n} 章：endQuote 在本章中不存在 →「{end[:30]}」")
            elif len(end_hits) > 1:
                fail(errors, f"第{i}集第 {n} 章：endQuote 在本章出现 {len(end_hits)} 次，不唯一 →「{end[:30]}」")
            if len(start_hits) == 1 and len(end_hits) == 1:
                if end_hits[0] < start_hits[0]:
                    fail(errors, f"第{i}集第 {n} 章：取材尾句位于起句之前")
                elif start_hits[0] < last_end.get(n, 0) and not str(window.get("revisitReason", "")).strip():
                    fail(errors, f"第{i}集与前集在第 {n} 章的取材有重叠或倒序，且缺 revisitReason")
                else:
                    last_end[n] = max(last_end.get(n, 0), end_hits[0] + len(end_key))
        for n in own:
            if n not in window_chapters and uses.get(n, 0) > 1:
                fail(errors, f"第 {n} 章被拆为多集，第{i}集缺少 sourceWindows 的首尾引句")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="画布技能输出检查器")
    parser.add_argument("kind", choices=["episodes", "bible", "shots", "prompt"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--partial", action="store_true", help="bible 只检查补全模式三数组")
    parser.add_argument("--max-chars", type=int, default=8000, help="prompt 的整段字符上限，默认 8000；画布正文额度为 min(模型额度−段首参考图说明−2, 12000)，按实际注入【篇幅】覆盖")
    parser.add_argument("--source", type=Path, help="episodes 专用：小说原文 txt，按“第X章/节/回/集”或“Chapter N”标题行切章，顺序号即画布章节序号；给出时逐条核对 sourceWindows 引句")
    args = parser.parse_args()

    warnings: list[str] = []
    raw = args.path.read_text(encoding="utf-8")
    if args.kind == "prompt":
        errors = check_prompt(raw, args.max_chars)
    else:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            print(f"FAIL  JSON 解析失败：{exc}")
            return 1
        if not isinstance(data, dict):
            print("FAIL  顶层必须是对象")
            return 1
        if args.kind == "episodes":
            errors = check_episodes(data)
            if args.source is not None:
                chapters = load_source_chapters(args.source)
                if not chapters:
                    print(f"FAIL  {args.source} 里没有识别到章节标题行（需形如“第一章 …”或“Chapter 1 …”）")
                    return 1
                more, warnings = check_episode_windows(data, chapters)
                errors += more
        elif args.kind == "bible":
            errors = check_bible(data, args.partial, warnings)
        else:
            errors = check_shots(data)
        collect_unverifiable(data, warnings)

    for warning in warnings:
        print(f"  ! {warning}")
    if errors:
        print(f"FAIL  {args.path}：{len(errors)} 个问题")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"PASS  {args.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
