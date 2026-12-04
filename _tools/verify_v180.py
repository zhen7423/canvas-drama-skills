# -*- coding: utf-8 -*-
"""v1.8.0 批次一致性自检：链接存在性 / 版本号对齐 / 增补红线落点 / examples残留。只读，不改文件。"""
import re
import sys
from pathlib import Path

ROOT = Path(r"D:\Workspace\AI漫剧\SKILL\canvas-drama-skills")
errors = []
notes = []

SKILLS = {
    "canvas-episode-planning": "1.7.0",
    "canvas-asset-extraction": "1.7.0",
    "canvas-storyboard-split": "1.8.0",
    "canvas-video-prompt-seedance25": "1.8.0",
    "canvas-cover-prompt": "1.1.0",
}

# 1) frontmatter version 与预期一致
for skill, ver in SKILLS.items():
    p = ROOT / skill / "SKILL.md"
    text = p.read_text(encoding="utf-8")
    m = re.search(r'version:\s*"([^"]+)"', text)
    if not m:
        errors.append(f"{skill}: frontmatter 无 version")
    elif m.group(1) != ver:
        errors.append(f"{skill}: version={m.group(1)} 预期 {ver}")
    # 版本日志含该版本条目
    if f"**{ver}（" not in text and f"**{ver}(" not in text:
        errors.append(f"{skill}: 版本日志缺 {ver} 条目")

# 2) SKILL.md 内相对链接全部存在（references/ 等）
link_re = re.compile(r"\]\(([^)#\s]+\.md)\)")
for skill in list(SKILLS) + ["novel-compliance-rewrite"]:
    base = ROOT / skill
    for md in base.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        for target in link_re.findall(text):
            if target.startswith(("http://", "https://")):
                continue
            resolved = (md.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"断链: {md.relative_to(ROOT)} -> {target}")

# 3) 根 README 链接存在性（跳过已知不存在的 packages/ 历史说明——已改为无链接文字）
readme = (ROOT / "README.md").read_text(encoding="utf-8")
for target in link_re.findall(readme):
    if target.startswith(("http://", "https://")):
        continue
    if not (ROOT / target).exists():
        errors.append(f"README 断链: {target}")

# 4) examples 残留引用（允许出现在"已删除"说明里，不允许作为活链接）
for md in ROOT.rglob("*.md"):
    text = md.read_text(encoding="utf-8")
    for m in re.finditer(r"\]\(([^)]*case-wuxian-fuhuo[^)]*)\)", text):
        errors.append(f"examples 活链接残留: {md.relative_to(ROOT)} -> {m.group(1)}")

# 5) 增补红线关键落点抽查
checks = [
    ("novel-compliance-rewrite/references/redline-catalog.md", ["2.6", "2.7", "8.3", "8.4", "儿童萌宝工具人", "虐待动物"]),
    ("novel-compliance-rewrite/scripts/data/watch.default.txt", ["买通法官", "人肉", "萌宝", "出千", "虐猫"]),
    ("novel-compliance-rewrite/references/rewrite-playbook.md", ["筹码置换", "军警形象改写"]),
    ("novel-compliance-rewrite/templates/ledger.template.md", ["价值落点"]),
    ("novel-compliance-rewrite/references/pitfalls-and-validation.md", ["保护性反例", "修复回退判定", "停手条件"]),
    ("canvas-episode-planning/references/platform-compliance.md", ["恶行受惩节奏闸", "价值落点自检", "热词堆砌"]),
    ("canvas-episode-planning/references/episode-craft.md", ["十五、网文改编五步流水线", "十六、情绪契约与单元链", "十七、断章时机公式", "十八、免费广告分账"]),
    ("canvas-episode-planning/references/genre-playbook.md", ["A轨", "B轨", "圈层跃升", "情绪契约速查"]),
    ("canvas-episode-planning/references/first-episode.md", ["六、前三集骨架", "七、极速进场五步拍点", "行动坚持型"]),
    ("canvas-storyboard-split/references/dialogue-rhythm.md", ["八、台词质量诊断", "九、心声独白白名单", "十、括号套话禁令", "具体的账"]),
    ("canvas-storyboard-split/references/platform-compliance.md", ["军警公职形象", "隐私与人肉搜索", "儿童工具人", "恶行受惩节奏"]),
    ("canvas-video-prompt-seedance25/references/platform-compliance.md", ["军警公职形象", "隐私与人肉搜索", "儿童工具人", "节奏与落点不放大"]),
    ("canvas-asset-extraction/SKILL.md", ["增补红线（外观与设定层执行）", "军警公职群体丑化造型", "真实个人信息字样"]),
    ("canvas-storyboard-split/SKILL.md", ["增补红线（专项治理口径）", "节奏与落点不放大"]),
    ("canvas-video-prompt-seedance25/SKILL.md", ["增补红线（专项治理口径）", "节奏与落点不放大"]),
    ("canvas-episode-planning/SKILL.md", ["增补红线", "恶行受惩节奏闸", "价值落点", "热词堆砌"]),
]
for rel, keys in checks:
    p = ROOT / rel
    if not p.exists():
        errors.append(f"缺文件: {rel}")
        continue
    text = p.read_text(encoding="utf-8")
    for k in keys:
        if k not in text:
            errors.append(f"落点缺失: {rel} 未含「{k}」")

# 6) watch.default.txt 行数与分组完整性（原178行+新增5组）
watch = (ROOT / "novel-compliance-rewrite/scripts/data/watch.default.txt").read_text(encoding="utf-8")
wl = [l for l in watch.splitlines() if l.strip()]
notes.append(f"watch.default.txt 非空行数: {len(wl)}")

# 7) 预检脚本可运行（--help）
import subprocess
py = r"C:\Users\Zzhen\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
r = subprocess.run([py, "-X", "utf8", str(ROOT / "_tools/check_canvas_skill_output.py"), "--help"],
                   capture_output=True, text=True, encoding="utf-8")
if r.returncode != 0:
    errors.append(f"预检脚本 --help 失败: {r.stderr[:300]}")
else:
    notes.append("预检脚本 --help 正常")

print("=== NOTES ===")
for n in notes:
    print(n)
print("=== ERRORS ===" if errors else "=== ALL PASS ===")
for e in errors:
    print(e)
sys.exit(1 if errors else 0)