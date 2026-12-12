import requests, re, json, sys
S=requests.Session(); S.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36','Accept-Language':'pt-PT,pt;q=0.9'})
out=open('out/dev.txt','w')
def log(*a):
    s=' '.join(str(x) for x in a); print(s); out.write(s+'\n')
def nd(h):
    m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',h,re.S); return json.loads(m.group(1)) if m else None
# imovirtual
for u in ['https://www.imovirtual.com/pt/resultados/comprar/apartamento/setubal/almada/costa-da-caparica?priceMax=420000',
          'https://www.imovirtual.com/pt/resultados/comprar/apartamento/setubal/almada/costa-da-caparica?priceMax=420000&roomsNumber=%5BTHREE%2CFOUR%2CFIVE%5D&limit=72',
          'https://www.imovirtual.com/pt/resultados/comprar/apartamento/setubal/almada/caparica-e-trafaria?priceMax=420000&roomsNumber=%5BTHREE%2CFOUR%2CFIVE%5D&limit=72']:
    r=S.get(u,timeout=30); d=nd(r.text); sa=d['props']['pageProps']['data']['searchAds']
    log('IMO',r.status_code,sa['pagination'],len(sa['items']),max([i['totalPrice']['value'] for i in sa['items'] if i.get('totalPrice')] or [0]),u)
# imovirtual detail coords
r=S.get('https://www.imovirtual.com/pt/anuncio/apartamento-t3-totalmente-remodelado-a-estrear-costa-da-caparica-ID1hXfe',timeout=30); d=nd(r.text)
ad=d['props']['pageProps'].get('ad',{}); log('IMODETAIL', json.dumps(ad.get('location'),ensure_ascii=False)[:800])
# supercasa
for u in ['https://supercasa.pt/comprar-apartamentos/almada/costa-da-caparica/com-t2,t3,t4,preco-max-420000',
          'https://supercasa.pt/comprar-casas/almada/costa-da-caparica/com-t2,t3,t4,preco-max-420000',
          'https://supercasa.pt/comprar-apartamentos/almada/costa-da-caparica/com-t2,t3,t4',
          'https://supercasa.pt/comprar-apartamentos/almada/caparica-e-trafaria/com-t2,t3,t4']:
    r=S.get(u,timeout=30); n=re.search(r'(\d[\d\.]*)\s*an[úu]ncios',r.text); prices=[float(x) for x in re.findall(r'"price":(\d+\.\d+),"priceCurrency"',r.text)]
    log('SC',r.status_code,n and n.group(1),len(prices),max(prices or [0]),u)
r=S.get('https://supercasa.pt/venda-apartamento-t2-almada/i2209643',timeout=30)
for k in ['latitude','"lat"','Latitude','data-lat','geo']:
    i=r.text.find(k); log('SCDET',k, r.text[i-50:i+150].replace('\n',' ') if i>0 else None)
# casa sapo
for u in ['https://casa.sapo.pt/comprar-apartamentos/costa-da-caparica-almada/','https://casa.sapo.pt/comprar-apartamentos/almada/costa-da-caparica/',
          'https://casa.sapo.pt/comprar-apartamentos/t2-ate-t4/almada/','https://casa.sapo.pt/comprar-apartamentos/almada/?lp=420000',
          'https://casa.sapo.pt/comprar-apartamentos/ate-420000-euros/almada/','https://casa.sapo.pt/comprar-apartamentos/t2/almada/']:
    r=S.get(u,timeout=30); t=re.search(r'<title>(.*?)</title>',r.text,re.S); log('SAPO',r.status_code,t and t.group(1)[:100],u)
# remax
body={"filters":[{"field":"businessTypeID","operationType":"int","operator":"=","value":"1","label":"buy"},{"field":"listingClassID","operationType":"int","operator":"=","value":"1"},{"field":"coordinates","operator":"Range","operationType":"coordinates","value":"38.672;-9.272;38.616;-9.200"}],"pageNumber":1,"pageSize":100,"sort":["-PublishDate"],"searchValue":"","precision":14}
r=S.post('https://remax.pt/api/Listing/PaginatedMultiMatchSearchWithGeoHash',json=body,timeout=30); j=r.json()
log('REMAX',r.status_code,j.get('total'),len(j.get('results',[])))
if j.get('results'):
    x=j['results'][0]; log('REMAXKEYS',sorted(x.keys()))
    log('REMAXEX',{k:x.get(k) for k in ['id','listingTitle','descriptionTags','listingPrice','typologyID','numberOfBedrooms','totalArea','livingArea','latitude','longitude','address','regionName3','listingTypeID','listingPictures','officeName','publishDate']})
# era - find payload keys from JS
h=S.get('https://www.era.pt/comprar',timeout=30).text
srcs=re.findall(r'<script[^>]+src="([^"]+)"',h); log('ERA scripts',len(srcs))
keys=set()
for s in srcs:
    if s.startswith('/'): s='https://www.era.pt'+s
    if 'era.pt' not in s: continue
    try: js=S.get(s,timeout=30).text
    except: continue
    for m in re.finditer(r'businessTypeId',js):
        seg=js[max(0,m.start()-1500):m.start()+1500]; keys|=set(re.findall(r'\b([a-z][A-Za-z]{3,30})\s*:',seg))
log('ERAKEYS',sorted(keys))
for extra in [{},{"districtId":"15"},{"district":"15"},{"districts":["15"]},{"countyId":"1503"},{"counties":["1503"]},{"localizations":["15"]},{"location":"Costa da Caparica"},{"text":"Costa da Caparica"}]:
    b={"page":1,"businessTypeId":[1],"propertiesTypeId":[1],"onlyDevelopments":False,"order":3,"isResidential":True,"nonResidential":False}; b.update(extra)
    try:
        r=S.post('https://www.era.pt/API/ServicesModule/Property/CountProperties',json=b,timeout=30); log('ERACOUNT',extra,r.status_code,r.text[:60])
    except Exception as e: log('ERACOUNT',extra,'ERR',e)
# kw
q=open('probe/kwq.txt').read()
for v in [{"business_id":[1],"type_id":[2],"municipality_id":[1503],"limit":50},{"business_id":[1],"type_id":[2],"parish_id":[150305],"limit":50}]:
    r=S.post('https://api.web.soukwportugal.pt/graphql',json={"query":q,"variables":v},timeout=30,headers={'Origin':'https://www.kwportugal.pt','Referer':'https://www.kwportugal.pt/'})
    try:
        j=r.json(); d=j['data']['propertiesPaginated']; log('KW',v,len(d['data']),[ (x['parish'] or {}).get('name') for x in d['data'][:10]], json.dumps({k:v2 for k,v2 in d.items() if k!='data'})[:300])
        if d['data']: x=d['data'][0]; log('KWEX',{k:x.get(k) for k in ['id','reference','title','price','total_area','number_of_rooms','typology_name','address','property_type','parish','lat','latitude']})
    except Exception as e: log('KW ERR',r.status_code,r.text[:500])
# c21
r=S.get('https://www.century21.pt/api/properties/density?addresses=1503&ad_type=sell',timeout=30); j=r.json(); log('C21',r.status_code,len(j['data']))
r=S.get('https://www.century21.pt/comprar/0739-04722',timeout=30); h=r.text
for k in ['ld+json','"rooms"','typology','area','Tipologia','Área útil']:
    i=h.find(k); log('C21DET',k,h[i-100:i+300].replace('\n',' ') if i>0 else None)
