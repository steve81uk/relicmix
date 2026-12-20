#!/usr/bin/env python3
'''relicmix loops: rewrite counting loops between eras (FORTRAN DO, ALGOL FOR, COBOL PERFORM UNTIL, Assembly jumps).'''
import re
import sys

import relicmix as rx
import remix as rm

NL = chr(10)
ID = '[A-Za-z][A-Za-z0-9_-]*'
DO_RE = re.compile('^DO ([0-9]+) +(' + ID + ') *= *(.+?) *, *(.+?)[.]?$')
FOR_RE = re.compile('^FOR (' + ID + ') *:= *(.+?) +STEP +([0-9]+) +UNTIL +(.+?) +DO +(.+?)[;.]?$')
PERF_RE = re.compile('^PERFORM UNTIL (' + ID + ') IS GREATER THAN (.+?)[.]?$')
INT_RE = re.compile('^-?[0-9]+$')
FORMS = {'cobol': 'cobol', 'algol': 'algol', 'assembly': 'assembly', 'lisp': 'fortran', 'fortran': 'fortran'}


def words(text):
    return set(w.upper() for w in re.findall('[A-Za-z][A-Za-z0-9_-]*', text))


def flatten(nodes):
    out = []
    for n in nodes:
        if n['t'] == 'line':
            out.append(n['text'])
        else:
            out.extend(n['head'])
            out.extend(flatten(n['body']))
            out.extend(n['mid'])
            out.extend(n['tail'])
    return out


def safe_end(end, body_nodes):
    if INT_RE.match(end.strip()):
        return True
    return not (words(end) & words(NL.join(flatten(body_nodes))))


def parse(lines):
    nodes, i = [], 0
    while i < len(lines):
        raw = lines[i]
        text = raw.strip()
        m = DO_RE.match(text)
        if m:
            end = re.compile('^' + m.group(1) + ' +CONTINUE[.]?$')
            j = next((k for k in range(i + 1, len(lines)) if end.match(lines[k].strip())), None)
            if j is not None:
                nodes.append({'t': 'loop', 'form': 'fortran', 'v': m.group(2).upper(), 'a': m.group(3), 'e': m.group(4),
                              's': 1, 'label': int(m.group(1)), 'head': [raw], 'mid': [], 'tail': [lines[j]],
                              'body': parse(lines[i + 1:j])})
                i = j + 1
                continue
        m = FOR_RE.match(text)
        if m and int(m.group(3)) > 0:
            nodes.append({'t': 'loop', 'form': 'algol', 'v': m.group(1).upper(), 'a': m.group(2), 'e': m.group(4),
                          's': int(m.group(3)), 'label': None, 'head': [raw], 'mid': [], 'tail': [], 'raw': raw,
                          'body': [{'t': 'line', 'text': m.group(5)}]})
            i += 1
            continue
        m = PERF_RE.match(text.upper())
        if m and nodes and nodes[-1]['t'] == 'line':
            depth, j = 0, None
            for k in range(i, len(lines)):
                u = lines[k].strip().upper().rstrip('.')
                if u.startswith('PERFORM UNTIL '):
                    depth += 1
                elif u == 'END-PERFORM':
                    depth -= 1
                    if depth == 0:
                        j = k
                        break
            v = m.group(1)
            init = rm.parse(nodes[-1]['text'].strip().split(' ', 1)[-1]) if re.match('^[0-9]+ ', nodes[-1]['text'].strip()) else rm.parse(nodes[-1]['text'])
            step = re.match('^ADD ([0-9]+) TO ' + v + '[.]?$', lines[j - 1].strip().upper()) if j is not None and j - 1 > i else None
            inner = parse(lines[i + 1:j - 1]) if step else None
            if init and init[0] == 'set' and init[1].upper() == v and step and int(step.group(1)) > 0 \
                    and safe_end(m.group(2), inner) and not re.match('^[0-9]+ ', nodes[-1]['text'].strip()):
                prev = nodes.pop()
                nodes.append({'t': 'loop', 'form': 'cobol', 'v': v, 'a': init[2], 'e': m.group(2),
                              's': int(step.group(1)), 'label': None, 'head': [prev['text'], raw], 'mid': [lines[j - 1]],
                              'tail': [lines[j]], 'body': inner})
                i = j + 1
                continue
        nodes.append({'t': 'line', 'text': raw})
        i += 1
    return nodes


def writes_var(lines, v):
    for ln in lines:
        text = ln.strip()
        if v not in words(text):
            continue
        p = rm.parse(re.sub('^[0-9]+ +', '', text))
        if p is None and text.upper().startswith('DISPLAY '):
            continue
        if p is None or p[1].upper() == v:
            return True
    return False


def one_line(nodes):
    return len(nodes) == 1 and nodes[0]['t'] == 'line' and not re.match('^[0-9]+ ', nodes[0]['text'].strip())


def body_stmt(node, stmt):
    text = node['body'][0]['text'].strip()
    if stmt:
        text = rm.remix(text, stmt)
    return text if NL not in text else None


def stop_value(n):
    a, e, s = int(n['a']), int(n['e']), n['s']
    return a + s * max(0, -(-(e - a + 1) // s))


def eligible(n, form):
    if form == 'fortran':
        return n['s'] == 1
    if form == 'cobol':
        return safe_end(n['e'], n['body'])
    if form == 'algol':
        return one_line(n['body'])
    if form == 'assembly':
        lits = INT_RE.match(n['a'].strip()) and INT_RE.match(n['e'].strip())
        return bool(lits) and not writes_var(flatten(n['body']), n['v'])
    return False


def emit(nodes, form, stmt, fresh):
    out = []
    for n in nodes:
        if n['t'] == 'line':
            out.extend((rm.remix(n['text'], stmt) if stmt else n['text']).split(NL))
            continue
        v, a, e, s = n['v'], n['a'].strip(), n['e'].strip(), n['s']
        if not eligible(n, form):
            if 'raw' in n:
                out.append(n['raw'])
                continue
            out.extend(n['head'])
            out.extend(emit(n['body'], form, stmt, fresh))
            out.extend(n['mid'])
            out.extend(n['tail'])
            continue
        if form == 'fortran':
            lab = n['label'] or fresh()
            out.append('DO %d %s = %s, %s' % (lab, v, a, e))
            out.extend(emit(n['body'], form, stmt, fresh))
            out.append('%d CONTINUE' % lab)
        elif form == 'algol':
            body = body_stmt(n, stmt)
            if body is None:
                out.extend(n['head'] + emit(n['body'], form, stmt, fresh) + n['mid'] + n['tail'])
                continue
            body = body.rstrip('.;')
            tail = ';' if re.match('^' + ID + ' *:=', body) else '.'
            out.append('FOR %s := %s STEP %d UNTIL %s DO %s%s' % (v, a, s, e, body, tail))
        elif form == 'cobol':
            out.append('MOVE %s TO %s.' % (a, v))
            out.append('PERFORM UNTIL %s IS GREATER THAN %s.' % (v, e))
            out.extend(emit(n['body'], form, stmt, fresh))
            out.append('ADD %d TO %s.' % (s, v))
            out.append('END-PERFORM.')
        else:
            top, bottom = fresh(), fresh()
            out.extend(['LDA %s.' % a, 'STA %s.' % v, '%d LDA %s.' % (top, v), 'SBA %d.' % stop_value(n),
                        'JZ %d.' % bottom])
            out.extend(emit(n['body'], form, stmt, fresh))
            out.extend(['LDA %s.' % v, 'ADA %d.' % s, 'STA %s.' % v, 'JMP %d.' % top, '%d CONTINUE' % bottom])
    return out


def remix_program(src, target):
    lines = src.split(NL)
    used = [int(m.group(1)) for m in (re.match('^ *([0-9]+) ', l) for l in lines) if m]
    counter = [max(used + [0]) // 10 * 10 + 10]

    def fresh():
        counter[0] += 10
        return counter[0]

    stmt = None if target == 'fortran' else target
    return NL.join(emit(parse(lines), FORMS[target], stmt, fresh))


def verify_program(src, target, inputs=None):
    a = rx.Machine(src, inputs, out=lambda s: None)
    a.run()
    b = rx.Machine(remix_program(src, target), inputs, out=lambda s: None)
    b.run()
    return a.env == b.env


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    with open(argv[0], encoding='utf-8') as fh:
        src = fh.read()
    print(remix_program(src, argv[1]))
    if '--verify' in argv:
        print('C VERIFIED: same final state' if verify_program(src, argv[1]) else 'C MISMATCH: states differ')


if __name__ == '__main__':
    main()
