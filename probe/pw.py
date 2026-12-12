import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(locale='pt-PT', user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36')
        for line in open('probe/urls.txt'):
            name, url = line.split()
            pg = await ctx.new_page()
            try:
                r = await pg.goto(url, timeout=45000, wait_until='domcontentloaded')
                await pg.wait_for_timeout(5000)
                html = await pg.content()
                open(f'out/{name}.pw.html','w').write(html)
                msg = f'{name} pw={r.status if r else None} size={len(html)} title={await pg.title()}'
            except Exception as e:
                msg = f'{name} pw=ERR {e}'[:300]
            print(msg); open('out/summary.txt','a').write(msg+'\n')
            await pg.close()
        await b.close()
asyncio.run(main())
