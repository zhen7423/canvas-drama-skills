"""保留原命令入口，验证当前技能包的引用与画布交接示例。"""
import json
import re
import unittest
from pathlib import Path

import check_canvas_skill_output as check

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("canvas-episode-planning", "canvas-asset-extraction", "canvas-storyboard-split",
          "canvas-video-prompt-seedance25", "canvas-cover-prompt", "novel-compliance-rewrite")


def examples(skill, language, file="examples.md"):
    text = (ROOT / skill / "references" / file).read_text(encoding="utf-8")
    return re.findall(r"```" + language + r"\n(.*?)\n```", text, re.S)


class SkillTests(unittest.TestCase):
    def test_links(self):
        for name in SKILLS:
            with self.subTest(name=name):
                root = ROOT / name
                pending = [root / "SKILL.md"]
                seen = set()
                while pending:
                    path = pending.pop()
                    if path in seen:
                        continue
                    self.assertTrue(path.is_relative_to(root), path)
                    seen.add(path)
                    content = path.read_text(encoding="utf-8")
                    for link in re.findall(r"\]\(([^)#\s]+\.md)\)", content):
                        pending.append((path.parent / link).resolve())
                self.assertFalse(set((root / "references").glob("*.md")) - seen)

    def test_windows(self):
        chapter = {1: "她打开门。门外空无一人。她低头捡起信封。"}
        def window(a, b):
            return {"chapters": [1], "sourceWindows": {"1": {"startQuote": a, "endQuote": b}}}
        episodes = [window("她打开门。", "门外空无一人。"), window("她低头捡起信封。", "她低头捡起信封。")]
        self.assertFalse(check.check_episode_windows({"episodes": episodes}, chapter)[0])
        episodes[1]["sourceWindows"]["1"]["startQuote"] = "门外空无一人。"
        self.assertTrue(check.check_episode_windows({"episodes": episodes}, chapter)[0])

    def test_batch_coverage(self):
        source = {1: "她到了。", 2: "她敲门。", 3: "门开了。"}
        def check_chapters(numbers):
            return check.check_episode_windows({"episodes": [{"chapters": numbers}]}, source)
        self.assertEqual(check_chapters([2, 3]), ([], []))
        self.assertTrue(check_chapters([4])[0])
        errors, warnings = check_chapters([1, 3])
        self.assertFalse(errors)
        self.assertTrue(warnings)
        invalid = {"episodes": [{"chapters": 1}]}
        self.assertTrue(check.check_episodes(invalid))
        self.assertEqual(check.check_episode_windows(invalid, source), ([], []))

    def test_quote_boundaries(self):
        def window(a, b, reason=""):
            return {"chapters": [1], "sourceWindows": {"1": {
                "startQuote": a, "endQuote": b, "revisitReason": reason}}}
        def errors(*episodes):
            return check.check_episode_windows({"episodes": list(episodes)}, {1: "走。走，停下……门响。她回头。"})[0]
        self.assertFalse(errors(window("走。", "走。"), window("走，停下...", "她回头。")))
        self.assertTrue(errors(window("走。", "停下...")))
        self.assertFalse(errors(window("走。走，", "停下..."), window("门响。", "她回头。")))
        self.assertTrue(errors(window("走。", "门响。"), window("停下...", "她回头。", "？")))
        self.assertTrue(errors(window("……", "她回头。")))

    def test_props_only(self):
        data = {"characters": [], "props": [{"name": "信封", "appearance": ""}], "scenes": []}
        self.assertFalse(check.check_bible(data, True))
        self.assertTrue(check.check_bible(data, False))

    def test_shots(self):
        data = json.loads(examples("canvas-storyboard-split", "json")[0])
        self.assertFalse(check.check_shots(data))
        shot = data["shots"][1]
        shot["action"] = "许宁停步。"
        self.assertTrue(check.check_shots(data))
        shot.update(speaker="", dialogue="")
        self.assertFalse(check.check_shots(data))

    def test_reference_examples(self):
        for skill, language, validate in [
            ("canvas-storyboard-split", "json", lambda x: check.check_shots(json.loads(x))),
            ("canvas-video-prompt-seedance25", "text", lambda x: check.check_prompt(x, None)),
        ]:
            drafts = examples(skill, language)
            self.assertTrue(drafts)
            for n, draft in enumerate(drafts, 1):
                with self.subTest(skill=skill, case=n):
                    self.assertFalse(validate(draft))
        look, chibi = map(json.loads, examples("canvas-asset-extraction", "json", "appearance-examples.md"))
        actor = dict(chibi, name="林舒", looks=[look], appearance="黑色齐肩短发，白色立领衬衫")
        self.assertFalse(check.check_bible({"characters": [actor, chibi], "props": [], "scenes": []}, True))

    def test_prompt(self):
        text = examples("canvas-video-prompt-seedance25", "text")[0]
        self.assertFalse(check.check_prompt(text, len(text)))
        self.assertFalse(check.check_prompt(text.replace("6秒｜", "6.5秒｜"), None))
        self.assertTrue(check.check_prompt(text.replace("6秒｜", "5.5秒｜"), None))
        self.assertTrue(check.check_prompt(text.replace("2个镜头", "3个镜头"), None))
        self.assertTrue(check.check_prompt(text.replace("03.00—", "03.10—"), None))
        self.assertTrue(check.check_prompt(text, 50))


if __name__ == "__main__":
    unittest.main()
