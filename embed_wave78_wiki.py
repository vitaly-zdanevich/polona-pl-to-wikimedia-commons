'''Embed verified Batch 84 Polona scans into zero/low-image direct-subject Wikipedia articles:
- de:Die Klage des Friedens [first image! 8.1 KB article!] (30 April 1518 Kraków woodcut title page of Erasmus's Querela pacis)
- en:Piano Concerto No. 1 (Chopin) (1833 Paris 63 MP first edition title page dedicated to F. Kalkbrenner)
- de:1. Klavierkonzert (Chopin) (1833 Paris 63 MP first edition title page dedicated to F. Kalkbrenner)
- fr:Concerto pour piano no 1 de Chopin (1833 Paris 63 MP first edition title page dedicated to F. Kalkbrenner)
- en:James Drake (physician) (1707 London first edition title page of Anthropologia Nova Vol. 1)
- en:Henry Suso (1492/93 Venice illuminated incunabulum opening leaf of Horologium aeternae sapientiae)
- de:Heinrich Seuse (1492/93 Venice illuminated incunabulum opening leaf of Horologium aeternae sapientiae)
- de:Friedrich Handtke (1850-1860 162 MP General-Karte vom Asowschen Meere)
- en:Adolf Rzepko (ca. 1880 Warsaw title page of Portefeuille des jeunes pianistes Op. 12 No. 9)

Saves deterministic receipts to `wave78_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave78_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbed:
	'''One strictly direct-subject Wikipedia thumbnail embed.'''

	lang: str
	title: str
	anchor: str
	place_before: bool
	filename: str
	caption: str
	summary: str
	thumb_kw: str = 'thumb'
	file_prefix: str = 'File'


EMBEDS: tuple[WikiEmbed, ...] = (
	WikiEmbed(
		lang='de',
		title='Die Klage des Friedens',
		anchor='== Auszug der Schlusspassage ==',
		place_before=True,
		filename='Erasmus of Rotterdam - Querela pacis undique gentium ejectae profligataeque Renaissance woodcut border (Krakow Hieronim Wietor 30 April 1518 title page, Polona SD XVI.Qu.1652).jpg',
		caption='Titelblatt der Krakauer Ausgabe von Erasmus von Rotterdams \'\'Querela pacis\'\' (Hieronim Wietor, 30. April 1518)',
		summary='Titelblatt einer zeitgenössischen Ausgabe von Erasmus’ Querela pacis (Krakau, 1518) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Piano Concerto No. 1 (Chopin)',
		anchor='==Premiere and critical reception==',
		place_before=False,
		filename='Frederic Chopin - 1er Concerto pour le piano avec accompagnement d orchestre Op. 11 dedicated to F. Kalkbrenner (Paris Maurice Schlesinger 1833 63 MP first edition title page, Polona Mus.III.79.483).jpg',
		caption='Title page of the 1833 Paris first edition of Chopin\'s Piano Concerto No. 1, Op. 11, dedicated to [[Friedrich Kalkbrenner]] (Maurice Schlesinger)',
		summary='Add 1833 Paris first-edition title page of Chopin Piano Concerto No. 1 Op. 11 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='1. Klavierkonzert (Chopin)',
		anchor='== Hintergrund ==',
		place_before=False,
		filename='Frederic Chopin - 1er Concerto pour le piano avec accompagnement d orchestre Op. 11 dedicated to F. Kalkbrenner (Paris Maurice Schlesinger 1833 63 MP first edition title page, Polona Mus.III.79.483).jpg',
		caption='Titelblatt der Pariser Erstausgabe von Chopins 1. Klavierkonzert op. 11, gewidmet [[Friedrich Kalkbrenner]] (Maurice Schlesinger, 1833)',
		summary='Titelblatt der Pariser Erstausgabe von Chopins 1. Klavierkonzert op. 11 (1833) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Concerto pour piano no 1 de Chopin',
		anchor='=== Première et accueil critique ===',
		place_before=False,
		filename='Frederic Chopin - 1er Concerto pour le piano avec accompagnement d orchestre Op. 11 dedicated to F. Kalkbrenner (Paris Maurice Schlesinger 1833 63 MP first edition title page, Polona Mus.III.79.483).jpg',
		caption='Page de titre de la première édition parisienne du Concerto pour piano n° 1 op. 11 de Chopin, dédié à [[Friedrich Kalkbrenner]] (Maurice Schlesinger, 1833)',
		summary='Ajout de la page de titre de la première édition parisienne du Concerto n° 1 op. 11 de Chopin (1833, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='James Drake (physician)',
		anchor='===Medical works===',
		place_before=False,
		filename='James Drake - Anthropologia Nova or A New System of Anatomy Vol. 1 (London Sam. Smith and Benj. Walford 1707 first edition title page, Polona SD XVIII.2.17081).jpg',
		caption='Title page of the first edition of James Drake\'s \'\'Anthropologia Nova; or, A New System of Anatomy\'\', Vol. 1 (London, 1707)',
		summary='Add 1707 London first-edition title page of James Drake\'s Anthropologia Nova (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Henry Suso',
		anchor='==Writings==',
		place_before=False,
		filename='Henry Suso - Horologium aeternae sapientiae illuminated rubricated leaf (Venice Petrus de Quarengiis 24 January 1492-1493 incunabulum, Polona SD Inc.Qu.416).jpg',
		caption='Opening leaf of the 1492/1493 Venetian incunabulum edition of Henry Suso\'s \'\'Horologium aeternae sapientiae\'\' (Petrus de Quarengiis)',
		summary='Add 1492/1493 Venetian incunabulum leaf of Henry Suso\'s Horologium aeternae sapientiae (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Heinrich Seuse',
		anchor='=== Das \'\'„Büchlein der ewigen Weisheit“\'\' ===',
		place_before=False,
		filename='Henry Suso - Horologium aeternae sapientiae illuminated rubricated leaf (Venice Petrus de Quarengiis 24 January 1492-1493 incunabulum, Polona SD Inc.Qu.416).jpg',
		caption='Anfangsseite der Venezianer Inkunabelausgabe von Heinrich Seuses \'\'Horologium aeternae sapientiae\'\' (Petrus de Quarengiis, 1492/1493)',
		summary='Inkunabelseite der Venezianer Ausgabe von Seuses Horologium aeternae sapientiae (1492/1493) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Friedrich Handtke',
		anchor='== Werke ==',
		place_before=False,
		filename='Friedrich Handtke - General-Karte vom Asowschen Meere Sea of Azov Kerch Strait and Crimea 162 MP map (Glogow C. Flemming 1850-1860, Polona ZZK 9 524).jpg',
		caption='Friedrich Handtkes \'\'General-Karte vom Asowschen Meere\'\' (Glogau, C. Flemming, um 1850–1860)',
		summary='Friedrich Handtkes General-Karte vom Asowschen Meere (Glogau, um 1850-1860) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Adolf Rzepko',
		anchor='==References==',
		place_before=True,
		filename='Adolf Rzepko after Stanislaw Moniuszko - Portefeuille des jeunes pianistes Op. 12 No. 9 Rokiczana (Warsaw Gebethner and Wolff ca. 1880 30 MP cover, Polona Mus.III.71.174-9).jpg',
		caption='Title page of Adolf Rzepko\'s \'\'Portefeuille des jeunes pianistes\'\' Op. 12 No. 9 on Stanisław Moniuszko\'s \'\'Rokiczana\'\' (Warsaw: Gebethner & Wolff, ca. 1880)',
		summary='Add ca. 1880 Warsaw title page of Adolf Rzepko\'s Portefeuille des jeunes pianistes Op. 12 No. 9 (Polona.pl / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Apply Wave 78 Wikipedia thumbnail embeds and write deterministic receipts.'''
	receipts: list[dict[str, Any]] = []
	sites: dict[str, Any] = {}
	for emb in EMBEDS:
		if emb.lang not in sites:
			sites[emb.lang] = pywikibot.Site(emb.lang, 'wikipedia')
		page = pywikibot.Page(sites[emb.lang], emb.title)
		if not page.exists():
			raise RuntimeError(f'Page does not exist: {emb.lang}:{emb.title}')
		if page.isRedirectPage():
			raise RuntimeError(f'Page is redirect: {emb.lang}:{emb.title} -> {page.getRedirectTarget().title()}')
		text = page.text
		if emb.filename in text:
			print(f'SKIP already embedded: {emb.lang}:{emb.title}', flush=True)
			receipts.append({
				'lang': emb.lang,
				'title': emb.title,
				'filename': emb.filename,
				'status': 'already_present',
			})
			continue
		if emb.anchor not in text:
			raise RuntimeError(f'Anchor not found in {emb.lang}:{emb.title}: {emb.anchor!r}')
		snippet = f'[[{emb.file_prefix}:{emb.filename}|{emb.thumb_kw}|{emb.caption}]]'
		if emb.place_before:
			new_text = text.replace(emb.anchor, f'{snippet}\n\n{emb.anchor}', 1)
		else:
			new_text = text.replace(emb.anchor, f'{emb.anchor}\n{snippet}', 1)
		page.text = new_text
		page.save(summary=emb.summary, minor=False)
		rev_id = page.latest_revision_id
		print(f'EMBEDDED {emb.lang}:{emb.title} rev={rev_id}', flush=True)
		receipts.append({
			'lang': emb.lang,
			'title': emb.title,
			'filename': emb.filename,
			'revision_id': rev_id,
			'diff_url': f'https://{emb.lang}.wikipedia.org/w/index.php?diff={rev_id}',
			'status': 'embedded',
		})
		time.sleep(2.0)
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	print(f'WAVE 78 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
