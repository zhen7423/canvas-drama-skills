#!/usr/bin/env python3
"""画布四个工序技能的本地输出检查器。

用途：在技能之间交接时，机械校验 JSON/提示词是否满足画布解析契约。
它检查字段、枚举、数量与明显越界，不替代画布后端解析，也不判断创作质量。

用法：
  python check_canvas_skill_output.py episodes out.json
  python check_canvas_skill_output.py bible out.json [--partial]
  python check_canvas_skill_output.py shots out.json
  python check_canvas_skill_output.py prompt out.txt [--max-chars 8000]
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
BIBLE_ROOT = {
    "logline", "tone", "visualRules", "eraAnchor", "forbiddenElements",
    "allowedExceptions", "characters", "props", "scenes",
}
PARTIAL_ROOT = {"characters", "props", "scenes"}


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


def check_bible(data: dict, partial: bool) -> list[str]:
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
        if params[3] not in SOUND_MODES:
            fail(errors, f"参数行声音模式非法：{params[3]!r}")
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


def main() -> int:
    parser = argparse.ArgumentParser(description="画布技能输出检查器")
    parser.add_argument("kind", choices=["episodes", "bible", "shots", "prompt"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--partial", action="store_true", help="bible 只检查补全模式三数组")
    parser.add_argument("--max-chars", type=int, default=8000, help="prompt 的整段字符上限，默认 8000；画布正文额度为 min(模型额度−段首参考图说明−2, 12000)，按实际注入【篇幅】覆盖")
    args = parser.parse_args()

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
        elif args.kind == "bible":
            errors = check_bible(data, args.partial)
        else:
            errors = check_shots(data)

    if errors:
        print(f"FAIL  {args.path}：{len(errors)} 个问题")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"PASS  {args.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
