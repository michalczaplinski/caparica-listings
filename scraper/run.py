"""Scrape every source, filter by the search criteria, deduplicate, and update the dashboard data.

Outputs:
  docs/listings.json  - what the dashboard shows
  data/state.json     - group ids, first-seen times and per-source health (kept between runs)
  data/cache.json     - detail-page lookups that never change (coordinates etc.)
  out/new.json        - groups first seen in this run (used for the notification)
"""
import importlib, json, os, sys, time, traceback, datetime
sys.path.insert(0, os.path.dirname(__file__))
from common import haversine_km

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = ['imovirtual', 'remax', 'century21', 'firecrawl']  # Supercasa is read through Firecrawl (it refuses GitHub's servers)


def load(path, default):
    try:
        with open(os.path.join(ROOT, path)) as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return default


def save(path, obj):
    p = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)


def config():
    raw = os.environ.get('SEARCH_CONFIG')
    cfg = json.loads(raw) if raw else load('config.json', None)
    if not cfg:
        print('No search criteria yet: add the SEARCH_CONFIG secret (see README). Nothing to do.')
        sys.exit(0)
    return cfg


def keep(l, cfg):
    if l['price'] is None or l['price'] > cfg['max_price'] or l['typology'] not in cfg['typologies']:
        return False
    d = haversine_km(cfg['center'][0], cfg['center'][1], l['lat'], l['lon'])
    l['distance_km'] = round(d, 2) if d is not None else None
    if d is None:
        return bool(l.get('approx_location'))  # parish-scoped search, exact spot unknown
    return d <= cfg['radius_km']


def similar(a, b):
    if a['source'] == b['source']:
        return False
    if a['typology'] is not None and b['typology'] is not None and a['typology'] != b['typology']:
        return False
    pa, pb = a['price'], b['price']
    if abs(pa - pb) / max(pa, pb) > 0.05:
        return False
    if a['area'] and b['area']:
        if abs(a['area'] - b['area']) > max(3, 0.04 * max(a['area'], b['area'])):
            return False
    elif pa != pb:
        return False
    d = haversine_km(a['lat'], a['lon'], b['lat'], b['lon'])
    if d is not None:
        return d <= 0.5
    # one side has no coordinates: demand a tighter match on numbers
    return abs(pa - pb) / max(pa, pb) <= 0.02 and (not (a['area'] and b['area']) or abs(a['area'] - b['area']) <= 2)


def add_missing_images(listings, cache):
    """Every flat should have a photo: read og:image from the listing page when a source gave none."""
    import re
    from common import session
    s = None
    for l in listings:
        if l.get('image'):
            continue
        ck = 'img:' + l['key']
        if ck not in cache:
            if any(d in l['url'] for d in ('idealista.', 'supercasa.')):
                continue  # blocks direct requests; Firecrawl gives its photos
            s = s or session()
            try:
                from common import get
                h = get(s, l['url'], tries=1).text
                m = re.search(r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]*content=["\']([^"\']+)', h) or \
                    re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\']og:image', h)
                if not m:
                    print('no og:image on', l['url'])
                    continue
                cache[ck] = m.group(1).replace('&amp;', '&')
            except Exception as e:
                print('photo lookup failed for', l['url'], e)
                continue
        l['image'] = cache[ck]


def group(current, k2g):
    """Groups listings that are the same flat. k2g (listing key -> group id) keeps ids stable between runs."""
    by_group = {}
    for l in sorted(current, key=lambda l: (l['key'] not in k2g, l['lat'] is None)):
        gid = k2g.get(l['key'])
        if gid is None:
            # join a group only if this listing matches every flat already in it,
            # so near-identical neighbours can't chain into one big group
            best = None
            for g, members in by_group.items():
                if all(similar(l, m) for m in members):
                    diff = min(abs(l['price'] - m['price']) for m in members)
                    if best is None or diff < best[0]:
                        best = (diff, g)
            gid = best[1] if best else None
        if gid is None:
            gid = l['key']
        k2g[l['key']] = gid
        by_group.setdefault(gid, []).append(l)
    return by_group


def main():
    cfg = config()
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    state = load('data/state.json', {'groups': {}, 'key_to_group': {}, 'health': {}, 'runs': 0})
    cache = load('data/cache.json', {})
    prev = {l['key']: l for g in load('docs/listings.json', {'listings': []})['listings'] for l in g['members']}

    current, health = [], {}
    for name in SOURCES:
        t = time.time()
        try:
            mod = importlib.import_module('sources.' + name)
            raw = mod.fetch(cfg, cache)
            kept = [l for l in raw if keep(l, cfg)]
            for l in kept:
                l['key'] = f'{name}:{l["source"]}:{l["source_id"]}' if name == 'firecrawl' else f'{name}:{l["source_id"]}'
            current += kept
            health[name] = {'ok': True, 'name': mod.NAME, 'raw': len(raw), 'matching': len(kept),
                            'seconds': round(time.time() - t, 1), 'checked': now}
            if len(raw) == 0:
                health[name].update(ok=False, error='returned no listings at all (site layout may have changed)')
        except Exception as e:
            if type(e).__name__ == 'Skip':
                # not configured, or not due this hour: carry the last results and status forward
                current += [l for l in prev.values() if l['key'].startswith(name + ':')]
                if name in state.get('health', {}):
                    health[name] = state['health'][name]
                print(name, 'skipped:', e)
                continue
            traceback.print_exc()
            health[name] = {'ok': False, 'name': name, 'error': f'{type(e).__name__}: {e}'[:300], 'checked': now}
        if not health[name]['ok']:
            # keep showing what this source had last time instead of dropping it
            current += [l for l in prev.values() if l['key'].startswith(name + ':')]
        print(name, health[name])

    # deduplicate: keep existing group ids stable, attach new listings to matching groups
    # one copy per listing (a portal can return the same ad under two neighbouring parishes)
    current = list({l['key']: l for l in current}.values())
    add_missing_images(current, cache)
    by_group = group(current, state['key_to_group'])

    first_run = state['runs'] == 0
    prev_health = state.get('health', {})
    groups, new = [], []
    for gid, members in by_group.items():
        g = state['groups'].setdefault(gid, {'first_seen': now})
        g['last_seen'] = now
        best = sorted(members, key=lambda m: (m['lat'] is None, m['area'] is None, m['price']))[0]
        price = min(m['price'] for m in members)
        area = best['area'] or next((m['area'] for m in members if m['area']), None)
        rec = {
            'id': gid, 'title': best['title'], 'typology': best['typology'], 'price': price, 'area': area,
            'price_per_m2': round(price / area) if area else None, 'lat': best['lat'], 'lon': best['lon'],
            'distance_km': best.get('distance_km'), 'location': best['location'],
            'image': next((m['image'] for m in members if m.get('image')), None),
            'first_seen': g['first_seen'], 'published': min((m['published'] for m in members if m.get('published')), default=None),
            'sources': sorted({m['source'] for m in members}),
            'members': [{k: m.get(k) for k in ('key', 'source', 'source_id', 'url', 'title', 'price', 'typology', 'area', 'lat', 'lon',
                                              'location', 'agency', 'image', 'published', 'approx_location', 'distance_km')} for m in members],
        }
        groups.append(rec)
        notify_ok = any(prev_health.get(m['key'].split(':')[0], {}).get('ok') for m in members)
        if g['first_seen'] == now and not first_run and notify_ok:
            new.append(rec)

    state['health'] = health
    state['runs'] += 1
    state['last_run'] = now
    groups.sort(key=lambda g: g['first_seen'], reverse=True)
    public_cfg = {'radius_km': cfg['radius_km'], 'center_name': cfg.get('center_name', ''), 'center': cfg['center']}
    save('docs/listings.json', {'updated': now, 'config': public_cfg, 'health': health, 'listings': groups})
    save('data/state.json', state)
    save('data/cache.json', cache)
    save('out/new.json', new)
    print(f'{len(current)} listings -> {len(groups)} unique flats, {len(new)} new')
    if all(not h['ok'] for h in health.values()):
        sys.exit('every source failed')


if __name__ == '__main__':
    main()
