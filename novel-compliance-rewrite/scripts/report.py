# -*- coding: utf-8 -*-
"""report.py —— 第四步：生成交付用《合规处理报告.md》。

用法：
  python -X utf8 report.py --src 原著.txt --dst 小说-改.txt \
      --lines line_map.tsv --rules rules.tsv --out 合规处理报告.md [--title 剧名]
"""
import argparse
import collections
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')


def read_lines(p):
    with io.open(p, encoding='utf-8-sig') as f:
        return f.read().splitlines()


def load_words(p):
    return [w.strip() for w in read_lines(p)
            if w.strip() and not w.strip().startswith('#')] if p and os.path.exists(p) else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--dst', required=True)
    ap.add_argument('--lines', default='')
    ap.add_argument('--rules', default='')
    ap.add_argument('--out', required=True)
    ap.add_argument('--title', default='本项目')
    ap.add_argument('--chapters', default='all')
    ap.add_argument('--scenes', default='')
    ap.add_argument('--residue', default=os.path.join(DATA, 'residue.default.txt'))
    ap.add_argument('--no-default-rules', action='store_true', help='构建时未加载内置规则')
    ap.add_argument('--indent', action='store_true', help='构建时启用缩进')
    a = ap.parse_args()

    dst = read_lines(a.dst)
    text = '\n'.join(dst)
    chs = [l.strip() for l in dst if re.match(r'^第\d+章', l.strip())]

    n_over = 0
    tags = collections.Counter()
    over_entries = []
    if a.lines and os.path.exists(a.lines):
        for ln in read_lines(a.lines):
            if ln.strip() and not ln.lstrip().startswith('#'):
                p = ln.split('\t')
                if len(p) >= 2 and p[0].strip().isdigit():
                    n_over += 1
                    tag = p[2] if len(p) > 2 else 'L1'
                    tags[tag] += 1
                    over_entries.append((int(p[0].strip()), p[1], tag))

    n_rules = 0
    renames = []
    rule_paths = [] if a.no_default_rules else [os.path.join(DATA, 'rules.default.tsv')]
    if a.rules:
        rule_paths.append(a.rules)
    src_lines = read_lines(a.src) if os.path.exists(a.src) else []
    src_full = list(src_lines)
    # 只统计【改造范围内】的原文，避免把后续章节的词频算进来
    rng = None
    if a.chapters and a.chapters != 'all':
        lo, _, hi = a.chapters.partition('-')
        rng = (int(lo), int(hi or lo))
    idx = [(i, int(m.group(1))) for i, l in enumerate(src_lines)
           if (m := re.match(r'^第(\d+)章', l.strip()))]
    if rng and idx:
        picked = [(i, n) for i, n in idx if rng[0] <= n <= rng[1]]
        if picked:
            s0 = picked[0][0]
            s1 = len(src_lines)
            for i, n in idx:
                if i > picked[-1][0]:
                    s1 = i
                    break
            src_lines = src_lines[s0:s1]
    src_text = '\n'.join(src_lines)
    for rp in rule_paths:
        if not os.path.exists(rp):
            continue
        for ln in read_lines(rp):
            if not ln.strip() or ln.lstrip().startswith('#'):
                continue
            p = ln.split('\t')
            if len(p) >= 3 and p[1]:
                n_rules += 1
                if p[0] != 'Z' and p[1] != p[2] and len(p[1]) >= 2:
                    # 只统计【原文中确实出现过】的规则，避免把通用词频误当替换次数
                    n_src = src_text.count(p[1])
                    if n_src:
                        renames.append((p[1], p[2], n_src, text.count(p[2])))

    resid = collections.Counter()
    for w in load_words(a.residue):
        c = text.count(w)
        if c:
            resid[w] = c

    seen = set()
    uniq = []
    # 同一原词有多条规则时（默认表 + 项目表），只保留成品中真正生效的那条
    best = {}
    for o, n, cs, cd in renames:
        if o not in best or cd > best[o][3]:
            best[o] = (o, n, cs, cd)
    for o, n, cs, cd in sorted(best.values(), key=lambda x: -x[2]):
        if (o, n) in seen:
            continue
        seen.add((o, n))
        uniq.append((o, n, cs, cd))

    n_scene = 0
    if a.scenes and os.path.exists(a.scenes):
        for ln in read_lines(a.scenes):
            if ln.strip() and not ln.lstrip().startswith('#'):
                p = ln.split('\t')
                if len(p) >= 3 and p[0].strip().isdigit() and p[1].strip().isdigit():
                    n_scene += 1

    L = []
    L.append('# 《%s》合规处理报告\n' % a.title)
    L.append('- 原文：`%s`（未改动）' % a.src)
    L.append('- 处理稿：`%s`' % a.dst)
    L.append('- 规模：%d 行、约 %.1f 万字、%d 章\n' % (len(dst), len(text.replace('\n', '')) / 10000, len(chs)))
    L.append('## 一、覆盖范围\n')
    L.append('- 处理章节：%s' % ('第 %s 章' % a.chapters if a.chapters and a.chapters != 'all' else '全书（%d 章）' % len(chs)))
    L.append('- 原文 %d 行（未改动）→ 处理稿 %d 行' % (len(src_full), len(dst)))
    L.append('- 覆盖手段：L1 整行重写 %d 行 / L2 场景改写 %d 段 / L3 词句替换 %d 条 / L0 保护\n' % (n_over, n_scene, n_rules))
    L.append('## 二、三层处理方式与规模\n')
    L.append('| 层级 | 手段 | 规模 | 适用 |')
    L.append('|---|---|---|---|')
    L.append('| L1 | 整行重写（line_map.tsv） | %d 行 | 词表无法安全替换的句子/段落 |' % n_over)
    L.append('| L2 | 场景改写（scene_map.tsv） | %d 段 | 灭门/行刑/吸食等整段违规场景 |' % n_scene)
    L.append('| L3 | 词句替换（rules.tsv） | %d 条规则 | 脏话、违禁品、称谓、恐怖词 |' % n_rules)
    L.append('| L0 | 保护规则（Z 标签恒等映射） | — | 防止「妈的」污染「妈妈」 |\n')
    L.append('## 三、术语更名与替换统计\n')
    L.append('> 「原著出现」= 该词在原著中的次数（含被更长规则覆盖、未实际替换的部分，不等于实际替换量）；「改稿出现」= 替换词在成品中的总次数（含原生用法）。\n')
    L.append('| 原词 | 处理稿 | 原著出现 | 改稿出现 |')
    L.append('|---|---|---|---|')
    for o, n, cs, cd in uniq[:40]:
        L.append('| %s | %s | %d | %d |' % (o, n, cs, cd))
    L.append('')
    L.append('## 四、重点段落前后对照\n')
    L.append('> 取 L1 整行重写前 %d 条（原文行号 → 改后全文）；完整对照见 line_map.tsv 与逐行 diff。\n' % min(20, len(over_entries)))
    for rn, newtext, tag in over_entries[:20]:
        orig = src_full[rn - 1].strip() if 0 < rn <= len(src_full) else '（行号越界，查 check_align）'
        L.append('- **行 %d**（%s）' % (rn, tag))
        L.append('  - 原文：%s' % orig)
        L.append('  - 改后：%s' % newtext.strip())
    L.append('')
    L.append('## 五、整行改写依据与复核\n')
    for tag, count in sorted(tags.items()):
        L.append('- %s：%d 行' % (tag, count))
    L.append('具体改动和平台依据见项目台账。词频与残留统计不能代替语境审核。\n')
    L.append('## 六、数量核对（自动化校验）\n')
    L.append('- 高危残留词扫描：**%s**' % (dict(resid) if resid else '0'))
    L.append('- 章节完整性：%d 章%s' % (len(chs), ('（%s → %s）' % (chs[0], chs[-1])) if chs else ''))
    L.append('- 逐行重写：%d 条（须另跑 check_align.py 确认错位 0）\n' % n_over)
    L.append('## 七、复现命令\n')
    L.append('```')
    def quoted(path):
        return "'" + path.replace("'", "''") + "'"

    build = ['python -X utf8 scripts/build.py', '--src', quoted(a.src), '--dst', quoted(a.dst),
             '--chapters', quoted(a.chapters)]
    for key in ('lines', 'scenes', 'rules', 'residue'):
        value = getattr(a, key)
        if value and (key != 'residue' or value != ap.get_default('residue')):
            build.extend(['--' + key, quoted(value)])
    if a.no_default_rules:
        build.append('--no-default-rules')
    if a.indent:
        build.append('--indent')
    L.append(' '.join(build))
    if a.lines:
        L.append('python -X utf8 scripts/check_align.py --src %s --lines %s' % (quoted(a.src), quoted(a.lines)))
    audit = 'python -X utf8 scripts/audit.py --file %s --expect-chapters %d' % (quoted(a.dst), len(chs))
    if a.residue != ap.get_default('residue'):
        audit += ' --residue ' + quoted(a.residue)
    L.append(audit)
    L.append('```')

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with io.open(a.out, 'w', encoding='utf-8', newline='') as f:
        f.write('\n'.join(L) + '\n')
    print('报告已写入', a.out, len(L), '行')


if __name__ == '__main__':
    main()
