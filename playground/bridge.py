'''Glue between the browser playground and relicmix. Every call takes and returns JSON text.'''
import json
import random
import re
import time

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


class Recorder(rx.Machine):
    '''A Machine that also notes the era of every statement it executes, for the soundtrack.'''
    LIMIT = 4000

    def exec(self, line):
        if len(self.played) < self.LIMIT:
            self.played.append(era_of(line))
        return super().exec(line)


def execute(src, inputs, trace=False, preset=None):
    random.seed(SEED)
    out = []
    m = Recorder(src, inputs, out=out.append, trace=trace)
    m.played = []
    m.env.update({rx.norm(k): v for k, v in (preset or {}).items()})
    error = None
    try:
        m.run()
    except Exception as err:  # the playground shows every failure instead of crashing
        error = str(err)
    env = {k: repr(v) for k, v in sorted(m.env.items())}
    return {'out': out, 'env': env, 'eras': dict(m.eras.most_common()), 'error': error,
            'left': len(m.inputs), 'played': m.played}


def run(src, inputs_json, trace, preset_json='{}'):
    return json.dumps(execute(src, json.loads(inputs_json), bool(trace), json.loads(preset_json)))


def same(a, b):
    return a['error'] is None and b['error'] is None and a['env'] == b['env'] and a['out'] == b['out']


def transform(src, mode, target, seed, rate, inputs_json, preset_json='{}'):
    '''Rewrite a program, run both versions with the same inputs and the same random seed, and compare them.'''
    inputs, preset = json.loads(inputs_json), json.loads(preset_json)
    try:
        if mode == 'statements':
            code = rm.remix(src, target)
        elif mode == 'chimera':
            code = ch.chimera(src, int(seed), float(rate))
        else:
            code = chain.hop(src, target)
    except Exception as err:
        return json.dumps({'error': 'cannot remix: %s: %s' % (type(err).__name__, err)})
    a, b = execute(src, list(inputs), preset=preset), execute(code, list(inputs), preset=preset)
    return json.dumps({'code': code, 'verified': same(a, b), 'before': a, 'after': b, 'error': None})


def hops(src, path_json, inputs_json, preset_json='{}'):
    '''Hop a program through a chain of eras, checking every hop against the original.'''
    inputs, preset = json.loads(inputs_json), json.loads(preset_json)
    base = execute(src, list(inputs), preset=preset)
    result, cur = [], src
    for target in json.loads(path_json):
        try:
            cur = chain.hop(cur, target)
        except Exception as err:
            result.append({'target': target, 'code': cur, 'verified': False, 'error': str(err)})
            break
        now = execute(cur, list(inputs), preset=preset)
        result.append({'target': target, 'code': cur, 'verified': same(base, now), 'error': now['error'],
                       'eras': now['eras']})
    return json.dumps(result)


LD_PER_AU = 149597870.7 / 384400


def earth(feeds_text):
    '''Turn a Yggdrasil observatory snapshot (window.SKOLL_DATA=...) into relicmix variables.'''
    line = feeds_text.split(NL, 1)[0].strip()
    d = json.loads(line[line.index('=') + 1:].rstrip(';'))
    v = {}

    def take(fn):
        try:
            v.update(fn())
        except (KeyError, IndexError, TypeError, ValueError):
            pass  # a feed that is missing or reshaped leaves its variables unset

    made = d.get('made', 0)
    v['FEEDTIME'] = time.strftime('%Y-%m-%d %H:%MZ', time.gmtime(made))
    # NOAA flags each 3-hour Kp 'o' observed, 'e' estimated (the period in progress) or 'p' predicted:
    # "now" is the latest observed or estimated period that has already started
    started = time.strftime('%Y-%m-%dT%H:%M', time.gmtime(d['made'])) if 'made' in d else '9999'
    take(lambda: {'KP': round([k for k in d['space']['kp'] if k[2] in ('o', 'e') and k[0] <= started][-1][1], 2)})
    take(lambda: {'WIND': round(d['space']['wind'][-1][1], 1), 'DENSITY': round(d['space']['wind'][-1][2], 2)})
    take(lambda: {'BT': round(d['space']['mag'][-1][1], 2), 'BZ': round(d['space']['mag'][-1][2], 2)})

    def quakes():
        qs = sorted(d['quakes'], key=lambda q: -q[0])
        return {'QUAKES': [round(q[0], 1) for q in qs[:20]], 'BIGGEST': round(qs[0][0], 1), 'BIGPLACE': qs[0][5]}
    take(quakes)
    take(lambda: {'CLOUD': int(d['sky']['now']['cloud_cover']), 'TEMP': d['sky']['now']['temperature_2m']})
    take(lambda: {'FLIGHTS': len(d['flights']['ac'])})
    take(lambda: {'SHIPS': len(d['ships'])})
    take(lambda: {'FIRES': len(d['fires'])})
    take(lambda: {'SUNSPOTS': d['cycle'][-1][1]})

    def neo():
        n = min(d['neo'], key=lambda r: r[2])
        return {'NEONAME': n[0], 'NEOLD': round(n[2] * LD_PER_AU, 1)}
    take(neo)
    return json.dumps(v)


if __name__ == '__main__':
    import sys
    with open(sys.argv[1], encoding='utf-8') as fh:
        print(json.dumps(json.loads(earth(fh.read())), indent=1))
