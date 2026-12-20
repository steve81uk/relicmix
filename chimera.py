#!/usr/bin/env python3
'''relicmix chimera: rewrite a program into a random patchwork of eras that still behaves the same.'''
import random
import re
import sys

import loops
import relicmix as rx
import remix as rm

NL = chr(10)
TARGETS = ('fortran', 'cobol', 'algol', 'assembly', 'lisp')
STATEMENT_ERAS = ('cobol', 'algol', 'assembly', 'lisp')


class RandomPolicy:
    '''Seeded random choices: which era rewrites a line, which target a loop tries.'''

    def __init__(self, rng, rate):
        self.rng = rng
        self.rate = rate

    def line_era(self):
        return self.rng.choice(STATEMENT_ERAS) if self.rng.random() < self.rate else None

    def loop_target(self):
        target = self.rng.choice(TARGETS)
        return target, self.rng.random() < self.rate


def rewrite_line(text, era):
    try:
        return rm.remix(text, era).split(NL)
    except ValueError:
        return [text]


def pick_statement(text, rng):
    return rewrite_line(text, rng.choice(STATEMENT_ERAS))


def patch(nodes, rng, rate, fresh, policy=None):
    policy = policy or RandomPolicy(rng, rate)
    out = []
    for n in nodes:
        if n['t'] == 'line':
            era = policy.line_era()
            out.extend([n['text']] if era is None else rewrite_line(n['text'], era))
            continue
        target, pick = policy.loop_target()
        if pick and loops.eligible(n, loops.FORMS[target]):
            stmt = None if target == 'fortran' else target
            try:
                out.extend(loops.emit([n], loops.FORMS[target], stmt, fresh))
                continue
            except ValueError:
                pass
        if 'raw' in n:
            out.append(n['raw'])
            continue
        out.extend(n['head'])
        out.extend(patch(n['body'], rng, rate, fresh, policy))
        out.extend(n['mid'])
        out.extend(n['tail'])
    return out


def chimera(src, seed=0, rate=0.6):
    rng = random.Random(seed)
    lines = src.split(NL)
    used = [int(m.group(1)) for m in (re.match('^ *([0-9]+) ', l) for l in lines) if m]
    counter = [max(used + [0]) // 10 * 10 + 10]

    def fresh():
        counter[0] += 10
        return counter[0]

    return NL.join(patch(loops.parse(lines), rng, rate, fresh))


def run(src, inputs=None):
    out = []
    m = rx.Machine(src, inputs, out=out.append)
    m.run()
    return m.env, out, m.eras


def verify(src, seed=0, rate=0.6, inputs=None):
    a, b = run(src, inputs), run(chimera(src, seed, rate), inputs)
    return a[0] == b[0] and a[1] == b[1]


def era_mix(src, seed=0, rate=0.6):
    return dict(run(chimera(src, seed, rate))[2])


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    with open(argv[0], encoding='utf-8') as fh:
        src = fh.read()
    seed = int(argv[argv.index('--seed') + 1]) if '--seed' in argv else 0
    rate = float(argv[argv.index('--rate') + 1]) if '--rate' in argv else 0.6
    text = chimera(src, seed, rate)
    print(text)
    print('C --- %s ---' % ('same behaviour' if verify(src, seed, rate) else 'BEHAVIOUR CHANGED'))
    for era, n in sorted(era_mix(src, seed, rate).items(), key=lambda kv: -kv[1]):
        print('C %-14s %d' % (era, n))


if __name__ == '__main__':
    main()
