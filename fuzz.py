#!/usr/bin/env python3
'''relicmix fuzz: random programs, remixed into every era, must all end in the same state.'''
import random
import sys

import remix as rm

NL = chr(10)
TARGETS = ('cobol', 'algol', 'assembly', 'lisp')
NAMES = ('A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'K', 'N', 'P', 'Q', 'R', 'T', 'X', 'Y', 'Z')


def operand(rng, defined):
    if defined and rng.random() < 0.6:
        return rng.choice(defined)
    return str(rng.randint(0, 20))


def expr(rng, defined, depth=0):
    if depth >= 2 or rng.random() < 0.4:
        return operand(rng, defined)
    op = rng.choice(('+', '-', '*', '%'))
    right = expr(rng, defined, depth + 1)
    if op == '%':
        right = '((' + right + ') * (' + right + ') + 1)'
    return operand(rng, defined) + ' ' + op + ' ' + right


def program(seed, size=12):
    rng = random.Random(seed)
    defined, lines = [], []
    for _ in range(size):
        var = rng.choice(NAMES)
        if var not in defined:
            lines.append('MOVE %s TO %s.' % (rng.randint(0, 9), var))
            defined.append(var)
            continue
        kind = rng.choice(('move', 'add', 'sub', 'assign'))
        others = [d for d in defined if d != var] or defined
        e = expr(rng, others)
        if kind == 'move':
            lines.append('MOVE %s TO %s.' % (e, var))
        elif kind == 'add':
            lines.append('ADD %s TO %s.' % (operand(rng, others), var))
        elif kind == 'sub':
            lines.append('SUBTRACT %s FROM %s.' % (operand(rng, others), var))
        else:
            lines.append('%s %s;' % (rm.lhs(var), e))
    return NL.join(lines) + NL


def check(seed, size=12):
    src = program(seed, size)
    for target in TARGETS:
        try:
            if not rm.verify(src, target):
                return seed, target, 'states differ', src
        except Exception as exc:
            return seed, target, type(exc).__name__ + ': ' + str(exc), src
    return None


def run(count=300, start=0, size=12):
    return [r for r in (check(s, size) for s in range(start, start + count)) if r]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    count = int(argv[0]) if argv else 300
    bad = run(count)
    for seed, target, why, src in bad[:5]:
        print('FAIL seed=%d target=%s: %s' % (seed, target, why))
        print(src)
    print('%d programs x %d eras: %d failures' % (count, len(TARGETS), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
