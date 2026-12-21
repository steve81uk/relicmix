'''Glue between the browser playground and relicmix. Every call takes and returns JSON text.'''
import json
import random
import re

import chain
import chimera as ch
import relicmix as rx
import remix as rm

NL = chr(10)
SEED = 1951


def era_of(line):
    '''The era a source line belongs to, decided by the same rules the interpreter uses, without running it.'''
    s = line.strip()
    if not s or s == 'C' or s.startswith('C ') or s.startswith('*'):
        return 'COMMENT'
    m = re.match('^[0-9]+ +(.*)$', s)
    if m:
        s = m.group(1)
    if s.startswith('('):
        return 'LISP 1958'
    if s.startswith('APL '):
        return 'APL 1962'
    if re.match('^[A-Za-z0-9_-]+ *:=', s):
        return 'ALGOL 1960'
    word = (s[:-1] if s.endswith('.') else s).split(' ', 1)[0].upper()
    return next((e for e, ws in rx.ERA.items() if word in ws), 'UNKNOWN')


def line_eras(src):
    return json.dumps([era_of(l) for l in src.split(NL)])


def execute(src, inputs, trace=False):
    random.seed(SEED)
    out = []
    m = rx.Machine(src, inputs, out=out.append, trace=trace)
    error = None
    try:
        m.run()
    except Exception as err:  # the playground shows every failure instead of crashing
        error = str(err)
    env = {k: repr(v) for k, v in sorted(m.env.items())}
    return {'out': out, 'env': env, 'eras': dict(m.eras.most_common()), 'error': error,
            'left': len(m.inputs)}


def run(src, inputs_json, trace):
    return json.dumps(execute(src, json.loads(inputs_json), bool(trace)))


def same(a, b):
    return a['error'] is None and b['error'] is None and a['env'] == b['env'] and a['out'] == b['out']


def transform(src, mode, target, seed, rate, inputs_json):
    '''Rewrite a program, run both versions with the same inputs and the same random seed, and compare them.'''
    inputs = json.loads(inputs_json)
    try:
        if mode == 'statements':
            code = rm.remix(src, target)
        elif mode == 'chimera':
            code = ch.chimera(src, int(seed), float(rate))
        else:
            code = chain.hop(src, target)
    except Exception as err:
        return json.dumps({'error': 'cannot remix: %s: %s' % (type(err).__name__, err)})
    a, b = execute(src, list(inputs)), execute(code, list(inputs))
    return json.dumps({'code': code, 'verified': same(a, b), 'before': a, 'after': b, 'error': None})


def hops(src, path_json, inputs_json):
    '''Hop a program through a chain of eras, checking every hop against the original.'''
    inputs = json.loads(inputs_json)
    base = execute(src, list(inputs))
    result, cur = [], src
    for target in json.loads(path_json):
        try:
            cur = chain.hop(cur, target)
        except Exception as err:
            result.append({'target': target, 'code': cur, 'verified': False, 'error': str(err)})
            break
        now = execute(cur, list(inputs))
        result.append({'target': target, 'code': cur, 'verified': same(base, now), 'error': now['error'],
                       'eras': now['eras']})
    return json.dumps(result)
