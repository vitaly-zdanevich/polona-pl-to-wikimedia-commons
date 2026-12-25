'''Embed verified Batch 57 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Sydney Smith (composer) [first image on article!] (ca. 1870 Warsaw Gebethner & Wolff Sérénade de Gounod Op. 118 score)
- en:David Chytraeus (1598 Leipzig Chronicon red-and-black Fraktur title page)
- en:Theodor Döhler (1851 Vienna Diabelli Deux fantaisies sur Macbeth de G. Verdi Op. 72)
- de:Theodora (Händel) (1860 Leipzig Breitkopf & Härtel Händel-Gesellschaft Vol. 8 Theodora)
- fr:Le roi l'a dit (1888 Warsaw illustrated score cover arranged by Zygmunt Noskowski)

Saves deterministic receipts to `wave51_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave51_wiki_receipts.json')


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
		title='Sydney Smith (composer)',
		anchor='==Music==',
		place_before=False,
		filename='Sydney Smith - Serenade de Gounod Op. 118 piano transcription (Warsaw Gebethner & Wolff ca. 1870 opening score page, Polona Mus.III.87.632).jpg',
		caption='Opening score page of Sydney Smith\'s piano transcription \'\'Sérénade de Gounod\'\', Op. 118 (Warsaw: Gebethner & Wolff, ca. 1870)',
		summary='Add ca. 1870 score page of Sydney Smith\'s Sérénade de Gounod Op. 118 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='David Chytraeus',
		anchor='==Notes==',
		place_before=True,
		filename='David Chytraeus - Chronicon Sachsen und benachbarter nordischer Lander (Leipzig Henning Grosse 1598 red-and-black Fraktur title page, Polona SD XVI.F.759).jpg',
		caption='Title page of David Chytraeus\'s 1598 Leipzig chronicle of Saxony and northern Europe (\'\'Chronicon\'\', Henning Grosse)',
		summary='Add 1598 Leipzig title page of David Chytraeus\'s Chronicon (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Theodor Döhler',
		anchor='==Selected compositions==',
		place_before=False,
		filename='Theodor Dohler - Deux fantaisies sur Macbeth de G. Verdi Op. 72 (Vienna A. Diabelli 1851 sheet music title page, Polona Mus.III.149.882).jpg',
		caption='Title page of Theodor Döhler\'s \'\'Deux fantaisies sur des thèmes de l\'opéra Macbeth de G. Verdi\'\', Op. 72 (Vienna: Diabelli, 1851)',
		summary='Add 1851 Vienna sheet music title page of Theodor Döhler\'s Verdi Macbeth fantasies Op. 72 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Theodora (Händel)',
		anchor='== Werkgeschichte ==',
		place_before=False,
		filename='George Frideric Handel - Theodora Oratorio Vol. 8 of Handel-Gesellschaft Ausgabe (Leipzig Breitkopf & Hartel 1860 title page, Polona Mus.III.98.397-8).jpg',
		caption='Titelblatt von Band 8 (\'\'Theodora\'\') der Gesamtausgabe der Deutschen Händelgesellschaft (Leipzig: Breitkopf & Härtel, 1860)',
		summary='Titelblatt der Händel-Gesellschafts-Ausgabe von Theodora (Leipzig, 1860) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title="Le roi l'a dit",
		anchor='== Argument ==',
		place_before=False,
		filename='Leo Delibes arranged by Zygmunt Noskowski - Krol powiedzial Le Roi l a dit comic opera excerpts (Warsaw Rajchman & Frendler 1888 illustrated cover, Polona Mus.III.80.061).jpg',
		caption='Couverture de l\'édition polonaise de \'\'Le roi l\'a dit\'\' (\'\'Król powiedział\'\') de Léo Delibes arrangée pour piano par [[Zygmunt Noskowski]] (Varsovie, 1888)',
		summary='Ajout de la couverture de l\'édition polonaise de 1888 de Le roi l\'a dit de Léo Delibes (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
)


def main() -> None:
	'''Insert verified thumbnail embeds into target Wikipedia articles sequentially.'''
	receipts: list[dict[str, Any]] = json.loads(RECEIPTS_PATH.read_text(encoding='utf-8')) if RECEIPTS_PATH.exists() else []
	done = {(r['lang'], r['title']) for r in receipts}
	sites: dict[str, Any] = {}

	for item in EMBEDS:
		key = (item.lang, item.title)
		if key in done:
			print(f'SKIP already embedded {item.lang}:{item.title}', flush=True)
			continue
		if item.lang not in sites:
			sites[item.lang] = pywikibot.Site(item.lang, 'wikipedia')
		site = sites[item.lang]
		page = pywikibot.Page(site, item.title)
		text = page.text
		if item.filename in text or item.filename.replace(' ', '_') in text:
			print(f'SKIP filename already in {item.lang}:{item.title}', flush=True)
			continue
		if item.anchor not in text:
			raise RuntimeError(f'Anchor {item.anchor!r} not found in {item.lang}:{item.title}')
		embed_line = f'[[{item.file_prefix}:{item.filename}|{item.thumb_kw}|{item.caption}]]'
		if item.place_before:
			new_text = text.replace(item.anchor, f'{embed_line}\n\n{item.anchor}', 1)
		else:
			new_text = text.replace(item.anchor, f'{item.anchor}\n{embed_line}', 1)
		page.text = new_text
		page.save(summary=item.summary, minor=False)
		print(f'EMBEDDED {item.lang}:{item.title} <- {item.filename}', flush=True)
		receipts.append({
			'lang': item.lang,
			'title': item.title,
			'file': item.filename,
			'revid': page.latest_revision_id,
		})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(2.0)

	print(f'WAVE 51 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()
