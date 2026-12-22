# Polona.pl to Wikimedia Commons

[![CI](https://github.com/vitaly-zdanevich/polona-pl-to-wikimedia-commons/actions/workflows/ci.yml/badge.svg)](https://github.com/vitaly-zdanevich/polona-pl-to-wikimedia-commons/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Cultural preservation tools for discovering, legally verifying, deduplicating, archiving, and uploading high-resolution public-domain materials from the [National Library of Poland digital library (`polona.pl`)](https://polona.pl) via the Polona v2 API and IIIF Image API v3 to Wikimedia Commons, with Wikidata linking and Wikipedia integration.

- **Wikimedia Commons source category:** [`Category:Files from Polona`](https://commons.wikimedia.org/wiki/Category:Files_from_Polona) (via `{{Polona}}`)

## Architecture & Key Rules

- **Polona v2 API + IIIF v3 client ([`polona_client.py`](polona_client.py)):** Queries `POST /api/search-service/search/simple` with native `keywordFilters` (`license: ["Domena Publiczna"]`, `category`, `language`) and `temporalFilters` (`dates` ISO range), fetches full object metadata and scan lists from `GET /api/library-object-query/digital-objects/{uuid}`, and downloads archival full-resolution scans via IIIF v3 (`/full/max/0/default.jpg`).
- **Dual-jurisdiction legal gate ([`rights.py`](rights.py)):** Never trusts Polona's EU/Polish `"Domena Publiczna"` label alone — requires explicit visual 2D verification and public-domain status in **both** Poland/EU (`life+70` or `PD-anon-70-EU` or `PD-Poland` no-notice photographs `<= 1993`) **and** the **United States** (`published <= 1930`, or `death_year <= 1945` / anonymous Polish `<= 1945` already PD in Poland on the 1 January 1996 URAA date, or `>120` years old).
- **Five-layer pre-upload Commons deduplication ([`commons_dedup.py`](commons_dedup.py)):** Checks Polona v2 UUID, legacy Polona numeric ID, library call number / shelfmark (`Sygnatura`), exact SHA-1 (`allimages`), and cached 64-bit perceptual dHash against existing Wikimedia Commons files before uploading. When an existing high-resolution copy is already on Commons, skips re-uploading while allowing reuse in related Wikipedia articles.
- **Multilingual Wikimedia Commons metadata ([`commons_ops.py`](commons_ops.py)):** Emits `{{Information}}` / `{{Artwork}}` with English, Belarusian, and Polish descriptions, `{{Polona|id=...|url=...}}`, `{{Institution:National Library, Warsaw}}`, call numbers, verified non-redirect categories, and pixel dimensions in upload summaries.
- **Wikidata linking ([`wikidata_ops.py`](wikidata_ops.py)):** Links strictly direct-subject `P18=0` items with `P854` Polona source URLs and manages `P373` / `commonswiki` sitelinks for periodical categories.

## Usage

Run unit tests with coverage:

```bash
pytest -v --cov=polona_client --cov=rights --cov=commons_ops --cov=commons_dedup --cov=wikidata_ops --cov-report=term-missing
```

## License

Licensed under the [MIT License](LICENSE).

## Related Documentation

- [Polona.pl — Digital Library of the National Library of Poland](https://polona.pl/)
- [IIIF Image API 3.0 Specification](https://iiif.io/api/image/3.0/)
- [Wikimedia Commons: `Category:Files from Polona`](https://commons.wikimedia.org/wiki/Category:Files_from_Polona)
- [Wikimedia Commons: `Template:Polona`](https://commons.wikimedia.org/wiki/Template:Polona)
- [Wikimedia Commons: Copyright rules by territory/Poland](https://commons.wikimedia.org/wiki/Commons:Copyright_rules_by_territory/Poland)
- [Wikimedia Commons: Copyright rules by territory/Belarus](https://commons.wikimedia.org/wiki/Commons:Copyright_rules_by_territory/Belarus)
- [Wikimedia Commons: Licensing](https://commons.wikimedia.org/wiki/Commons:Licensing)
- [Pywikibot Documentation](https://doc.wikimedia.org/pywikibot/stable/)
