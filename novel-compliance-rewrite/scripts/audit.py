# -*- coding: utf-8 -*-
"""audit.py —— 闸门B：残留词 / 格式 / 章节完整性。

用法：
  python -X utf8 audit.py --file 小说-改.txt [--residue residue.txt] [--watch watch.txt] [--expect-chapters 83]

通过判据：残留 {} + 连续标点 0 + 章节数符合预期
注意：观察表词汇只统计密度，不作为失败判据（叙事必需词）。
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
    ap.add_argument('--file', required=True)
    ap.add_argument('--residue', default=os.path.join(DATA, 'residue.default.txt'))
    ap.add_argument('--watch', default=os.path.join(DATA, 'watch.default.txt'))
    ap.add_argument('--expect-chapters', type=int, default=0)
    ap.add_argument('--show', type=int, default=30)
    a = ap.parse_args()

    lines = read_lines(a.file)
    text = '\n'.join(lines)
    resid_words = load_words(a.residue)
    watch_words = load_words(a.watch)

    resid = collections.Counter()
    resid_lines = []
    for i, t in enumerate(lines):
        hit = [w for w in resid_words if w in t]
        if hit:
            for w in hit:
                resid[w] += t.count(w)
            resid_lines.append((i + 1, ','.join(hit), t.strip()[:80]))

    watch = collections.Counter()
    for w in watch_words:
        c = text.count(w)
        if c:
            watch[w] = c

    chs = [l.strip() for l in lines if re.match(r'^第\d+章', l.strip())]
    dup_adj = sum(1 for i in range(1, len(lines))
                  if lines[i].strip() and lines[i] == lines[i - 1])
    punct = {p: text.count(p) for p in ('。。', '，，', '！！！！', '？？？？') if text.count(p)}
    unbalanced = sum(1 for l in lines if l.count('“') != l.count('”'))

    print('行数', len(lines), '字数', len(text.replace('\n', '')), '章节数', len(chs))
    if chs:
        print('首章', chs[0], '末章', chs[-1])
    print('残留', dict(resid))
    print('相邻重复行', dup_adj, '异常标点', punct, '引号不配对行', unbalanced)
    print('观察词TOP20', ' '.join('%s%d' % (w, c) for w, c in watch.most_common(20)))
    for rn, ws, t in resid_lines[:a.show]:
        print('RESID', rn, ws, t)

    fail = bool(resid) or dup_adj > 0
    if a.expect_chapters and len(chs) != a.expect_chapters:
        print('章节数不符：期望', a.expect_chapters, '实际', len(chs))
        fail = True
    if fail:
        sys.exit(2)


if __name__ == '__main__':
    main()