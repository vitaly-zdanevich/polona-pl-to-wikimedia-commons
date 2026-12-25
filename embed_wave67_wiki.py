'''Embed verified Batch 73 Polona scans into zero/low-image direct-subject Wikipedia articles:
- de:Mövius Völschow [first image!] (1611 Wittenberg Disputatio mathematica II title page)
- de:Ambrosius Rhode (1611 Wittenberg Disputatio mathematica II title page)
- de:Johann Christian Lünig (1720 Leipzig Theatrum Ceremoniale Historico-Politicum Vol. 3 title page)
- en:Johann Carion (1592 Geneva Chronicon Carionis title page)
- de:Johannes Carion (1592 Geneva Chronicon Carionis title page)
- pl:Gabriel Piotr Baudouin (1859 Jan Feliks Piwarski lithograph portrait)
- pl:Antoni Oleszczyński (pre-1850 engraving Wyprowadzenie zwłok św. Kazimierza)

Saves deterministic receipts to `wave67_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave67_wiki_receipts.json')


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
		title='Mövius Völschow',
		anchor='== Schriften ==',
		place_before=False,
		filename='Ambrosius Rhode and Moevius Volschow - Disputatio mathematica II de XXX quaestionibus illustrioribus (Wittenberg Johann Gormann 1611 title page, Polona SD XVII.3.12714 adl.).jpg',
		caption='Titelblatt der Wittenberger akademischen Schrift \'\'Disputatio mathematica II\'\' unter dem Vorsitz von Ambrosius Rhode mit Mövius Völschow als Respondenten (1611)',
		summary='Titelblatt der Wittenberger Disputatio mathematica II (1611) mit Mövius Völschow als Respondenten ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Ambrosius Rhode',
		anchor='== Schriften (Auswahl) ==',
		place_before=False,
		filename='Ambrosius Rhode and Moevius Volschow - Disputatio mathematica II de XXX quaestionibus illustrioribus (Wittenberg Johann Gormann 1611 title page, Polona SD XVII.3.12714 adl.).jpg',
		caption='Titelblatt von Ambrosius Rhodes Wittenberger \'\'Disputatio mathematica II\'\' (Wittenberg: Johann Gormann, 1611)',
		summary='Titelblatt von Ambrosius Rhodes Wittenberger Disputatio mathematica II (1611) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Johann Christian Lünig',
		anchor='== Schriften ==',
		place_before=False,
		filename='Johann Christian Lunig - Theatrum Ceremoniale Historico-Politicum Vol. 3 (Leipzig Moritz Georg Weidmann 1720 red-and-black title page, Polona SD XVIII.3.4883 III adl.).jpg',
		caption='Titelblatt des dritten Bandes von Johann Christian Lünigs \'\'Theatrum Ceremoniale Historico-Politicum\'\' (Leipzig: Moritz Georg Weidmann, 1720)',
		summary='Titelblatt von Johann Christian Lünigs Theatrum Ceremoniale Historico-Politicum (1720) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Johann Carion',
		anchor="==''Chronicles''==",
		place_before=False,
		filename='Johann Carion and Philipp Melanchthon - Chronicon Carionis expositum et auctum (Geneva Petrus Santandreanus 1592 title page, Polona SD XVI.O.6462).jpg',
		caption='Title page of the 1592 Geneva edition of \'\'Chronicon Carionis\'\' expanded by Philipp Melanchthon and Caspar Peucer',
		summary='Add 1592 Geneva title page of Chronicon Carionis (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Johannes Carion',
		anchor='== Schriften ==',
		place_before=False,
		filename='Johann Carion and Philipp Melanchthon - Chronicon Carionis expositum et auctum (Geneva Petrus Santandreanus 1592 title page, Polona SD XVI.O.6462).jpg',
		caption='Titelblatt der Genfer Ausgabe des \'\'Chronicon Carionis\'\' in der Bearbeitung Philipp Melanchthons (1592)',
		summary='Titelblatt der Genfer Ausgabe des Chronicon Carionis (1592) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='pl',
		title='Gabriel Piotr Baudouin',
		anchor='== Upamiętnienie ==',
		place_before=False,
		filename='Jan Feliks Piwarski - Portrait of Gabriel Piotr Baudouin founder of Warsaw Baby Jesus Hospital (Berlin Lassally 1859 72 MP tinted lithograph, Polona G.63591-III).jpg',
		caption='Portret ks. Gabriela Piotra Baudouina – litografia Jana Feliksa Piwarskiego (1859)',
		summary='Dodano portret ks. Gabriela Piotra Baudouina w litografii Jana Feliksa Piwarskiego (1859) (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='pl',
		title='Antoni Oleszczyński',
		anchor='== Twórczość ==',
		place_before=False,
		filename='Antoni Oleszczynski - Wyprowadzenie zwlok sw. Kazimierza translation of the relics of Saint Casimir (pre-1850 21 MP engraving, Polona G.22621-I).jpg',
		caption='\'\'Wyprowadzenie zwłok św. Kazimierza\'\', staloryt Antoniego Oleszczyńskiego (przed 1850)',
		summary='Dodano rycinę Wyprowadzenie zwłok św. Kazimierza Antoniego Oleszczyńskiego (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 67 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 67 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
