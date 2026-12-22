#!/usr/bin/env python3
'''relicmix: one interpreter, seven vintage dialects (1951-1962), one program.'''
import ast
import json
import operator
import random
import re
import sys
from collections import Counter

NL = chr(10)
Q = chr(34)
STR_RE = '(' + "'[^']*'" + '|' + Q + '[^' + Q + ']*' + Q + ')'
DISP_RE = "'[^']*'|" + Q + '[^' + Q + ']*' + Q + '|[A-Za-z0-9_-]+[(][^)]*[)]|[^ ]+'
TOK_RE = "'[^']*'|" + Q + '[^' + Q + ']*' + Q + '|[()]|[^ ()]+'

BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
CMP = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
       ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
FUNCS = {'has': lambda seq, item: item in seq, 'len': len, 'abs': abs, 'min': min, 'max': max, 'str': str, 'int': int,
         'rand': lambda n: random.randrange(n)}


class Sym(str):
    pass


def norm(name):
    return re.sub('(?<=[A-Za-z0-9])-(?=[A-Za-z])', '_', name).upper()


def outside(text, fn):
    parts = re.split(STR_RE, text)
    return ''.join(p if i % 2 else fn(p) for i, p in enumerate(parts))


def ev(node, env):
    t = type(node)
    if t is ast.Expression:
        return ev(node.body, env)
    if t is ast.Constant:
        return node.value
    if t is ast.Name:
        key = node.id.upper()
        if key in env:
            return env[key]
        raise NameError('unset variable ' + key)
    if t is ast.BinOp:
        return BIN[type(node.op)](ev(node.left, env), ev(node.right, env))
    if t is ast.UnaryOp:
        v = ev(node.operand, env)
        return -v if isinstance(node.op, ast.USub) else (not v)
    if t is ast.BoolOp:
        vals = [ev(v, env) for v in node.values]
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if t is ast.Compare:
        left = ev(node.left, env)
        for op, c in zip(node.ops, node.comparators):
            right = ev(c, env)
            if not CMP[type(op)](left, right):
                return False
            left = right
        return True
    if t is ast.Subscript:
        return ev(node.value, env)[ev(node.slice, env)]
    if t is ast.List:
        return [ev(e, env) for e in node.elts]
    if t is ast.Call and isinstance(node.func, ast.Name) and node.func.id.lower() in FUNCS:
        return FUNCS[node.func.id.lower()](*[ev(a, env) for a in node.args])
    raise ValueError('unsupported expression')


def expr(text, env):
    text = outside(text, lambda s: re.sub('(?<=[A-Za-z0-9])-(?=[A-Za-z])', '_', s))
    return ev(ast.parse(text.strip(), mode='eval'), env)


COND = [(' IS NOT GREATER THAN ', ' <= '), (' IS NOT LESS THAN ', ' >= '),
        (' IS NOT EQUAL TO ', ' != '), (' IS GREATER THAN ', ' > '),
        (' IS LESS THAN ', ' < '), (' IS EQUAL TO ', ' == '),
        (' AND ', ' and '), (' OR ', ' or ')]


def cond_text(text):
    def fix(s):
        for a, b in COND:
            s = s.replace(a, b)
        return s
    return outside(text, fix)


def parse_lisp(tokens):
    tok = tokens.pop(0)
    if tok == '(':
        out = []
        while tokens[0] != ')':
            out.append(parse_lisp(tokens))
        tokens.pop(0)
        return out
    if tok[0] in (chr(39), Q):
        return tok[1:-1]
    try:
        return int(tok)
    except ValueError:
        return Sym(norm(tok))


def zipop(f, a, b):
    if isinstance(a, list) and isinstance(b, list):
        return [f(x, y) for x, y in zip(a, b)]
    if isinstance(a, list):
        return [f(x, b) for x in a]
    if isinstance(b, list):
        return [f(a, y) for y in b]
    return f(a, b)


def prod(v):
    r = 1
    for x in v:
        r *= x
    return r


APL_MON = {'IOTA': lambda v: list(range(1, int(v) + 1)), 'REV': lambda v: v[::-1],
           '+/': sum, '*/': prod, 'MAX/': max, 'MIN/': min, 'LEN': len}
APL_DYA = {'+': operator.add, '-': operator.sub, '*': operator.mul, '/': operator.truediv}

ERA = {'ASSEMBLY 1951': ('LDA', 'ADA', 'SBA', 'STA', 'JMP', 'JZ', 'JNZ'),
       'ALGOL 1960': ('FOR',),
       'FLOW-MATIC 1955': ('ACCEPT', 'DISPLAY'),
       'FORTRAN 1957': ('GO', 'STOP', 'RETURN', 'DO', 'CONTINUE'),
       'COBOL 1960': ('MOVE', 'ADD', 'SUBTRACT', 'IF', 'PERFORM', 'END-PERFORM')}


class Machine:
    def __init__(self, src, inputs=None, out=print, trace=False):
        self.lines, self.labels, self.srcno = [], {}, []
        self.line_label, self.loops = {}, []
        self.block_end, self.block_start = {}, {}
        self.trace = trace
        for no, raw in enumerate(src.split(NL), 1):
            line = raw.strip()
            if not line or line == 'C' or line.startswith('C ') or line.startswith('*'):
                continue
            m = re.match('^([0-9]+) +(.*)$', line)
            if m:
                self.labels[int(m.group(1))] = len(self.lines)
                self.line_label[len(self.lines)] = int(m.group(1))
                line = m.group(2)
            self.lines.append(line)
            self.srcno.append(no)
        opens = []
        for i, ln in enumerate(self.lines):
            u = ln.upper().rstrip('.')
            if u.startswith('PERFORM UNTIL '):
                opens.append(i)
            elif u == 'END-PERFORM':
                j = opens.pop()
                self.block_end[j] = i
                self.block_start[i] = j
        self.env, self.stack, self.pc, self.acc = {}, [], 0, 0
        self.inputs = list(inputs or [])
        self.out = out
        self.eras = Counter()

    def run(self, max_steps=200000):
        steps = 0
        while self.pc < len(self.lines):
            steps += 1
            if steps > max_steps:
                raise RuntimeError('step limit reached')
            line = self.lines[self.pc]
            self.pc += 1
            try:
                if self.exec(line) == 'STOP':
                    break
            except (NameError, KeyError, IndexError, ValueError, SyntaxError, ZeroDivisionError) as err:
                raise RuntimeError('source line %d: %s -> %s: %s' % (self.srcno[self.pc - 1], line, type(err).__name__, err))
        return self.eras

    def lisp(self, x):
        env = self.env
        if isinstance(x, Sym):
            if x in env:
                return env[x]
            raise NameError('unset variable ' + x)
        if not isinstance(x, list):
            return x
        head, args = str(x[0]).upper(), x[1:]
        if head == 'SET':
            env[args[0]] = self.lisp(args[1])
            return env[args[0]]
        if head == 'IF':
            return self.lisp(args[1]) if self.lisp(args[0]) else (self.lisp(args[2]) if len(args) > 2 else None)
        if head == 'PROGN':
            r = None
            for a in args:
                r = self.lisp(a)
            return r
        v = [self.lisp(a) for a in args]
        if head == 'DISPLAY':
            self.out(' '.join(str(i) for i in v))
        elif head == 'LIST':
            return v
        elif head == 'GRID':
            return [list(r) for r in v]
        elif head == 'SETCELL':
            v[0][v[2]][v[1]] = v[3]
        elif head == 'DRAW':
            for y, row in enumerate(v[0]):
                self.out(''.join('@' if (x, y) == (v[1], v[2]) else c for x, c in enumerate(row)))
        elif head == 'NTH':
            return v[1][v[0]]
        elif head == 'LEN':
            return len(v[0])
        elif head == 'APPEND':
            v[0].append(v[1])
        elif head == 'PUT':
            v[0][v[1]] = v[2]
        elif head == 'DROPFIRST':
            v[0].pop(0)
        elif head == 'REP':
            return v[0] * v[1]
        elif head == 'CONCAT':
            return ''.join(str(i) for i in v)
        elif head == 'RAND':
            return random.randrange(v[0])
        elif head in ('+', '-', '*', '/', 'MOD'):
            f = {'+': operator.add, '-': operator.sub, '*': operator.mul,
                 '/': operator.floordiv, 'MOD': operator.mod}[head]
            r = v[0]
            for i in v[1:]:
                r = f(r, i)
            return r
        elif head in ('=', '<', '>'):
            return {'=': v[0] == v[1], '<': v[0] < v[1], '>': v[0] > v[1]}[head]
        else:
            raise ValueError('unknown LISP function ' + head)

    def apl(self, toks):
        t = toks[0].upper()
        if t in APL_MON:
            return APL_MON[t](self.apl(toks[1:]))
        vec, i = [], 0
        while i < len(toks) and not (toks[i].upper() in APL_DYA or toks[i].upper() in APL_MON
                                     or toks[i].upper() in ('TAKE', 'DROP')):
            tk = toks[i]
            vec.append(int(tk) if tk.lstrip('-').isdigit() else self.env[norm(tk)])
            i += 1
        left = vec[0] if len(vec) == 1 else vec
        if i == len(toks):
            return left
        op = toks[i].upper()
        right = self.apl(toks[i + 1:])
        if op == 'TAKE':
            return right[:left]
        if op == 'DROP':
            return right[left:]
        return zipop(APL_DYA[op], left, right)

    def exec(self, line):
        if line.startswith('('):
            self.eras['LISP 1958'] += 1
            if self.trace:
                self.out('  [LISP 1958] ' + line)
            self.lisp(parse_lisp(re.findall(TOK_RE, line)))
            return None
        if line.startswith('APL '):
            self.eras['APL 1962'] += 1
            if self.trace:
                self.out('  [APL 1962] ' + line)
            var, rhs = line[4:].rstrip('.').split(' <- ', 1)
            self.env[norm(var.strip())] = self.apl(rhs.split())
            return None
        if re.match('^[A-Za-z0-9_-]+ *:=', line):
            self.eras['ALGOL 1960'] += 1
            if self.trace:
                self.out('  [ALGOL 1960] ' + line)
            var, e = line.rstrip('.;').split(':=', 1)
            self.env[norm(var.strip())] = expr(e, self.env)
            return None
        s = line[:-1] if line.endswith('.') else line
        word = s.split(' ', 1)[0].upper()
        rest = s[len(word):].strip()
        era = next((e for e, ws in ERA.items() if word in ws), None)
        if era is None:
            raise SyntaxError('unknown statement: ' + line)
        self.eras[era] += 1
        if self.trace:
            self.out('  [' + era + '] ' + line)
        env = self.env
        if word == 'MOVE':
            e, v = rest.rsplit(' TO ', 1)
            env[norm(v.strip())] = expr(e, env)
        elif word == 'ADD':
            e, v = rest.rsplit(' TO ', 1)
            env[norm(v.strip())] = env[norm(v.strip())] + expr(e, env)
        elif word == 'SUBTRACT':
            e, v = rest.rsplit(' FROM ', 1)
            env[norm(v.strip())] = env[norm(v.strip())] - expr(e, env)
        elif word == 'DISPLAY':
            self.out(' '.join(str(expr(t, env)) for t in re.findall(DISP_RE, rest)))
        elif word == 'ACCEPT':
            env[norm(rest)] = self.inputs.pop(0).strip().upper() if self.inputs else 'Q'
        elif word == 'IF':
            c, stmt = rest.split(' THEN ', 1)
            alt = None
            if ' ELSE ' in stmt:
                stmt, alt = stmt.split(' ELSE ', 1)
            if expr(cond_text(c), env):
                return self.exec(stmt)
            if alt is not None:
                return self.exec(alt)
        elif word == 'GO':
            self.pc = self.labels[int(rest.split()[-1])]
        elif word == 'PERFORM':
            if rest.upper().startswith('UNTIL '):
                if expr(cond_text(rest[6:]), env):
                    self.pc = self.block_end[self.pc - 1] + 1
            else:
                self.stack.append(self.pc)
                self.pc = self.labels[int(rest)]
        elif word == 'END-PERFORM':
            self.pc = self.block_start[self.pc - 1]
        elif word == 'DO':
            m = re.match('^([0-9]+) +([A-Za-z0-9_-]+) *= *(.+?) *, *(.+)$', rest)
            label, var = int(m.group(1)), norm(m.group(2))
            env[var] = expr(m.group(3), env)
            end = expr(m.group(4), env)
            if env[var] > end:
                self.pc = self.labels[label] + 1
            else:
                self.loops.append([label, var, end, self.pc])
        elif word == 'CONTINUE':
            label = self.line_label.get(self.pc - 1)
            if self.loops and self.loops[-1][0] == label:
                frame = self.loops[-1]
                env[frame[1]] += 1
                if env[frame[1]] <= frame[2]:
                    self.pc = frame[3]
                else:
                    self.loops.pop()
        elif word == 'LDA':
            self.acc = expr(rest, env)
        elif word == 'ADA':
            self.acc += expr(rest, env)
        elif word == 'SBA':
            self.acc -= expr(rest, env)
        elif word == 'STA':
            env[norm(rest)] = self.acc
        elif word == 'JMP' or (word == 'JZ' and self.acc == 0) or (word == 'JNZ' and self.acc != 0):
            self.pc = self.labels[int(rest)]
        elif word == 'FOR':
            m = re.match('^([A-Za-z0-9_-]+) *:= *(.+?) +STEP +(.+?) +UNTIL +(.+?) +DO +(.+)$', rest)
            var = norm(m.group(1))
            env[var] = expr(m.group(2), env)
            step, end = expr(m.group(3), env), expr(m.group(4), env)
            while (env[var] <= end) if step > 0 else (env[var] >= end):
                self.exec(m.group(5))
                env[var] += step
        elif word == 'RETURN':
            self.pc = self.stack.pop()
        elif word == 'STOP':
            return 'STOP'
        return None


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path = argv[0]
    inputs = argv[argv.index('--input') + 1].split(',') if '--input' in argv else None
    with open(path, encoding='utf-8') as fh:
        m = Machine(fh.read(), inputs, trace='--trace' in argv)
    if '--env' in argv:
        with open(argv[argv.index('--env') + 1], encoding='utf-8') as fh:
            m.env.update({norm(k): v for k, v in json.load(fh).items()})
    if inputs is None:
        m.inputs = [l for l in sys.stdin.read().split(NL) if l]
    eras = m.run()
    print('--- era mix (statements executed) ---')
    for k, n in eras.most_common():
        print('%-16s %d' % (k, n))


if __name__ == '__main__':
    main()
