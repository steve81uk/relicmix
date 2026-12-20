#!/usr/bin/env python3
'''relicmix fuzz_loops: random nested loops in random eras, remixed into every era, must agree.'''
import random
import sys

import loops
import remix as rm

NL = chr(10)
TARGETS = ('fortran', 'cobol', 'algol', 'assembly', 'lisp')
BODY_VARS = ('A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'N', 'P', 'Q', 'R', 'T', 'X', 'Y', 'Z')
LOOP_VARS = ('I', 'J', 'M')


def operand(rng, scope):
    return rng.choice(scope) if rng.random() < 0.6 else str(rng.randint(0, 9))


def statement(rng, scope):
    var = rng.choice(BODY_VARS)
    kind = rng.choice(('add', 'sub', 'assign', 'move'))
    if kind == 'add':
        return 'ADD %s TO %s.' % (operand(rng, scope), var)
    if kind == 'sub':
        return 'SUBTRACT %s FROM %s.' % (operand(rng, scope), var)
    expr = '%s %s %s' % (operand(rng, scope), rng.choice('+-*'), operand(rng, scope))
    return '%s %s;' % (rm.lhs(var), expr) if kind == 'assign' else 'MOVE %s TO %s.' % (expr, var)


def block(rng, depth, scope, labels):
    out = []
    for _ in range(rng.randint(1, 3)):
        if depth < len(LOOP_VARS) and rng.random() < 0.45:
            out.extend(loop(rng, depth, scope, labels))
        else:
            out.append(statement(rng, scope))
    return out


def loop(rng, depth, scope, labels):
    v = LOOP_VARS[depth]
    a, e, s = rng.randint(0, 3), rng.randint(0, 6), rng.randint(1, 3)
    end = 'K' if rng.random() < 0.15 else str(e)
    inner = scope + [v]
    form = rng.choice(('do', 'cobol', 'for'))
    if form == 'for':
        body = statement(rng, inner).rstrip('.;')
        return ['FOR %s := %d STEP %d UNTIL %s DO %s%s' % (v, a, s, end, body, ';' if ':=' in body else '.')]
    body = block(rng, depth + 1, inner, labels)
    if form == 'do':
        labels[0] += 10
        lab = labels[0]
        return ['DO %d %s = %d, %s' % (lab, v, a, end)] + body + ['%d CONTINUE' % lab]
    return ['MOVE %d TO %s.' % (a, v), 'PERFORM UNTIL %s IS GREATER THAN %s.' % (v, end)] + body + \
        ['ADD %d TO %s.' % (s, v), 'END-PERFORM.']


def program(seed):
    rng = random.Random(seed)
    lines = ['MOVE %d TO %s.' % (rng.randint(0, 9), v) for v in BODY_VARS]
    lines.append('MOVE %d TO K.' % rng.randint(0, 5))
    lines.extend(block(rng, 0, list(BODY_VARS), [100]))
    return NL.join(lines) + NL


def check(seed):
    src = program(seed)
    for target in TARGETS:
        try:
            if not loops.verify_program(src, target):
                return seed, target, 'states differ', src
        except Exception as exc:
            return seed, target, type(exc).__name__ + ': ' + str(exc), src
    return None


def run(count=200, start=0):
    return [r for r in (check(s) for s in range(start, start + count)) if r]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    count = int(argv[0]) if argv else 200
    bad = run(count)
    for seed, target, why, src in bad[:3]:
        print('FAIL seed=%d target=%s: %s' % (seed, target, why))
        print(src)
    print('%d loop programs x %d eras: %d failures' % (count, len(TARGETS), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
