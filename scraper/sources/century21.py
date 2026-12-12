from common import *
import html as htmllib
NAME = 'Century 21'


def parse_detail(h):
    title = re.search(r'<meta property="og:title" content="([^"]*)"', h)
    title = htmllib.unescape(title.group(1)) if title else None
    img = re.search(r'<meta property="og:image" content="([^"]*)"', h)

    def field(label):
        m = re.search(r'>' + label + r'</p><p class="[^"]*">([^<]*)(?:<!-- -->)?', h)
        return htmllib.unescape(m.group(1)).strip() if m else None
    area = field('Área útil') or field('Área bruta')
    try:
        area = float(area.replace(',', '.')) if area else None
    except ValueError:
        area = None
    typ = field('Tipologia')
    t = typology_from_text(typ) if typ else typology_from_text(title)
    kind = field('Tipo de imóvel') or ''
    txt = (kind + ' ' + (title or '')).lower()
    other = re.search(r'moradia|vivenda|terreno|loja|armaz|escrit|restaurante|garagem|quinta|pr[ée]dio|lote|herdade|com[ée]rcio', txt)
    is_apt = 'apartamento' in txt or 'duplex' in txt or (t is not None and not other)
    return dict(title=title, area=area, typology=t, image=img.group(1) if img else None, is_apartment=is_apt)


def fetch(cfg, cache):
    s = session(); out = []
    j = get(s, 'https://www.century21.pt/api/properties/density?addresses=1503&ad_type=sell').json()
    for p in j['data']:
        d = haversine_km(cfg['center'][0], cfg['center'][1], p['lat'], p['lng'])
        if d is None or d > cfg['radius_km'] or p.get('price_hidden') or not p.get('price') or p['price'] > cfg['max_price']:
            continue
        key = f'c21:{p["reference"]}'
        det = cache.get(key)
        if det is None:
            try:
                det = parse_detail(get(s, f'https://www.century21.pt/comprar/{p["reference"]}').text)
            except Exception:
                continue  # try again next run
            cache[key] = det
        if not det.get('is_apartment'):
            continue
        out.append(listing(source=NAME, source_id=p['reference'], url=f'https://www.century21.pt/comprar/{p["reference"]}',
                           title=det['title'], price=p['price'], typology=det['typology'], area=det['area'],
                           lat=p['lat'], lon=p['lng'], agency='Century 21', image=det['image']))
    return out
