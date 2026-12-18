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
逐字（只容忍空白、引号样式、逗号句号顿号及省略号差异）、章内唯一、尾句不早于起句、多集不重叠。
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


def parse_sound_mode(text: str) -> str | None:
    """语言来自作品设置，不限定为预设语言。"""
    raw = text.strip()
    if raw in SOUND_MODES or (len(raw) > 2 and raw.endswith(("对白", "旁白"))):
        return raw
    return None


BIBLE_ROOT = {
    "logline", "tone", "visualRules", "eraAnchor", "forbiddenElements",
    "allowedExceptions", "characters", "props", "scenes",
}
PARTIAL_ROOT = {"characters", "props", "scenes"}

UNVERIFIABLE_MARK = "无法验证"


def collect_unverifiable(data, warnings: list[str], path: str = "") -> None:
    """提示混入成品的流程标记。"""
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
            if len(numbers) != len(set(numbers)) or any(n <= 0 for n in numbers):
                fail(errors, f"第{i}集章节序号须是互不重复的正整数")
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
                if not all(isinstance(window.get(key), str) and window[key].strip() for key in ("startQuote", "endQuote")):
                    fail(errors, f"第{i}集章节 {chapter} 缺 startQuote/endQuote")
                if "revisitReason" in window and not isinstance(window["revisitReason"], str):
                    fail(errors, f"第{i}集章节 {chapter} 的 revisitReason 须为字符串")
                extra_w = set(window) - {"startQuote", "endQuote", "revisitReason"}
                if extra_w:
                    fail(errors, f"第{i}集章节 {chapter} 有额外字段 {sorted(extra_w)}")
    if first_chapters and first_chapters != sorted(first_chapters):
        fail(errors, f"episodes 未按首章升序：{first_chapters}")
    return errors


def check_bible(data: dict, partial: bool, warnings: list[str] | None = None) -> list[str]:
    errors: list[str] = []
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
                if partial and warnings is not None and not str(item.get("appearance") or "").strip():
                    warnings.append(f"补全角色 {item.get('name')} 缺少外观，请确认是否需要出图及是否允许补全")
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
    if not partial and not has_chars and not has_scenes:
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
        if speaker and speaker not in {"旁白", "画外音"}:
            characters = shot.get("characters") or []
            if isinstance(characters, list) and speaker not in characters:
                payload = f"{shot.get('action', '')} {shot.get('videoPrompt', '')}"
                if "画外" not in payload:
                    fail(errors, f"第{i}镜 speaker {speaker!r} 不在本镜 characters 中，且未在 action/videoPrompt 写明画外来源（画外音须写明，否则按归属错误处理）")
    # 新建发声角色的声线由 ParseScript 校验。
    speaking: set[str] = set()
    for shot in shots:
        if isinstance(shot, dict):
            speaker = str(shot.get("speaker", "")).strip()
            dialogue = str(shot.get("dialogue", "")).strip()
            if speaker and dialogue and speaker not in {"旁白", "画外音"}:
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
    text = text.strip()
    if max_chars and len(text) > max_chars:
        fail(errors, f"正文 {len(text)} 字符，超过额度 {max_chars}")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return ["提示词为空"]
    if not re.match(r"^第\d+段视频《.+》$", lines[0]):
        fail(errors, f"首行不是段标题：{lines[0]!r}")
    total = declared = None
    if len(lines) < 2 or lines[1].count("｜") != 5:
        fail(errors, f"第二行不像参数行：{lines[1] if len(lines) > 1 else ''!r}")
    else:
        params = [p.strip() for p in lines[1].split("｜")]
        if not re.match(r"^\d+(?:\.\d{1,2})?秒$", params[0]):
            fail(errors, f"参数行第一段应是总时长『X秒』：{params[0]!r}")
        else:
            whole, _, fraction = params[0][:-1].partition(".")
            total = int(whole) * 100 + int(fraction.ljust(2, "0"))
        if parse_sound_mode(params[3]) is None:
            fail(errors, f"参数行声音模式非法：{params[3]!r}（应为 {sorted(SOUND_MODES)} 之一，可带语言前缀如「中文普通话」）")
        if params[4] != "无字幕":
            fail(errors, f"参数行第五段应为『无字幕』：{params[4]!r}")
        if not re.match(r"^\d+个镜头$", params[5]):
            fail(errors, f"参数行第六段应是『N个镜头』：{params[5]!r}")
        else:
            declared = int(params[5].removesuffix("个镜头"))
    # 可选的段首说明没有固定栏目。用镜头数及相邻切点检查是否漏镜。
    clock = re.compile(r"^【(\d{2,})\.(\d{2})—(\d{2,})\.(\d{2})秒｜镜头[^】]+】$")
    headers = [m for line in lines if (m := clock.fullmatch(line))]
    if not headers:
        fail(errors, "没有找到【起—止秒｜镜头名】镜头块")
    if declared is not None and len(headers) != declared:
        fail(errors, f"参数行声明 {declared} 个镜头，识别到 {len(headers)} 个")
    previous = 0
    for m in headers:
        a, b, c, d = map(int, m.groups())
        start, end = a * 100 + b, c * 100 + d
        if start != previous or end <= start:
            fail(errors, f"镜头块时间码不连续或起止异常：{m[0]}")
        previous = end
    if total is not None and previous > total:
        fail(errors, "末镜结束时间超过参数行总时长")
    if "@图片" in text or "@视频" in text or "@音频" in text or "REF-" in text or "PLAN-" in text:
        fail(errors, "出现本画布不支持的参考图标签")
    return errors


QUOTE_RUNES = set("“”‘’\"'「」『』`")
CLAUSE_RUNES = set("。．.，,、…")
SOURCE_HEADING = re.compile(
    r"^\s*(?:第\s*[0-9０-９零一二三四五六七八九十百千万两]+\s*(?:章|节|回|集)|Chapter\s+[0-9]+)"
)


def normalize_for_match(text: str) -> tuple[list[str], list[int], list[int]]:
    """镜像画布 source_window.go 的归一化：忽略空白、字面量 \\n、引号样式，
    逗号/句号/顿号/省略号（含全角）连续出现时归并为一个断句标记；其余字符原样保留。"""
    out: list[str] = []
    starts, ends = [], []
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
                starts.append(i)
                ends.append(i + 1)
                collapsed = True
            else:
                ends[-1] = i + 1
            i += 1
            continue
        out.append(ch)
        starts.append(i)
        ends.append(i + 1)
        collapsed = False
        i += 1
    return out, starts, ends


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
        values = ep.get("chapters")
        if not isinstance(values, list):
            return result
        for ch in values:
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
            for n in set(numbers(ep)):
                uses[n] = uses.get(n, 0) + 1
    # --source 可能是整本原文，批次之外的章节不属于本次任务。
    for n in sorted(uses.keys() - chapters.keys()):
        fail(errors, f"--source 里没有第 {n} 章")
    ordered = sorted(uses)
    for left, right in zip(ordered, ordered[1:]):
        if right > left + 1 and left in chapters and right in chapters:
            warnings.append(f"第 {left} 章与第 {right} 章之间有未覆盖章节，请核对本批范围，画布可能自动补集")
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
                continue
            if not all(any(ch.isalnum() for ch in quote) for quote in (start, end)):
                fail(errors, f"第{i}集第 {n} 章：首尾引句都需含正文")
                continue
            raw = chapters[n]
            start_key = normalize_for_match(start)[0]
            end_key = normalize_for_match(end)[0]
            if min(len(start_key), len(end_key)) < 8:
                warnings.append(
                    f"第{i}集第 {n} 章引句偏短（归一后 {min(len(start_key), len(end_key))} 字），"
                    "章内重复会被画布判为“不唯一”，建议换成 15–40 字、带人名或具体名词的完整句"
                )
            # 与画布一致，先匹配唯一原文。混用逐字匹配和排版容差时，统一按原文位置判断重叠。
            first, last = raw.find(start), raw.find(end)
            if first >= 0 and last >= 0 and raw.rfind(start) == first and raw.rfind(end) == last:
                start_hits, end_hits = [first], [last]
                stop = last + len(end)
            else:
                hay, starts, ends = normalize_for_match(raw)
                a, b = index_all(hay, start_key), index_all(hay, end_key)
                start_hits = [starts[idx] for idx in a]
                end_hits = [starts[idx] for idx in b]
                stop = ends[b[0] + len(end_key) - 1] if b else 0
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
                elif start_hits[0] < last_end.get(n, 0) and not any(ch.isalnum() for ch in str(window.get("revisitReason") or "")):
                    fail(errors, f"第{i}集与前集在第 {n} 章的取材有重叠或倒序，且缺 revisitReason")
                else:
                    last_end[n] = max(last_end.get(n, 0), stop)
        for n in own:
            if n not in window_chapters and uses.get(n, 0) > 1:
                fail(errors, f"第 {n} 章被拆为多集，第{i}集缺少 sourceWindows 的首尾引句")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="画布技能输出检查器")
    parser.add_argument("kind", choices=["episodes", "bible", "shots", "prompt"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--partial", action="store_true", help="bible 只检查补全模式三数组")
    parser.add_argument("--max-chars", type=int, help="按本次画布注入的【篇幅】检查正文长度")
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
