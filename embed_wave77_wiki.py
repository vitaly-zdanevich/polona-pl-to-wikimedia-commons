'''Embed verified Batch 83 Polona scans (plus 1 existing high-res Commons scan skipped during
deduplication) into low-image direct-subject Wikipedia articles:
- en:Teofil Żebrawski (1833 Kraków 216 MP map of the Free City of Kraków)
- en:Peter Lacy (1772 Lyon 116 MP plan of the 1736 Siege of Azov under Field Marshal Peter Lacy)
- de:Peter von Lacy (1772 Lyon 116 MP plan of the 1736 Siege of Azov under Field Marshal Peter Lacy)
- en:De Constantia (1649 Kraków Polish translation title page of Lipsius's De Constantia)
- pl:Pierre Ricaud de Tirregaille (existing high-res Commons scan of his 1762 Warsaw city plan!)
- de:Michał Stachowicz (1801-1825 engraving of Kraków Old Town Hall before its 1820 demolition)
- en:Szymon Okolski (1649 Kraków title page of Praeco Divini Verbi B. Albertus Magnus)

Saves deterministic receipts to `wave77_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave77_wiki_receipts.json')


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
		lang='en',
		title='Teofil Żebrawski',
		anchor='==Notable works==',
		place_before=False,
		filename='Teofil Zebrawski - Karta Okregu Wolnego Miasta Krakowa Carte du territoire de la ville libre de Cracovie (Krakow D. E. Friedlein 1833 216 MP map, Polona ZZK 16 136).jpg',
		caption='Teofil Żebrawski\'s bilingual Polish-French map of the [[Free City of Kraków]] (\'\'Karta Okręgu Wolnego Miasta Krakowa\'\', 1833)',
		summary='Add Teofil Zebrawski\'s 1833 map of the Free City of Krakow (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Peter Lacy',
		anchor='=== Service under Empress Anna ===',
		place_before=False,
		filename='Plan de la ville d Asof siege and capture of Azov by Russian Army under Field Marshal Peter Lacy in 1736 (Lyon Jean-Marie Bruyset 1772 116 MP map, Polona ZZK 1 390).jpg',
		caption='1772 Lyon military plan depicting the 1736 siege and capture of [[Azov]] by the Russian Army under Field Marshal Peter Lacy',
		summary='Add 1772 military plan of Field Marshal Peter Lacy\'s 1736 Siege of Azov (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Peter von Lacy',
		anchor='== Im Dienst von Kaiserin Anna ==',
		place_before=False,
		filename='Plan de la ville d Asof siege and capture of Azov by Russian Army under Field Marshal Peter Lacy in 1736 (Lyon Jean-Marie Bruyset 1772 116 MP map, Polona ZZK 1 390).jpg',
		caption='Plan der Belagerung und Einnahme von Asow durch die russische Armee unter Feldmarschall Peter von Lacy im Jahr 1736 (Lyon, 1772)',
		summary='Belagerungsplan von Asow 1736 unter Peter von Lacy (1772) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='De Constantia',
		anchor='==Legacy==',
		place_before=False,
		filename='Justus Lipsius translated by Janusz Piotrowicz - O stalosci ksiag dwoie De Constantia in Polish (Krakow Lukasz Kupisz 1649 title page, Polona SD W.1.1731).jpg',
		caption='Title page of the 1649 Kraków Polish edition of \'\'De Constantia\'\' (\'\'O stałości ksiąg dwoie\'\', translated by Janusz Piotrowicz)',
		summary='Add 1649 Krakow Polish translation title page of Justus Lipsius\'s De Constantia (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='pl',
		title='Pierre Ricaud de Tirregaille',
		anchor='== Dzieła (wybór) ==',
		place_before=False,
		filename='Plan de la ville de Varsovie 1762 (3741636).jpg',
		caption='Słynny plan Warszawy Pierre’a Ricaud de Tirregaille’a z 1762 roku (\'\'Plan de la ville de Varsovie\'\')',
		summary='Dodano plan Warszawy Pierre’a Ricaud de Tirregaille’a z 1762 roku (Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Michał Stachowicz',
		anchor='=== Karriere und Werk ===',
		place_before=False,
		filename='Michal Stachowicz - Old Town Hall and Cloth Hall on Main Market Square in Krakow (Krakow 1801-1825 print, Polona G.3980).jpg',
		caption='Stich von Michał Stachowicz mit dem alten Krakauer Rathaus (1820 abgerissen) und den Tuchhallen am Hauptmarkt (1801–1825)',
		summary='Stich von Michał Stachowicz mit dem Krakauer Rathaus und den Tuchhallen ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Szymon Okolski',
		anchor='== Published works ==',
		place_before=False,
		filename='Szymon Okolski - Praeco Divini Verbi B. Albertus Magnus red-and-black title page (Krakow Lukasz Kupisz 1649, Polona SD XVII.3.4675).jpg',
		caption='Title page of Szymon Okolski\'s \'\'Praeco Divini Verbi B. Albertus Magnus\'\' (Kraków: Łukasz Kupisz, 1649)',
		summary='Add 1649 Krakow title page of Szymon Okolski\'s Praeco Divini Verbi B. Albertus Magnus (Polona.pl / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Apply Wave 77 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 77 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
