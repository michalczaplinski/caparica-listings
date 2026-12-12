import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(locale='pt-PT', user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36')
        for line in open('probe/urls2.txt'):
            name, url = line.split()
            pg = await ctx.new_page(); caps=[]
            async def on_resp(r, caps=caps):
                try:
                    ct=r.headers.get('content-type','')
                    if 'json' in ct and r.request.resource_type in ('xhr','fetch'):
                        body=await r.text()
                        caps.append({'url':r.url,'method':r.request.method,'post':r.request.post_data,'status':r.status,'len':len(body),'body':body[:6000]})
                except Exception as e: pass
            pg.on('response', on_resp)
            try:
                r = await pg.goto(url, timeout=60000, wait_until='domcontentloaded')
                await pg.wait_for_timeout(8000)
                html = await pg.content(); open(f'out/{name}.html','w').write(html)
                msg=f'{name} {r.status if r else None} {len(html)} {await pg.title()} final={pg.url}'
            except Exception as e: msg=f'{name} ERR {e}'[:300]
            json.dump(caps, open(f'out/{name}.xhr.json','w'), ensure_ascii=False, indent=1)
            print(msg, 'xhr', len(caps)); open('out/summary.txt','a').write(msg+f' xhr={len(caps)}\n')
            await pg.close()
        await b.close()
asyncio.run(main())
