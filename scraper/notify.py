"""Prints a GitHub issue (title line, blank line, body) for flats first seen in this run.
Exits 1 when there is nothing new, so the workflow skips the issue."""
import json, os, sys
try:
    new = json.load(open('out/new.json'))
except FileNotFoundError:
    sys.exit(1)
if not new:
    sys.exit(1)
owner = os.environ.get('GITHUB_REPOSITORY_OWNER', '')
pages = f"https://{owner}.github.io/{os.environ.get('GITHUB_REPOSITORY', '/').split('/')[1]}/" if owner else ''
n = len(new)
print(f"{n} new flat{'s' if n != 1 else ''} near Costa da Caparica")
print()
lines = []
for g in sorted(new, key=lambda g: g['price']):
    ppm = f", {g['price_per_m2']:,} €/m²" if g.get('price_per_m2') else ''
    area = f", {g['area']:g} m²" if g.get('area') else ''
    dist = f", {g['distance_km']} km" if g.get('distance_km') is not None else ''
    links = ' · '.join(f"[{m['source']}]({m['url']})" for m in g['members'])
    lines.append(f"- **T{g['typology']} · {g['price']:,} €**{area}{ppm}{dist}: {g['title']} ({links})")
print('\n'.join(lines))
if pages:
    print(f"\n[Open the dashboard]({pages})")
if owner:
    print(f"\n@{owner}")
