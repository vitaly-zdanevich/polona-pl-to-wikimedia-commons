'''Embed verified Batch 66 Polona scans (plus one existing high-res Commons Polona scan for pl:Jan Żabczyc) into zero/low-image direct-subject Wikipedia articles:
- pl:Jan Żabczyc [first image on 12.4 KB article!] (existing Commons scan of 1631 Kraków Politica dworskie)
- en:Heinrich Ernst Kayser [first image!] (ca. 1890 Hamburg Cranz Paganini-Studien 24 Capricen cover)
- en:Rhetorica ad Herennium (1541 Kraków Hieronim Wietor Renaissance title page)
- de:Rhetorica ad Herennium (1541 Kraków Hieronim Wietor Renaissance title page)
- en:Jan Mączyński (1564 Königsberg first-edition dedication leaf of Lexicon Latino-Polonicum)
- en:Telemaco (Gluck) (ca. 1840 Paris Chaillot Delsarte score page of Il Telemaco)
- en:Franz Xaver Chwatal (ca. 1850 Magdeburg Heinrichshofen Nouvelles confitures musicales Op. 66)
- de:Franz Xaver Chwatal (ca. 1850 Magdeburg Heinrichshofen Nouvelles confitures musicales Op. 66)
- de:Ferdinand Beyer (ca. 1865 Warsaw Répertoire des jeunes pianistes on I puritani)

Saves deterministic receipts to `wave60_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave60_wiki_receipts.json')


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
		lang='pl',
		title='Jan Żabczyc',
		anchor='== Twórczość ==',
		place_before=False,
		filename='Politica dworskie 1631 (85974923).jpg',
		caption='Strona tytułowa zbioru aforyzmów Jana Żabczyca \'\'Politica dworskie\'\' (Kraków, 1631)',
		summary='Dodano stronę tytułową dzieła Jana Żabczyca Politica dworskie (Kraków 1631) z Wikimedia Commons',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Heinrich Ernst Kayser',
		anchor='==References==',
		place_before=True,
		filename='Heinrich Ernst Kayser - Paganini-Studien 24 Capricen for violin (Hamburg A. Cranz ca. 1890 yellow cover, Polona Mus.III.99.750).jpg',
		caption='Cover of Heinrich Ernst Kayser\'s \'\'Paganini-Studien: 24 Capricen für die Violine\'\' (Hamburg: A. Cranz, ca. 1890)',
		summary='Add ca. 1890 Hamburg A. Cranz cover of Heinrich Ernst Kayser\'s Paganini-Studien (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Rhetorica ad Herennium',
		anchor='==Overview==',
		place_before=False,
		filename='Rhetorica ad Gaium Herennium Libri IIII (Krakow Hieronim Wietor 1541 Renaissance title page with annotations, Polona SD XVI.O.539 adl.).jpg',
		caption='Annotated Renaissance title page of \'\'Rhetorica ad Herennium\'\' (Kraków: [[Hieronim Wietor]], 1541), reflecting its historical attribution to Cicero',
		summary='Add 1541 Kraków Renaissance edition title page of Rhetorica ad Herennium (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Rhetorica ad Herennium',
		anchor='== Ausgaben und Übersetzungen ==',
		place_before=False,
		filename='Rhetorica ad Gaium Herennium Libri IIII (Krakow Hieronim Wietor 1541 Renaissance title page with annotations, Polona SD XVI.O.539 adl.).jpg',
		caption='Titelblatt der Krakauer Renaissance-Ausgabe der \'\'Rhetorica ad Herennium\'\' mit zeitgenössischen Glossen ([[Hieronymus Vietor]], 1541)',
		summary='Titelblatt der Krakauer Ausgabe von 1541 (Hieronymus Vietor) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Jan Mączyński',
		anchor='==Academic work==',
		place_before=False,
		filename='Jan Maczynski - Lexicon Latino-Polonicum dedication to King Sigismund II Augustus (Konigsberg Jan Daubmann 1564 first edition, Polona SD XVI.F.375).jpg',
		caption='Dedication leaf to King [[Sigismund II Augustus]] from the 1564 Königsberg first edition of Jan Mączyński\'s \'\'Lexicon Latino-Polonicum\'\'',
		summary='Add 1564 Königsberg first-edition dedication leaf of Jan Mączyński\'s Lexicon Latino-Polonicum (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Telemaco (Gluck)',
		anchor='== Roles ==',
		place_before=True,
		filename='Christoph Willibald Gluck - Il Telemaco Opera Inedit Part 2 Aria (Paris Chaillot F. Delsarte ca. 1840 score page, Polona Mus.III.127.288-13 Cim.).jpg',
		caption='Early French engraved score page of an aria from Part 2 of Gluck\'s \'\'Il Telemaco\'\' (Paris: [[François Delsarte]], ca. 1840)',
		summary='Add ca. 1840 Paris engraved score page from Gluck\'s Il Telemaco (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Franz Xaver Chwatal',
		anchor='==Life==',
		place_before=False,
		filename='Franz Xaver Chwatal - Nouvelles confitures musicales on Bellini La Sonnambula Op. 66 No. 4 (Magdeburg Heinrichshofen ca. 1850 title page, Polona Mus.III.104.467).jpg',
		caption='Title page of Franz Xaver Chwatal\'s \'\'Nouvelles confitures musicales\'\', Op. 66 No. 4 on Bellini\'s \'\'La sonnambula\'\' (Magdeburg: Heinrichshofen, ca. 1850)',
		summary='Add ca. 1850 Magdeburg title page of Franz Xaver Chwatal\'s Op. 66 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Franz Xaver Chwatal',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Franz Xaver Chwatal - Nouvelles confitures musicales on Bellini La Sonnambula Op. 66 No. 4 (Magdeburg Heinrichshofen ca. 1850 title page, Polona Mus.III.104.467).jpg',
		caption='Titelblatt der \'\'Nouvelles confitures musicales\'\' op. 66 Nr. 4 von Franz Xaver Chwatal (Magdeburg: Heinrichshofen, um 1850)',
		summary='Titelblatt der Nouvelles confitures musicales op. 66 (Magdeburg, um 1850) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Ferdinand Beyer',
		anchor='== Weblinks ==',
		place_before=True,
		filename='Ferdinand Beyer - Repertoire des jeunes pianistes on Bellini I Puritani (Warsaw J. Muller ca. 1865 illustrated cover, Polona Mus.III.104.533 Cim.).jpg',
		caption='Titelblatt von Ferdinand Beyers \'\'Répertoire des jeunes pianistes\'\' über Motive aus Bellinis \'\'I puritani\'\' (Warschau: J. Müller, um 1865)',
		summary='Titelblatt von Ferdinand Beyers Répertoire des jeunes pianistes (um 1865) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 60 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 60 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
