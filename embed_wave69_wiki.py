'''Embed verified Batch 75 Polona scans (plus existing high-res Commons scan for Kasper Drużbicki after duplicate skip) into zero/low-image direct-subject Wikipedia articles:
- en:Adam Schröter [first image!] (1564 Kraków first edition title page of Regni Poloniae Salinarum Vieliciensium Descriptio)
- be:Аляксандр Гваньіні (1578 Kraków first edition woodcut title page of Sarmatiae Europeae descriptio)
- be-tarask:Аляксандар Гваньіні (1578 Kraków first edition woodcut title page of Sarmatiae Europeae descriptio)
- en:Sigismund von Herberstein (1571 Basel Officina Oporiniana title page of Rerum Moscoviticarum commentarii)
- en:Kasper Drużbicki (existing 4245x5074 Commons scan of 1699 Kalisz Observationes Horarum Canonicarum)
- de:Jérôme Lalande (1769 Venice/Paris first edition title page of Voyage d'un François en Italie Vol. 6)

Saves deterministic receipts to `wave69_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave69_wiki_receipts.json')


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
		title='Adam Schröter',
		anchor='==Selected works==',
		place_before=False,
		filename='Adam Schroter - Regni Poloniae Salinarum Vieliciensium Descriptio Carmine Elegiaco Wieliczka Salt Mine (Krakow Maciej Wirzbieta 1564 first edition title page, Polona BJ St. Dr. Cim. 4632).jpg',
		caption='Title page of Adam Schröter\'s 1564 Kraków first edition \'\'Regni Poloniae Salinarum Vieliciensium Descriptio\'\' describing the Wieliczka Salt Mine (Maciej Wirzbięta)',
		summary='Add 1564 Kraków first edition title page of Adam Schröter\'s Wieliczka Salt Mine poem (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='be',
		title='Аляксандр Гваньіні',
		anchor='=== Гістарычныя працы ===',
		place_before=False,
		filename='Alessandro Guagnini - Sarmatiae Europeae descriptio Poland Lithuania Belarus Samogitia and Ruthenia (Krakow Maciej Wirzbieta 1578 first edition woodcut title page, Polona SD XVI.F.196).jpg',
		caption='Тытульны ліст першага кракаўскага выдання хронікі Аляксандра Гваньіні \'\'Sarmatiae Europeae descriptio\'\' (Мацей Віржбента, 1578)',
		summary='Дададзены тытульны ліст першага выдання Sarmatiae Europeae descriptio (Кракаў, 1578) (Polona.pl / Wikimedia Commons)',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='be-tarask',
		title='Аляксандар Гваньіні',
		anchor='== Творчасьць ==',
		place_before=False,
		filename='Alessandro Guagnini - Sarmatiae Europeae descriptio Poland Lithuania Belarus Samogitia and Ruthenia (Krakow Maciej Wirzbieta 1578 first edition woodcut title page, Polona SD XVI.F.196).jpg',
		caption='Тытульны аркуш першага кракаўскага выданьня хронікі Аляксандра Гваньіні \'\'Sarmatiae Europeae descriptio\'\' (Мацей Віржбента, 1578)',
		summary='Дададзены тытульны аркуш першага выданьня Sarmatiae Europeae descriptio (Кракаў, 1578) (Polona.pl / Wikimedia Commons)',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='en',
		title='Sigismund von Herberstein',
		anchor='==Writing on Russia==',
		place_before=False,
		filename='Sigismund von Herberstein - Rerum Moscoviticarum commentarii (Basel Officina Oporiniana March 1571 title page, Polona SD XVI.F.134 adl.).jpg',
		caption='Title page of the 1571 Basel edition of Sigismund von Herberstein\'s \'\'Rerum Moscoviticarum commentarii\'\' (Officina Oporiniana)',
		summary='Add 1571 Basel title page of Sigismund von Herberstein\'s Rerum Moscoviticarum commentarii (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Kasper Drużbicki',
		anchor='==Works==',
		place_before=False,
		filename='Observationes Horarum Canonicarum - Ad illas devote recitandas Conscriptae 1699 (119723940).jpg',
		caption='Title page of the 1699 Kalisz Jesuit Press edition of Kasper Drużbicki\'s \'\'Observationes Horarum Canonicarum\'\'',
		summary='Add 1699 Kalisz title page of Kasper Drużbicki\'s Observationes Horarum Canonicarum (Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Jérôme Lalande',
		anchor='== Schriften (Auswahl) ==',
		place_before=False,
		filename='Jerome Lalande - Voyage d un Francois en Italie fait dans les annees 1765 et 1766 Vol. 6 (Venice and Paris Desaint 1769 first edition title page, Polona SD W.1.6200 VI).jpg',
		caption='Titelblatt des sechsten Bandes der Erstausgabe von Jérôme Lalandes \'\'Voyage d\'un François en Italie\'\' (1769)',
		summary='Titelblatt der Erstausgabe von Jérôme Lalandes Voyage d\'un François en Italie (1769) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 69 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 69 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
