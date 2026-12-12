import math, re, time, json, os, requests

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'

import random

def session():
    s = requests.Session()
    s.headers.update({'User-Agent': UA, 'Accept-Language': 'pt-PT,pt;q=0.9,en;q=0.8',
                      'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'})
    s._last = 0.0
    return s

def get(s, url, tries=4, gap=1.5, **kw):
    """GET with a polite gap between requests and longer back-off when a site pushes back."""
    last = None
    for i in range(tries):
        wait = s._last + gap + random.random() - time.time()
        if wait > 0:
            time.sleep(wait)
        try:
            r = s.get(url, timeout=40, **kw)
            s._last = time.time()
            if r.status_code == 200:
                return r
            last = f'HTTP {r.status_code}'
            if r.status_code == 404:
                break
            time.sleep((20 if r.status_code in (403, 429) else 4) * (i + 1))
        except Exception as e:
            s._last = time.time()
            last = str(e)
            time.sleep(4 * (i + 1))
    raise RuntimeError(f'GET {url} failed: {last}')

def next_data(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    return json.loads(m.group(1)) if m else None

def haversine_km(a, b, c, d):
    if None in (a, b, c, d):
        return None
    p = math.pi / 180
    x = 0.5 - math.cos((c - a) * p) / 2 + math.cos(a * p) * math.cos(c * p) * (1 - math.cos((d - b) * p)) / 2
    return 12742 * math.asin(math.sqrt(x))

def bbox(lat, lon, km):
    dlat = km / 111.0
    dlon = km / (111.0 * math.cos(math.radians(lat)))
    return lat + dlat, lon - dlon, lat - dlat, lon + dlon  # north, west, south, east

def typology_from_text(t):
    m = re.search(r'\bT\s?(\d)\b', t or '', re.I)
    return int(m.group(1)) if m else None

def listing(**kw):
    base = dict(source=None, source_id=None, url=None, title=None, price=None, typology=None, area=None,
                lat=None, lon=None, location=None, agency=None, image=None, published=None, approx_location=False)
    base.update(kw)
    return base
