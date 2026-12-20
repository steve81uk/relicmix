#!/usr/bin/env python3
'''unused: report unused imports, module-level constants and function arguments.'''
import ast
import os
import re
import sys


def scan(files):
    srcs = {}
    for f in files:
        with open(f, encoding='utf-8') as fh:
            srcs[f] = fh.read()
    found = []
    for f, s in srcs.items():
        mod = os.path.basename(f)[:-3]
        tree = ast.parse(s)
        used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                names = [((a.asname or a.name).split('.')[0], n.lineno) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                names = [(a.asname or a.name, n.lineno) for a in n.names]
            else:
                continue
            found += [(f, line, 'import', k) for k, line in names if k not in used]
        for n in tree.body:
            if not isinstance(n, ast.Assign):
                continue
            for t in n.targets:
                if isinstance(t, ast.Name) and t.id not in used:
                    pat = r'\b%s\.%s\b' % (re.escape(mod), re.escape(t.id))
                    if not any(re.search(pat, o) for g, o in srcs.items() if g != f):
                        found.append((f, n.lineno, 'constant', t.id))
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef):
                loads = {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
                found += [(f, n.lineno, 'arg', n.name + '.' + a.arg)
                          for a in n.args.args if a.arg not in loads and a.arg != 'self']
    return sorted(found)


def main(argv=None):
    files = sorted((argv if argv else sys.argv[1:]) or [x for x in os.listdir('.') if x.endswith('.py')])
    for f, line, kind, name in scan(files):
        print('%s:%d unused %s %s' % (f, line, kind, name))


if __name__ == '__main__':
    main()
