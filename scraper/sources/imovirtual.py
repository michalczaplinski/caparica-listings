from common import *
NAME = 'Imovirtual'
AREAS = ['setubal/almada/costa-da-caparica', 'setubal/almada/caparica-e-trafaria', 'setubal/almada/charneca-de-caparica-e-sobreda']
ROOMS = {2: 'THREE', 3: 'FOUR', 4: 'FIVE'}

def fetch(cfg, cache):
    s = session(); out = []
    rooms = '%5B' + '%2C'.join(ROOMS[t] for t in cfg['typologies'] if t in ROOMS) + '%5D'
    for area in AREAS:
        page = 1
        while True:
            u = f'https://www.imovirtual.com/pt/resultados/comprar/apartamento/{area}?priceMax={cfg["max_price"]}&roomsNumber={rooms}&limit=72&page={page}'
            d = next_data(get(s, u).text)
            sa = d['props']['pageProps']['data']['searchAds']
            for it in sa['items']:
                if not it.get('totalPrice') or not it.get('roomsNumber'):
                    continue  # development blocks
                rn = {'ONE':1,'TWO':2,'THREE':3,'FOUR':4,'FIVE':5,'SIX':6}.get(it['roomsNumber'])
                locs = it['location']['reverseGeocoding']['locations']
                key = f'imovirtual:{it["id"]}'
                coords = cache.get(key)
                if coords is None:
                    try:
                        ad = next_data(get(s, f'https://www.imovirtual.com/pt/anuncio/{it["slug"]}').text)['props']['pageProps']['ad']
                        c = ad['location']['coordinates']; coords = [c['latitude'], c['longitude']]
                        cache[key] = coords
                    except Exception:
                        coords = [None, None]  # try again next run
                street = ((it['location'].get('address') or {}).get('street') or {}).get('name')
                out.append(listing(source=NAME, source_id=str(it['id']), url=f'https://www.imovirtual.com/pt/anuncio/{it["slug"]}',
                    title=it['title'], price=it['totalPrice']['value'], typology=(rn - 1) if rn else typology_from_text(it['title']),
                    area=it.get('areaInSquareMeters'), lat=coords[0], lon=coords[1],
                    location=', '.join(x for x in [street, locs[-1]['name']] if x),
                    agency=(it.get('agency') or {}).get('name') or ('Particular' if it.get('isPrivateOwner') else None),
                    image=(it.get('images') or [{}])[0].get('url'), published=it.get('createdAtFirst'),
                    approx_location=coords[0] is None))
            if page >= sa['pagination']['totalPages']:
                break
            page += 1
    return out
