# -*- coding: utf-8 -*-
"""check_align.py —— 闸门A：校验 line_map 行号是否对准原文。

原理：把每条映射的新文本与原文 n-2..n+2 五行做相似度比较，
若最佳匹配不是 n，说明行号偏了（偏 1 行会导致整条映射静默失效）。

用法：
  python -X utf8 check_align.py --src 原著.txt --lines line_map.tsv [--window 3] [--min 0.30]

通过判据：疑似错位 0
"""
import argparse
import difflib
import io
import sys

sys.stdout.reconfigure(encoding='utf-8')


def read_lines(p):
    with io.open(p, encoding='utf-8-sig') as f:
        return f.read().splitlines()


def sim(a, b):
    return difflib.SequenceMatcher(None, a.strip(), b.strip()).ratio()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--lines', required=True)
    ap.add_argument('--window', type=int, default=3)
    ap.add_argument('--min', type=float, default=0.30)
    a = ap.parse_args()

    src = read_lines(a.src)
    ok = bad = low = 0
    seen = {}
    for ln in read_lines(a.lines):
        if not ln.strip() or ln.lstrip().startswith('#'):
            continue
        p = ln.split('\t')
        if len(p) < 2 or not p[0].strip().isdigit():
            continue
        rn = int(p[0].strip())
        new = p[1]
        if rn in seen:
            print('重复行号', rn, '（后者覆盖前者，必须去重）')
        seen[rn] = new
        if not (1 <= rn <= len(src)):
            print('越界', rn)
            bad += 1
            continue
        cur = sim(new, src[rn - 1])
        best_off, best = 0, cur
        for off in range(-a.window, a.window + 1):
            k = rn - 1 + off
            if off == 0 or not (0 <= k < len(src)):
                continue
            s = sim(new, src[k])
            if s > best:
                best, best_off = s, off
        if best_off != 0 and best >= a.min:
            bad += 1
            print('行%d 最佳偏移%+d 当前相似%.2f 最佳相似%.2f | 现: %s | 应为: %s'
                  % (rn, best_off, cur, best, src[rn - 1].strip()[:40], src[rn - 1 + best_off].strip()[:40]))
        else:
            ok += 1
            if cur < 0.15:
                low += 1
                print('低相似(整段重写?) 行%d 相似%.2f | 原: %s' % (rn, cur, src[rn - 1].strip()[:40]))
    print('对齐正确', ok, '疑似错位', bad, '低相似需人工确认', low)
    if bad:
        sys.exit(2)


if __name__ == '__main__':
    main()