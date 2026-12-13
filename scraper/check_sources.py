"""Live health check: runs each source and checks that what comes back is complete and sane.

Exits non-zero if any source fails. Used by the 'check-sources' workflow.
"""
import importlib, json, os, sys, random
sys.path.insert(0, os.path.dirname(__file__))
from common import session
from run import SOURCES, config, keep, load

cfg = config()
cache = load('data/cache.json', {})
s = session()
failed = []
report = []
for name in [n for n in SOURCES if n != 'firecrawl' or os.environ.get('FIRECRAWL_FORCE')]:
    problems = []
    try:
        raw = importlib.import_module('sources.' + name).fetch(cfg, cache)
    except Exception as e:
        if type(e).__name__ == 'Skip':
            report.append(f'SKIP {name}: {e}'); continue
        failed.append(name); report.append(f'FAIL {name}: {type(e).__name__}: {e}'); continue
    kept = [l for l in raw if keep(l, cfg)]
    if not raw:
        problems.append('no listings returned')
    for l in kept:
        for f in ('url', 'price', 'typology', 'source_id'):
            if l.get(f) in (None, ''):
                problems.append(f'{l.get("source_id")}: missing {f}')
        if l.get('price') and not (20_000 < l['price'] < 5_000_000):
            problems.append(f'{l["source_id"]}: odd price {l["price"]}')
        if l.get('area') is not None and not (15 < l['area'] < 600):
            problems.append(f'{l["source_id"]}: odd area {l["area"]}')
    with_area = sum(1 for l in kept if l.get('area'))
    with_coords = sum(1 for l in kept if l.get('lat') is not None)
    # open a few listing pages to confirm the links work
    bad_links = 0
    for l in random.sample(kept, min(3, len(kept))):
        try:
            r = s.get(l['url'], timeout=40)
            if r.status_code != 200:
                bad_links += 1; problems.append(f'{l["url"]} -> HTTP {r.status_code}')
        except Exception as e:
            bad_links += 1; problems.append(f'{l["url"]} -> {e}')
    status = 'OK' if not problems else 'WARN'
    if not raw or bad_links:
        status = 'FAIL'; failed.append(name)
    report.append(f'{status} {name}: {len(raw)} fetched, {len(kept)} match, {with_area}/{len(kept)} with area, '
                  f'{with_coords}/{len(kept)} with coordinates' + ''.join('\n    - ' + p for p in problems[:8]))

print('\n'.join(report))
os.makedirs('out', exist_ok=True)
open('out/check.txt', 'w').write('\n'.join(report) + '\n')
sys.exit(1 if failed else 0)
