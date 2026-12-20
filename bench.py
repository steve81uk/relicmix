#!/usr/bin/env python3
'''relicmix bench: how fast is the interpreter, and what does each era cost in executed statements?'''
import csv
import sys
import time

import chimera
import loops
import relicmix as rx

NL = chr(10)
TARGETS = ('fortran', 'cobol', 'algol', 'assembly', 'lisp')
PROGRAMS = (
    ('sums', 'sums.rmx', None),
    ('euclid', 'euclid.rmx', None),
    ('loops_demo', 'loops_demo.rmx', None),
    ('sieve', 'sieve.rmx', None),
    ('babylon', 'babylon.rmx', None),
    ('collatz', 'collatz.rmx', None),
    ('zelda', 'zelda1957.rmx', 'S,D,D,D,D,W,A,A,W,W,D'),
    ('snake', 'snake1958.rmx', 'D,D,D,D,S,S,A,A,A,A,A,W,W,W'),
    ('oxo', 'oxo1952.rmx', '1,2,4,9'),
)


def measure(src, keys, repeats=5):
    best, count = None, 0
    for _ in range(repeats):
        machine = rx.Machine(src, keys.split(',') if keys else None, out=lambda s: None)
        start = time.perf_counter()
        machine.run()
        spent = time.perf_counter() - start
        best = spent if best is None else min(best, spent)
        count = sum(machine.eras.values())
    return count, best


def table(repeats=5):
    rows = []
    for name, path, keys in PROGRAMS:
        with open(path, encoding='utf-8') as fh:
            src = fh.read()
        base_n, base_t = measure(src, keys, repeats)
        row = {'program': name, 'statements': base_n, 'ms': round(base_t * 1000, 2),
               'stmts_per_sec': int(base_n / base_t) if base_t else 0}
        for target in TARGETS:
            try:
                n, _ = measure(loops.remix_program(src, target), keys, 1)
                row[target] = round(n / base_n, 2)
            except (ValueError, RuntimeError, KeyError):
                row[target] = ''
        n, _ = measure(chimera.chimera(src, 1, 0.9), keys, 1)
        row['chimera'] = round(n / base_n, 2)
        rows.append(row)
    return rows


def main(argv=None):
    rows = table()
    cols = ['program', 'statements', 'ms', 'stmts_per_sec'] + list(TARGETS) + ['chimera']
    with open('bench.csv', 'w', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=cols)
        writer.writeheader()
        writer.writerows(rows)
    print(' '.join('%-12s' % c for c in cols))
    for r in rows:
        print(' '.join('%-12s' % (r[c] if r[c] != '' else 'n/a') for c in cols))


if __name__ == '__main__':
    main()
