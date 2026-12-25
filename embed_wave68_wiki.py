'''Embed verified Batch 74 Polona scans into zero/low-image direct-subject Wikipedia articles:
- pl:Franz Xaver Wolfgang Mozart [first image!] (ca. 1830 Lviv lifetime title page of Deux Polonaises dedicated to Countess Głogowska)
- fr:Epitoma rei militaris (1585 Antwerp Christophe Plantin title page of Vegetius's De Re Militari)
- de:Joachim Camerarius der Ältere (1551 Basel first edition title page of Commentarii utriusque linguae)
- en:Joachim Camerarius (1551 Basel first edition title page of Commentarii utriusque linguae)
- de:Étienne Dolet (1537 Lyon first edition title page of De re navali)
- de:Paulus de Castro (1485 Nuremberg Koberger incunabulum opening leaf of Consilia et allegationes)
- en:Justus Danckerts (1684 Amsterdam 153 MP map Novi Belgii with New York view)

Saves deterministic receipts to `wave68_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave68_wiki_receipts.json')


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
		title='Franz Xaver Wolfgang Mozart',
		anchor='== Przypisy ==',
		place_before=True,
		filename='Franz Xaver Wolfgang Mozart - Deux Polonaises pour le Piano-Forte dedicated to Countess Glogowska nee Stadnicka (Lviv Piller ca. 1830 26 MP lifetime title page, Polona Mus.III.127.182 Cim.).jpg',
		caption='Strona tytułowa lwowskiego wydania \'\'Deux Polonaises\'\' Franza Xavera Wolfganga Mozarta (Lwów, litografia Pillera, ok. 1830)',
		summary='Dodano stronę tytułową lwowskiego wydania Deux Polonaises Franza Xavera Wolfganga Mozarta (ok. 1830) (Polona.pl / Wikimedia Commons)',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='fr',
		title='Epitoma rei militaris',
		anchor='=== Éditions et lecteurs notoires ===',
		place_before=False,
		filename='Flavius Vegetius Renatus - De Re Militari Libri Quatuor (Antwerp Christophe Plantin 1585 title page with compass device, Polona BK II 451).jpg',
		caption='Page de titre de l\'édition anversoise du \'\'De re militari\'\' de Végèce imprimée par Christophe Plantin (1585)',
		summary='Ajout de la page de titre de l\'édition Plantin (Anvers, 1585) du De re militari de Végèce (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Joachim Camerarius der Ältere',
		anchor='== Ausgaben und Übersetzungen ==',
		place_before=False,
		filename='Joachim Camerarius - Commentarii utriusque linguae Greek and Latin philology (Basel Johann Herwagen 1551 first edition title page, Polona SD Z.A.121).jpg',
		caption='Titelblatt der Erstausgabe von Joachim Camerarius’ \'\'Commentarii utriusque linguae\'\' (Basel: Johann Herwagen, 1551)',
		summary='Titelblatt der Basler Erstausgabe von Joachim Camerarius’ Commentarii utriusque linguae (1551) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Joachim Camerarius',
		anchor='==Works==',
		place_before=False,
		filename='Joachim Camerarius - Commentarii utriusque linguae Greek and Latin philology (Basel Johann Herwagen 1551 first edition title page, Polona SD Z.A.121).jpg',
		caption='Title page of the 1551 Basel first edition of Joachim Camerarius\'s \'\'Commentarii utriusque linguae\'\' (Johann Herwagen)',
		summary='Add 1551 Basel first edition title page of Joachim Camerarius\'s Commentarii utriusque linguae (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Étienne Dolet',
		anchor='== Werke ==',
		place_before=False,
		filename='Etienne Dolet - De re navali liber ad Lazarum Bayfium (Lyon Sebastien Gryphe 1537 first edition title page, Polona SD Z.A.77 adl.).jpg',
		caption='Titelblatt der Erstausgabe von Étienne Dolets \'\'De re navali liber\'\' (Lyon: Sébastien Gryphe, 1537)',
		summary='Titelblatt der Lyoner Erstausgabe von Étienne Dolets De re navali (1537) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Paulus de Castro',
		anchor='== Werke ==',
		place_before=False,
		filename='Paolo di Castro - Consilia et allegationes edited by Bartholomaeus Cepolla (Nuremberg Anton Koberger October 1485 incunabulum leaf, Polona SD Inc.F.1525).jpg',
		caption='Erste Textseite der Nürnberger Inkunabelausgabe der \'\'Consilia et allegationes\'\' des Paulus de Castro (Anton Koberger, Oktober 1485)',
		summary='Inkunabelseite der Consilia et allegationes des Paulus de Castro (Nürnberg, 1485) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Justus Danckerts',
		anchor='== Works ==',
		place_before=False,
		filename='Justus Danckerts - Novi Belgii Novaeque Angliae nec non Pennsylvaniae et partis Virginiae tabula with New York view (Amsterdam 1684 153 MP map, Polona ZZK 15 101).jpg',
		caption='Justus Danckerts, \'\'Novi Belgii Novaeque Angliae nec non Pennsylvaniae et partis Virginiae tabula\'\' with early inset view of New York (Amsterdam, 1684)',
		summary='Add 1684 Justus Danckerts map Novi Belgii with New York view (Polona.pl / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Apply Wave 68 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 68 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
