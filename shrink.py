#!/usr/bin/env python3
'''relicmix shrink: cut a failing program down to the smallest one that still fails.'''
import re
import sys

import relicmix as rx
import remix as rm

NL = chr(10)


def runs(src):
    try:
        rx.Machine(src, None, out=lambda s: None).run()
        return True
    except Exception:
        return False


def disagrees(src, target):
    return runs(src) and not rm.verify(src, target)


def ddmin(lines, fails):
    n = 2
    while len(lines) >= 2:
        size = max(1, len(lines) // n)
        chunks = [lines[i:i + size] for i in range(0, len(lines), size)]
        for i in range(len(chunks)):
            rest = [ln for j, c in enumerate(chunks) if j != i for ln in c]
            if rest and fails(NL.join(rest) + NL):
                lines, n = rest, max(n - 1, 2)
                break
        else:
            if n >= len(lines):
                break
            n = min(len(lines), n * 2)
    return lines


def simplify(lines, fails):
    changed = True
    while changed:
        changed = False
        for i, ln in enumerate(lines):
            for m in re.finditer('[0-9]+', ln):
                for small in ('0', '1'):
                    if m.group() in ('0', small):
                        continue
                    trial = lines[:i] + [ln[:m.start()] + small + ln[m.end():]] + lines[i + 1:]
                    if fails(NL.join(trial) + NL):
                        lines, changed = trial, True
                        break
                if changed:
                    break
            if changed:
                break
    return lines


def shrink(src, target):
    def fails(text):
        return disagrees(text, target)

    if not fails(src):
        raise ValueError('program does not fail for ' + target)
    lines = [ln for ln in src.split(NL) if ln.strip()]
    return NL.join(simplify(ddmin(lines, fails), fails)) + NL


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    with open(argv[0], encoding='utf-8') as fh:
        src = fh.read()
    print(shrink(src, argv[1]), end='')


if __name__ == '__main__':
    main()
