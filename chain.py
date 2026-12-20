#!/usr/bin/env python3
'''relicmix chain: hop one program through many eras and prove every hop still behaves the same.'''
import re
import sys

import loops
import relicmix as rx
import remix as rm

NL = chr(10)
ID = '[A-Za-z][A-Za-z0-9_-]*'
DEFAULT_PATH = ('cobol', 'lisp', 'algol', 'assembly', 'cobol')
TARGETS = ('fortran', 'cobol', 'algol', 'assembly', 'lisp')


def lift_asm_loops(lines):
    out, i = [], 0
    while i < len(lines):
        head = lines[i:i + 5]
        m = None
        if len(head) == 5:
            m = [re.match(p, h.strip()) for p, h in zip(
                ['^LDA (.+)[.]$', '^STA (' + ID + ')[.]$', '^([0-9]+) LDA (' + ID + ')[.]$', '^SBA (-?[0-9]+)[.]$',
                 '^JZ ([0-9]+)[.]$'], head)]
        if m and all(m) and m[1].group(1) == m[2].group(2):
            top, bottom, v = m[2].group(1), m[4].group(1), m[1].group(1)
            end = re.compile('^' + bottom + ' CONTINUE[.]?$')
            k = next((j for j in range(i + 5, len(lines)) if end.match(lines[j].strip())), None)
            tail = [t.strip() for t in lines[k - 4:k]] if k is not None else []
            if k is not None and len(tail) == 4 and tail[0] == 'LDA %s.' % v and tail[2] == 'STA %s.' % v \
                    and re.match('^ADA [0-9]+[.]$', tail[1]) and tail[3] == 'JMP %s.' % top:
                step = int(re.match('^ADA ([0-9]+)[.]$', tail[1]).group(1))
                last = int(m[3].group(1)) - 1
                body = lift_asm_loops(lines[i + 5:k - 4])
                if step == 1:
                    out.append('DO %s %s = %s, %d' % (top, v, m[0].group(1), last))
                    out.extend(body)
                    out.append('%s CONTINUE' % top)
                else:
                    out.append('MOVE %s TO %s.' % (m[0].group(1), v))
                    out.append('PERFORM UNTIL %s IS GREATER THAN %d.' % (v, last))
                    out.extend(body)
                    out.append('ADD %d TO %s.' % (step, v))
                    out.append('END-PERFORM.')
                i = k + 1
                continue
        out.append(lines[i])
        i += 1
    return out


def wrap(x):
    if re.match('^-?[A-Za-z0-9_-]+$', x):
        return x
    depth = 0
    for pos, ch in enumerate(x):
        depth += (ch == '(') - (ch == ')')
        if depth == 0 and pos < len(x) - 1:
            return '(%s)' % x
    return x if x.startswith('(') else '(%s)' % x


def lift_asm_statements(lines):
    out, i = [], 0
    while i < len(lines):
        m = re.match('^(?:([0-9]+) +)?LDA (.+)[.]$', lines[i].strip())
        if m:
            terms, j = [wrap(m.group(2))], i + 1
            while j < len(lines):
                t = re.match('^(ADA|SBA) (.+)[.]$', lines[j].strip())
                if not t:
                    break
                terms.append('%s %s' % ('+' if t.group(1) == 'ADA' else '-', wrap(t.group(2))))
                j += 1
            s = re.match('^STA (' + ID + ')[.]$', lines[j].strip()) if j < len(lines) else None
            if s:
                expr = m.group(2) if len(terms) == 1 else ' '.join(terms)
                out.append('%s%s %s;' % (m.group(1) + ' ' if m.group(1) else '', rm.lhs(s.group(1)), expr))
                i = j + 1
                continue
        out.append(lines[i])
        i += 1
    return out


def read(tokens):
    t = tokens.pop(0)
    if t != '(':
        return t
    items = []
    while tokens[0] != ')':
        items.append(read(tokens))
    tokens.pop(0)
    return items


def infix(x):
    if isinstance(x, list):
        if len(x) != 3:
            raise ValueError('cannot lift')
        op = {'mod': '%'}.get(x[0].lower(), x[0])
        return '(%s %s %s)' % (infix(x[1]), op, infix(x[2]))
    return x if re.match('^-?[0-9]+$', x) else x.upper()


def lift_lisp(lines):
    out = []
    for ln in lines:
        m = re.match('^[(]set (' + ID + ') (.+)[)]$', ln.strip(), re.I)
        if m:
            try:
                out.append('%s %s;' % (rm.lhs(m.group(1).upper()), infix(read(re.findall('[(]|[)]|[^\\s()]+', m.group(2))))))
                continue
            except (ValueError, IndexError):
                pass
        out.append(ln)
    return out


def lift(src):
    lines = src.split(NL)
    return NL.join(lift_lisp(lift_asm_statements(lift_asm_loops(lines))))


def run(src, inputs=None):
    out = []
    m = rx.Machine(src, inputs, out=out.append)
    m.run()
    return m.env, out


def hop(src, target):
    return loops.remix_program(lift(src), target)


def round_trip(src, path=DEFAULT_PATH, inputs=None):
    base = run(src, inputs)
    hops, cur = [], src
    for target in path:
        cur = hop(cur, target)
        hops.append((target, cur, run(cur, inputs) == base))
    return hops


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    with open(argv[0], encoding='utf-8') as fh:
        src = fh.read()
    path = tuple(argv[argv.index('--path') + 1].split(',')) if '--path' in argv else DEFAULT_PATH
    hops = round_trip(src, path)
    for target, text, ok in hops:
        print('C --- %s: %s ---' % (target.upper(), 'same behaviour' if ok else 'BEHAVIOUR CHANGED'))
        print(text)
    return 0 if all(ok for _, _, ok in hops) else 1


if __name__ == '__main__':
    sys.exit(main())
