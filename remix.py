#!/usr/bin/env python3
'''relicmix remix: rewrite arithmetic statements into another era, then prove they still agree.'''
import ast
import re
import sys

import relicmix as rx

NL = chr(10)
OPS = {ast.Add: '+', ast.Sub: '-', ast.Mult: '*', ast.Mod: 'mod'}


def to_sexpr(node):
    if isinstance(node, ast.Expression):
        return to_sexpr(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return str(node.value)
    if isinstance(node, ast.Name):
        return node.id.lower()
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return '(- 0 ' + to_sexpr(node.operand) + ')'
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return '(' + OPS[type(node.op)] + ' ' + to_sexpr(node.left) + ' ' + to_sexpr(node.right) + ')'
    raise ValueError('cannot remix expression')


def lisp_expr(e):
    return to_sexpr(ast.parse(e.strip(), mode='eval'))


def parse(line):
    s = line.strip()
    m = re.match('^MOVE (.+) TO ([A-Za-z0-9_-]+)[.]$', s)
    if m:
        return 'set', m.group(2), m.group(1)
    m = re.match('^ADD (.+) TO ([A-Za-z0-9_-]+)[.]$', s)
    if m:
        return 'add', m.group(2), m.group(1)
    m = re.match('^SUBTRACT (.+) FROM ([A-Za-z0-9_-]+)[.]$', s)
    if m:
        return 'sub', m.group(2), m.group(1)
    m = re.match('^([A-Za-z0-9_-]+) *:= *(.+?)[;.]?$', s)
    if m:
        return 'set', m.group(1), m.group(2)
    return None


def lhs(var):
    return var + ':=' if var == 'C' else var + ' :='


def emit(kind, var, e, target):
    v = var.upper()
    if target == 'cobol':
        return {'set': ['MOVE %s TO %s.' % (e, v)], 'add': ['ADD %s TO %s.' % (e, v)],
                'sub': ['SUBTRACT %s FROM %s.' % (e, v)]}[kind]
    if target == 'algol':
        return {'set': ['%s %s;' % (lhs(v), e)], 'add': ['%s %s + (%s);' % (lhs(v), v, e)],
                'sub': ['%s %s - (%s);' % (lhs(v), v, e)]}[kind]
    if target == 'assembly':
        return {'set': ['LDA %s.' % e, 'STA %s.' % v],
                'add': ['LDA %s.' % v, 'ADA %s.' % e, 'STA %s.' % v],
                'sub': ['LDA %s.' % v, 'SBA %s.' % e, 'STA %s.' % v]}[kind]
    if target == 'lisp':
        x = lisp_expr(e)
        n = v.lower()
        return {'set': ['(set %s %s)' % (n, x)], 'add': ['(set %s (+ %s %s))' % (n, n, x)],
                'sub': ['(set %s (- %s %s))' % (n, n, x)]}[kind]
    raise ValueError('unknown target ' + target)


def remix(src, target):
    out = []
    for raw in src.split(NL):
        m = re.match('^([0-9]+) +(.*)$', raw.strip())
        label, body = (m.group(1) + ' ', m.group(2)) if m else ('', raw.strip())
        p = parse(body)
        if p is None:
            out.append(raw)
            continue
        lines = emit(p[0], p[1], p[2], target)
        lines[0] = label + lines[0]
        out.extend(lines)
    return NL.join(out)


def verify(src, target, inputs=None):
    a = rx.Machine(src, inputs, out=lambda s: None)
    a.run()
    b = rx.Machine(remix(src, target), inputs, out=lambda s: None)
    b.run()
    return a.env == b.env


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path, target = argv[0], argv[1]
    with open(path, encoding='utf-8') as fh:
        src = fh.read()
    print(remix(src, target))
    if '--verify' in argv:
        ok = verify(src, target, argv[argv.index('--input') + 1].split(',') if '--input' in argv else None)
        print('C VERIFIED: same final state' if ok else 'C MISMATCH: states differ')


if __name__ == '__main__':
    main()
