# -*- coding: utf-8 -*-
"""scan.py —— 第一步：扫描定位（只读，不改原文）。

产出：
  <out>/scan_chapters.txt   逐章敏感标记计数
  <out>/scan_lines.txt      高危词命中行（原文物理行号 + 内容），供建 line_map 用
  stdout                    总览统计

用法：
  python -X utf8 scan.py --src 原著.txt --chapters 1-83 --out ~work \
      [--words 自定义词表.txt] [--top 40]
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
    ws = []
    if p and os.path.exists(p):
        for ln in read_lines(p):
            w = ln.strip()
            if w and not w.startswith('#'):
                ws.append(w)
    return ws


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--chapters', default='all')
    ap.add_argument('--out', required=True)
    ap.add_argument('--words', default='')
    ap.add_argument('--top', type=int, default=40)
    a = ap.parse_args()

    lines = read_lines(a.src)
    idx = [(i, int(m.group(1))) for i, l in enumerate(lines)
           if (m := re.match(r'^第(\d+)章', l.strip()))]
    if a.chapters != 'all' and idx:
        lo, _, hi = a.chapters.partition('-')
        lo, hi = int(lo), int(hi or lo)
        picked = [(i, n) for i, n in idx if lo <= n <= hi]
        start = picked[0][0]
        end = len(lines)
        for i, n in idx:
            if i > picked[-1][0]:
                end = i
                break
    else:
        start, end = 0, len(lines)

    words = load_words(a.words) if a.words else (
        load_words(os.path.join(DATA, 'residue.default.txt')) +
        load_words(os.path.join(DATA, 'watch.default.txt')))
    words = sorted(set(words), key=lambda w: -len(w))

    total = collections.Counter()
    per_ch = collections.OrderedDict()
    hits = []
    cur = '(卷首)'
    bounds = {i: n for i, n in idx}
    for j in range(start, end):
        if j in bounds:
            cur = '第%d章' % bounds[j]
            per_ch.setdefault(cur, collections.Counter())
        t = lines[j]
        found = []
        for w in words:
            c = t.count(w)
            if c:
                total[w] += c
                per_ch.setdefault(cur, collections.Counter())[w] += c
                found.append('%s%d' % (w, c))
        if found:
            hits.append('%d\t%s\t%s\t%s' % (j + 1, cur, ' '.join(found), t.strip()))

    os.makedirs(a.out, exist_ok=True)
    with io.open(os.path.join(a.out, 'scan_chapters.txt'), 'w', encoding='utf-8', newline='') as f:
        for ch, cnt in per_ch.items():
            if cnt:
                f.write('[%s] %s\n' % (ch, ' '.join('%s%d' % (w, c) for w, c in cnt.most_common())))
    with io.open(os.path.join(a.out, 'scan_lines.txt'), 'w', encoding='utf-8', newline='') as f:
        f.write('\n'.join(hits) + '\n')

    chars = sum(len(l) for l in lines[start:end])
    print('范围行数', end - start, '字数', chars, '章节数', len(per_ch))
    print('命中行', len(hits))
    print('TOP%d:' % a.top, ' '.join('%s%d' % (w, c) for w, c in total.most_common(a.top)))
    print('明细 →', os.path.join(a.out, 'scan_lines.txt'))


if __name__ == '__main__':
    main()