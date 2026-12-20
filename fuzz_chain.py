#!/usr/bin/env python3
'''relicmix fuzz_chain: random programs hop through random chains of eras; every hop must behave the same.'''
import random
import sys

import chain
import fuzz
import fuzz_loops


def path_for(seed):
    rng = random.Random(seed * 7919 + 13)
    return tuple(rng.choice(chain.TARGETS) for _ in range(rng.randint(3, 7)))


def program(seed):
    return fuzz_loops.program(seed) if seed % 2 else fuzz.program(seed, 14)


def check(seed):
    src, path = program(seed), path_for(seed)
    try:
        for i, (target, text, ok) in enumerate(chain.round_trip(src, path)):
            if not ok:
                return seed, path, 'hop %d (%s) changed behaviour' % (i + 1, target), src
    except Exception as exc:
        return seed, path, type(exc).__name__ + ': ' + str(exc), src
    return None


def run(count=200, start=0):
    return [r for r in (check(s) for s in range(start, start + count)) if r]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    count = int(argv[0]) if argv else 200
    bad = run(count)
    for seed, path, why, src in bad[:3]:
        print('FAIL seed=%d path=%s: %s' % (seed, ','.join(path), why))
        print(src)
    print('%d chained programs: %d failures' % (count, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
