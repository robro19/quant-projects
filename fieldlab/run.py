"""Build an offline report from demonstrations or replacement time series."""
import argparse
import csv
import json
import re
from pathlib import Path
import numpy as np
import factory, tanks, paths, clusters, crash
from signals import evaluate


def read(path, columns=None):
    with open(path, encoding='utf-8-sig', newline='') as f:
        header, *rows = csv.reader(f)
    if not header or header[0] != 'date' or (columns and header[1:] != columns):
        raise ValueError(f"Expected date and {columns or 'asset names'}")
    if len(set(header)) != len(header) or not all(re.fullmatch(r'[A-Za-z0-9_.^-]+', h) for h in header):
        raise ValueError("Use distinct simple column names")
    if not rows or any(len(row) != len(header) for row in rows):
        raise ValueError("Empty or ragged input")
    dates = [row[0] for row in rows]
    if any(not d for d in dates) or sorted(set(dates)) != dates:
        raise ValueError("Dates must be unique and increasing")
    return header[1:], dates, np.array([row[1:] for row in rows], float)


def build(a):
    data = {}
    for key, module, names in [('factory', factory, ['heat_c','surprise_pp']),
                               ('oil', tanks, ['fill_pct','next_return_pct'])]:
        path = getattr(a, key)
        if path:
            _, labels, rows = read(path, names)
            x, y = rows.T
        else:
            x, y = module.example(np.random.default_rng(a.seed))
            labels = list(range(1, len(x)+1))
        if key == 'oil' and not np.all((np.asarray(x)>=0) & (np.asarray(x)<=100)):
            raise ValueError("Fill outside 0 to 100")
        data[key] = dict(evaluate(x, y), labels=labels[8:], signal=x[8:], custom=bool(path))
    data['paths'] = dict(paths.simulate(a.spot, a.drift, a.vol, a.days, a.count, a.seed),
                         spot=a.spot, drift=a.drift, vol=a.vol, seed=a.seed)
    if a.returns:
        names, _, r = read(a.returns)
        if not a.periods:
            raise ValueError("Supply --periods for your returns")
    else:
        names, r = clusters.history()
    data['clusters'] = dict(clusters.allocate(names, r, a.groups, a.periods if a.returns else 12),
                            custom=bool(a.returns))
    if a.btc:
        _, labels, iv = read(a.btc, ['iv7','iv30','iv90'])
    else:
        iv = crash.SCENARIO
        labels = list(range(1, len(iv)+1))
    data['btc'] = dict(crash.replay(iv), labels=labels, custom=bool(a.btc))
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('factory','oil','returns','btc'):
        parser.add_argument('--'+name, type=Path)
    for name, default in dict(spot=100., drift=.07, vol=.25, days=252, count=100000,
                              groups=3, seed=19, periods=0).items():
        parser.add_argument('--'+name, type=type(default), default=default)
    parser.add_argument('--out', type=Path, default=Path('report.html'))
    args = parser.parse_args()
    payload = json.dumps(build(args), default=lambda x:x.tolist(), allow_nan=False)
    template = Path(__file__).with_name('template.html').read_text(encoding='utf8')
    if args.out.suffix != '.html' or args.out.resolve() == Path(__file__).with_name('template.html').resolve():
        parser.error('Choose an HTML output distinct from the template')
    args.out.write_text(template.replace('/*DATA*/', payload.replace('<', r'\u003c')), encoding='utf8')
    print(args.out.resolve())
