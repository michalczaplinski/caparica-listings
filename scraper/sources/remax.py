from common import *
NAME = 'RE/MAX'

def fetch(cfg, cache):
    s = session(); out = []
    n, w, so, e = bbox(cfg['center'][0], cfg['center'][1], cfg['radius_km'])
    page = 1
    while True:
        body = {"filters": [
            {"field": "businessTypeID", "operationType": "int", "operator": "=", "value": "1", "label": "buy"},
            {"field": "listingClassID", "operationType": "int", "operator": "=", "value": "1"},
            {"field": "coordinates", "operator": "Range", "operationType": "coordinates", "value": f"{n};{w};{so};{e}"}],
            "pageNumber": page, "pageSize": 100, "sort": ["-PublishDate"], "searchValue": "", "precision": 14}
        r = s.post('https://remax.pt/api/Listing/PaginatedMultiMatchSearchWithGeoHash', json=body, timeout=40)
        r.raise_for_status(); j = r.json()
        for x in j['results']:
            tags = x.get('descriptionTags') or ''
            if 'apartamento' not in tags or x.get('isSold'):
                continue
            pics = x.get('listingPictures') or []
            out.append(listing(source=NAME, source_id=x['listingTitle'], url=f'https://remax.pt/pt/imoveis/{tags}/{x["listingTitle"]}',
                title=tags.replace('-', ' ').capitalize(), price=x.get('listingPrice'), typology=x.get('numberOfBedrooms'),
                area=x.get('livingArea') or x.get('totalArea'), lat=x.get('latitude'), lon=x.get('longitude'),
                location=', '.join(v for v in [(x.get('address') or '').strip(' ,'), x.get('regionName3')] if v),
                agency='RE/MAX ' + (x.get('officeName') or '').strip() if x.get('officeName') else 'RE/MAX',
                image=f'https://i.maxwork.pt/l-view/{pics[0]}' if pics else None, published=x.get('publishDate')))
        if not j.get('hasNextPage'):
            break
        page += 1
    return out
