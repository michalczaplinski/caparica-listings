# Flats near Costa da Caparica

An hourly scraper and a static dashboard for flats for sale around Costa da Caparica.

- **Sources:** Imovirtual (covers most local agencies, e.g. ERA Caparica, Viver nas Ondas), RE/MAX, Century 21; idealista, Trovit and Supercasa through Firecrawl (every 3 hours, needs the FIRECRAWL_API_KEY secret).
- **Not covered:** ERA and KW Portugal own sites (their listings mostly appear on Imovirtual).
- **Dashboard:** `docs/index.html`, served by GitHub Pages from the `/docs` folder of `main`.
- **Refresh:** `.github/workflows/scrape.yml` runs every hour at :33.
- **Alerts:** every new flat opens a GitHub issue that mentions the repo owner, so GitHub notifies you by email and in the app.
- **Health:** `.github/workflows/check-sources.yml` checks every source each morning and fails loudly if a site changes.
- **Duplicates:** listings from different sites are merged when the rooms match, prices are within 5%, areas within 4% and the pins within 500 m (stricter when a site gives no coordinates).

## Search criteria

The criteria are read from the repository secret `SEARCH_CONFIG`, so they stay private:

```json
{"center_name": "Costa da Caparica", "center": [38.6446, -9.2356], "radius_km": 3, "max_price": MAX_PRICE_IN_EUROS, "typologies": [2, 3, 4]}
```

Change the secret to change the search. The next hourly run uses it.
