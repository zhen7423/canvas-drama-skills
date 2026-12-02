# -*- coding: utf-8 -*-
"""build.py —— 三层合规改写引擎（L1 整行 > L2 场景 > L3 词句，L0 保护在 L3 内最优先）

用法：
  python -X utf8 build.py --src 原著.txt --dst 小说-改.txt --chapters 1-83 \
      [--rules rules.tsv] [--lines line_map.tsv] [--scenes scene_map.tsv] \
      [--residue residue.txt] [--no-default-rules] [--indent]

设计要点（踩坑固化）：
  * 单循环查表，不用 j/k 双指针 —— 杜绝"被覆盖行二次处理"与段落重复；
  * line_map 行号 = 原文物理行号（1 基），偏 1 行整条静默失效 → 必须跑 check_align.py；
  * 同一行号两条映射后者覆盖前者 → 输出「重复行号」自检；
  * 词表按首字符索引 + 长度降序互斥最长匹配 → 长句/保护词先命中，避免子串污染。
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


def read_lines(path):
    with io.open(path, encoding='utf-8-sig') as f:
        return f.read().splitlines()


def parse_chapters(spec):
    if not spec or spec == 'all':
        return None
    lo, _, hi = spec.partition('-')
    return int(lo), int(hi or lo)


def chapter_bounds(lines, spec):
    """返回 (start, end) 的 0 基半开区间；无章节标记时退化为全文。"""
    rng = parse_chapters(spec)
    idx = []
    for i, l in enumerate(lines):
        m = re.match(r'^第(\d+)章', l.strip())
        if m:
            idx.append((i, int(m.group(1))))
    if not idx:
        return 0, len(lines), 0
    if rng is None:
        return 0, len(lines), len(idx)
    lo, hi = rng
    picked = [(i, n) for i, n in idx if lo <= n <= hi]
    if not picked:
        raise SystemExit('未找到指定章节范围：%s' % spec)
    first_i = picked[0][0]
    last_i = picked[-1][0]
    end = len(lines)
    for i, n in idx:
        if i > last_i:
            end = i
            break
    return first_i, end, len(picked)


def load_rules(paths):
    rules = []
    for p in paths:
        if not p or not os.path.exists(p):
            continue
        for ln in read_lines(p):
            if not ln.strip() or ln.lstrip().startswith('#'):
                continue
            parts = ln.split('\t')
            if len(parts) >= 3 and parts[1]:
                rules.append((parts[0], parts[1], parts[2]))
    by_first = collections.defaultdict(list)
    for tag, pat, rep in rules:
        by_first[pat[0]].append((tag, pat, rep))
    for k in by_first:
        # 长度降序；Z 保护规则同长时优先
        by_first[k].sort(key=lambda x: (-len(x[1]), 0 if x[0] == 'Z' else 1))
    return rules, by_first


def make_apply(by_first):
    def apply(s):
        out, hits, i = [], set(), 0
        n = len(s)
        while i < n:
            for tag, pat, rep in by_first.get(s[i], ()):
                if s.startswith(pat, i):
                    out.append(rep)
                    hits.add(tag)
                    i += len(pat)
                    break
            else:
                out.append(s[i])
                i += 1
        return ''.join(out), hits
    return apply


def load_line_map(path):
    over, dups = {}, []
    if not path or not os.path.exists(path):
        return over, dups
    for ln in read_lines(path):
        if not ln.strip() or ln.lstrip().startswith('#'):
            continue
        p = ln.split('\t')
        if len(p) < 2 or not p[0].strip().isdigit():
            continue
        rn = int(p[0].strip())
        if rn in over:
            dups.append(rn)
        over[rn] = (p[1], p[2] if len(p) > 2 else 'L1')
    return over, dups


def load_scene_map(path):
    scenes = {}
    if not path or not os.path.exists(path):
        return scenes
    for ln in read_lines(path):
        if not ln.strip() or ln.lstrip().startswith('#'):
            continue
        p = ln.split('\t')
        if len(p) < 3 or not p[0].strip().isdigit():
            continue
        a, b = int(p[0]), int(p[1])
        scenes[(a, b)] = (p[2].split('\\n'), p[3] if len(p) > 3 else 'L2')
    return scenes


def load_words(path):
    words = []
    if path and os.path.exists(path):
        for ln in read_lines(path):
            w = ln.strip()
            if w and not w.startswith('#'):
                words.append(w)
    return words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--dst', required=True)
    ap.add_argument('--dst2', default='')
    ap.add_argument('--chapters', default='all')
    ap.add_argument('--rules', default='')
    ap.add_argument('--lines', default='')
    ap.add_argument('--scenes', default='')
    ap.add_argument('--residue', default=os.path.join(DATA, 'residue.default.txt'))
    ap.add_argument('--no-default-rules', action='store_true')
    ap.add_argument('--indent', action='store_true', help='整行重写自动补两个全角空格缩进')
    a = ap.parse_args()

    lines = read_lines(a.src)
    start, end, nch = chapter_bounds(lines, a.chapters)

    rule_paths = []
    if not a.no_default_rules:
        rule_paths.append(os.path.join(DATA, 'rules.default.tsv'))
    if a.rules:
        rule_paths.append(a.rules)
    rules, by_first = load_rules(rule_paths)
    apply = make_apply(by_first)

    over, dups = load_line_map(a.lines)
    scenes = load_scene_map(a.scenes)
    resid_words = load_words(a.residue)

    # 场景展开为逐行覆盖（多出的行用空串占位，被吞掉的原文行跳过）
    covered = set()
    scene_over = {}
    for (lo, hi), (texts, tag) in sorted(scenes.items()):
        for k, rn in enumerate(range(lo, hi + 1)):
            covered.add(rn)
            scene_over[rn] = (texts[k] if k < len(texts) else '', tag)

    stat = collections.Counter()
    changed = 0
    out_lines = []
    for j in range(start, end):
        rn = j + 1
        if rn in over:                      # L1 最高优先
            txt, tag = over[rn]
            out_lines.append(('\u3000\u3000' + txt.strip()) if a.indent else txt)
            stat[tag] += 1
            changed += 1
            continue
        if rn in scene_over:                # L2
            txt, tag = scene_over[rn]
            if txt:
                out_lines.append(('\u3000\u3000' + txt.strip()) if a.indent else txt)
                stat[tag] += 1
                changed += 1
            continue
        new, hits = apply(lines[j])         # L3
        for t in hits:
            stat[t] += 1
        if new != lines[j]:
            changed += 1
        out_lines.append(new)

    resid = collections.Counter()
    resid_lines = []
    for i, t in enumerate(out_lines):
        for w in resid_words:
            if w in t:
                resid[w] += t.count(w)
                resid_lines.append((i + 1, t.strip()[:80]))

    body = '\n'.join(out_lines) + '\n'
    for d in filter(None, (a.dst, a.dst2)):
        os.makedirs(os.path.dirname(os.path.abspath(d)), exist_ok=True)
        with io.open(d, 'w', encoding='utf-8', newline='') as f:
            f.write(body)

    print('行数', len(out_lines), '章节数', nch,
          '整行重写', len(over), '场景段', len(scenes),
          '词表命中', sum(stat.values()), '改动行', changed)
    print('残留', dict(resid))
    print('重复行号', sorted(set(dups)))
    for rn, txt in resid_lines[:40]:
        print('RESID-LINE', rn, txt)
    if resid or dups:
        sys.exit(2)


if __name__ == '__main__':
    main()