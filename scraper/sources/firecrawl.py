"""Listings from sites we can't read directly (idealista, Trovit, Casa Sapo...), read through Firecrawl.

Needs the FIRECRAWL_API_KEY secret. Runs every few hours (firecrawl_targets.json) to save credits;
in between, run.py keeps showing the last results."""
import os, json, time, datetime, requests
from common import listing

NAME = 'Firecrawl'
HERE = os.path.dirname(os.path.dirname(__file__))
API = 'https://api.firecrawl.dev/v2/scrape'
SCHEMA = {
    'type': 'object',
    'properties': {'listings': {'type': 'array', 'items': {'type': 'object', 'properties': {
        'url': {'type': 'string', 'description': 'absolute link to the listing detail page'},
        'title': {'type': 'string'},
        'price_eur': {'type': 'number'},
        'typology': {'type': 'string', 'description': 'e.g. T2, T3'},
        'property_type': {'type': 'string', 'description': 'apartamento, moradia, terreno, loja...'},
        'area_m2': {'type': 'number'},
        'location': {'type': 'string', 'description': 'street, neighbourhood or parish shown'},
        'agency': {'type': 'string'},
        'image_url': {'type': 'string', 'description': 'absolute URL of the main photo'}}}}}}
PROMPT = ('Extract every property for sale listed on this search results page (ignore ads and '
          'recommendations). Use the absolute detail-page link and the absolute URL of the main photo.')


class Skip(Exception):
    """Raised when Firecrawl isn't configured or isn't due this hour."""


def scrape(key, url):
    r = requests.post(API, timeout=180, headers={'Authorization': f'Bearer {key}'}, json={
        'url': url, 'formats': [{'type': 'json', 'schema': SCHEMA, 'prompt': PROMPT}],
        'waitFor': 2500, 'proxy': 'auto', 'location': {'country': 'PT', 'languages': ['pt-PT']},
        'onlyMainContent': False, 'maxAge': 0})
    if r.status_code != 200:
        raise RuntimeError(f'Firecrawl {r.status_code} for {url}: {r.text[:200]}')
    data = r.json().get('data') or {}
    return (data.get('json') or data.get('extract') or {}).get('listings') or []


def typ(x, title):
    import re
    m = re.search(r'T\s?(\d)', f'{x or ""} {title or ""}', re.I)
    return int(m.group(1)) if m else None


def fetch(cfg, cache):
    key = os.environ.get('FIRECRAWL_API_KEY')
    if not key:
        raise Skip('no FIRECRAWL_API_KEY secret')
    conf = json.load(open(os.path.join(HERE, 'scraper', 'firecrawl_targets.json')))
    last = cache.get('firecrawl:last_run')
    now = time.time()
    if last and now - last < conf['every_hours'] * 3600 - 600 and not os.environ.get('FIRECRAWL_FORCE'):
        raise Skip('not due this hour')
    out, errors = [], []
    for t in conf['targets']:
        seen = set()
        for n in range(1, conf['max_pages_per_target'] + 1):
            url = t['url'] if n == 1 else t['page'].format(n=n)
            try:
                items = scrape(key, url)
            except Exception as e:
                errors.append(str(e)); break
            fresh = 0
            for it in items:
                u = (it.get('url') or '').split('#')[0]
                if not u.startswith('https://') or u in seen:
                    continue
                seen.add(u); fresh += 1
                pt = (it.get('property_type') or '').lower()
                if pt and not any(w in pt for w in ('apart', 'duplex', 'penthouse', 'cobertura', 'flat')):
                    continue
                where = f"{it.get('location') or ''} {it.get('title') or ''}".lower()
                if 'charneca' in where or (where.strip() and not any(w in where for w in conf['near_words']) and t['source'] != 'idealista'):
                    continue  # outside the search area (idealista pages are already parish-scoped)
                price = it.get('price_eur')
                out.append(listing(source=t['source'], source_id=u.rstrip('/').split('/')[-1] or u, url=u,
                                   title=it.get('title') or '', price=int(price) if price else None,
                                   typology=typ(it.get('typology'), it.get('title')), area=it.get('area_m2'),
                                   location=it.get('location'), agency=it.get('agency'),
                                   image=it.get('image_url') if (it.get('image_url') or '').startswith('https://') else None,
                                   approx_location=True))
            if fresh == 0:
                break
    if not out and errors:
        raise RuntimeError('; '.join(errors)[:300])
    cache['firecrawl:last_run'] = now
    if errors:
        print('firecrawl partial errors:', errors)
    return out
