'''Embed verified Batch 85 Polona scans into zero/low-image direct-subject Wikipedia articles:
- fr:Scipione Forteguerri [first image!] (March 1517 Basel Froben Holbein-bordered title page of Oratio de laudibus literarum Graecarum)
- de:Guillaume Sanson [first image!] (1676 Paris 164 MP copperplate map of Crete, Creta Insula)
- de:Friedrich Bernhard Engelhardt [first image!] (1813 Berlin 122 MP Plan von der Gegend um Danzig 1807)
- en:Martin Delrio (1572 Antwerp Christophe Plantin first edition title page of Ad Cl. Claudiani Opera Notae)
- de:Martin Anton Delrio (1572 Antwerp Christophe Plantin first edition title page of Ad Cl. Claudiani Opera Notae)
- en:Wolfgang Lazius (March 1557 Basel Oporinus first edition title page of De gentium aliquot migrationibus)
- de:Wolfgang Lazius (March 1557 Basel Oporinus first edition title page of De gentium aliquot migrationibus)
- fr:Wolfgang Lazius (March 1557 Basel Oporinus first edition title page of De gentium aliquot migrationibus)
- fr:Daniel de La Feuille (1708 Amsterdam 33 MP Carte générale des 17 Provinces des Païs-Bas)
- de:Belagerung von Danzig (1807) (1813 Berlin 122 MP Plan von der Gegend um Danzig 1807)

Saves deterministic receipts to `wave79_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave79_wiki_receipts.json')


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
		lang='fr',
		title='Scipione Forteguerri',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Scipione Forteguerri Carteromachus - Oratio de laudibus literarum Graecarum Holbein woodcut border (Basel Johann Froben March 1517 title page, Polona SD XVI.Qu.1466).jpg',
		caption='Page de titre de l\'\'Oratio de laudibus literarum Graecarum\'\' de Scipione Forteguerri (Bâle, Johann Froben, mars 1517)',
		summary='Ajout de la page de titre de l\'Oratio de laudibus literarum Graecarum de Scipione Forteguerri (Bâle, 1517, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Guillaume Sanson',
		anchor='== Literatur ==',
		place_before=True,
		filename='Guillaume Sanson - Creta Insula 164 MP hand-colored Baroque copperplate map of Crete (Paris 1676, Polona ZZK 7 339).jpg',
		caption='Kupferstichkarte von Kreta (\'\'Creta Insula\'\') von Guillaume Sanson (Paris, 1676)',
		summary='Kupferstichkarte Creta Insula von Guillaume Sanson (Paris, 1676) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Friedrich Bernhard Engelhardt',
		anchor='\'\'\'Friedrich Bernhard Engelhardt\'\'\'',
		place_before=True,
		filename='Friedrich Bernhard Engelhardt - Plan von der Gegend um Danzig Im Anfange des Jahres 1807 Siege of Danzig map (Berlin Carl Gall 1813 122 MP, Polona ZZK 25 169).jpg',
		caption='Friedrich Bernhard Engelhardts \'\'Plan von der Gegend um Danzig: Im Anfange des Jahres 1807\'\' (Berlin, 1813)',
		summary='Plan von der Gegend um Danzig (1813) von Friedrich Bernhard Engelhardt ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Martin Delrio',
		anchor='== Publications ==',
		place_before=False,
		filename='Martin Delrio - Ad Cl. Claudiani Opera Martini Antonii Del-Rio Notae Plantin compass title page (Antwerp Christophe Plantin 1572, Polona SD XVI.O.3913a).jpg',
		caption='First-edition title page of Martin Delrio\'s commentary on [[Claudian]], \'\'Ad Cl. Claudiani Opera Notae\'\' (Antwerp: Christophe Plantin, 1572)',
		summary='Add 1572 Antwerp Plantin first-edition title page of Martin Delrio\'s Claudian commentary (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Martin Anton Delrio',
		anchor='== Schriften (Auswahl) ==',
		place_before=False,
		filename='Martin Delrio - Ad Cl. Claudiani Opera Martini Antonii Del-Rio Notae Plantin compass title page (Antwerp Christophe Plantin 1572, Polona SD XVI.O.3913a).jpg',
		caption='Titelblatt der Erstausgabe von Martin Anton Delrios Claudian-Kommentar \'\'Ad Cl. Claudiani Opera Notae\'\' (Antwerpen, Christophe Plantin, 1572)',
		summary='Titelblatt der Plantin-Erstausgabe von Martin Anton Delrios Claudian-Kommentar (1572) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Wolfgang Lazius',
		anchor='==References==',
		place_before=True,
		filename='Wolfgang Lazius - De gentium aliquot migrationibus first edition Arion dolphin device (Basel Johannes Oporinus March 1557 24 MP title page, Polona SD Z.A.149).jpg',
		caption='First-edition title page of Wolfgang Lazius\'s \'\'De gentium aliquot migrationibus\'\' (Basel: Johannes Oporinus, March 1557)',
		summary='Add 1557 Basel first-edition title page of Wolfgang Lazius\'s De gentium aliquot migrationibus (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Wolfgang Lazius',
		anchor='== Werke ==',
		place_before=False,
		filename='Wolfgang Lazius - De gentium aliquot migrationibus first edition Arion dolphin device (Basel Johannes Oporinus March 1557 24 MP title page, Polona SD Z.A.149).jpg',
		caption='Titelblatt der Basler Erstausgabe von Wolfgang Lazius’ \'\'De gentium aliquot migrationibus\'\' (Johannes Oporinus, März 1557)',
		summary='Titelblatt der Erstausgabe von Wolfgang Lazius’ De gentium aliquot migrationibus (Basel, 1557) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Wolfgang Lazius',
		anchor='== Publications sélectives ==',
		place_before=False,
		filename='Wolfgang Lazius - De gentium aliquot migrationibus first edition Arion dolphin device (Basel Johannes Oporinus March 1557 24 MP title page, Polona SD Z.A.149).jpg',
		caption='Page de titre de la première édition du \'\'De gentium aliquot migrationibus\'\' de Wolfgang Lazius (Bâle, Johannes Oporinus, mars 1557)',
		summary='Ajout de la page de titre de la première édition de De gentium aliquot migrationibus de Wolfgang Lazius (1557, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='fr',
		title='Daniel de La Feuille',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Daniel de La Feuille - Carte generale des 17 Provinces des Pais Bas Low Countries map (Amsterdam 1708 33 MP map, Polona ZZK 5 281).jpg',
		caption='\'\'Carte générale des 17 Provinces des Païs-Bas\'\' de Daniel de La Feuille (Amsterdam, 1708)',
		summary='Ajout de la Carte générale des 17 Provinces des Païs-Bas de Daniel de La Feuille (Amsterdam, 1708, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Belagerung von Danzig (1807)',
		anchor='== Belagerung ==',
		place_before=False,
		filename='Friedrich Bernhard Engelhardt - Plan von der Gegend um Danzig Im Anfange des Jahres 1807 Siege of Danzig map (Berlin Carl Gall 1813 122 MP, Polona ZZK 25 169).jpg',
		caption='Topographischer \'\'Plan von der Gegend um Danzig: Im Anfange des Jahres 1807\'\' von Friedrich Bernhard Engelhardt (Berlin, 1813)',
		summary='Topographischer Belagerungsplan von Danzig 1807 von F. B. Engelhardt (1813) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
)


def main() -> None:
	'''Apply Wave 79 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 79 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
