from common import *
NAME = 'Supercasa'
# Supercasa search pages are parish-scoped and list items carry no coordinates,
# so these listings are marked approx_location and kept only for nearby parishes.
AREAS = ['almada/costa-da-caparica']


def fetch(cfg, cache):
    s = session(); out = []; seen = set()
    for area in AREAS:
        for page in range(1, 30):
            u = f'https://supercasa.pt/comprar-casas/{area}' + (f'/pagina-{page}' if page > 1 else '')
            h = get(s, u).text
            items = re.findall(r'\{"@type":"ListItem","position":\d+,"item":(\{"@type":"RealEstateListing".*?\]\})\}', h)
            new = 0
            for raw in items:
                try:
                    it = json.loads(raw)
                except ValueError:
                    continue
                url = it['url']
                if url in seen:
                    continue
                seen.add(url); new += 1
                off = it['offers'][0]; acc = off['itemOffered']
                if '/venda-apartamento' not in url:
                    continue
                price = off.get('price')
                out.append(listing(source=NAME, source_id=str(acc.get('identifier')), url=url,
                                   title=f'Apartamento T{acc.get("numberOfBedrooms")} em Costa da Caparica',
                                   price=price, typology=acc.get('numberOfBedrooms'),
                                   area=(acc.get('floorSize') or {}).get('value'),
                                   location='Costa da Caparica', published=off.get('availabilityStarts'),
                                   approx_location=True))
            if new == 0:
                break
    return out
