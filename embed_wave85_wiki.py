'''Embed verified Batch 91 Polona scans into zero/low-image direct-subject Wikipedia articles:
- de:Ibn Zuhr [first image!] (23 December 1497 Venice Ibn Zuhr/Avenzoar Liber Teisir & Averroes Colliget incunabulum)
- fr:Avenzoar [first image!] (23 December 1497 Venice Ibn Zuhr/Avenzoar Liber Teisir & Averroes Colliget incunabulum)
- de:Tetrabiblos [first image!] (20 December 1493 Venice Claudius Ptolemy Quadripartitum incunabulum)
- de:Friedrich Gottlob Endler [first image!] (ante 1822 50 MP Schloss Greiffenstein copperplate engraving)
- en:Ibn Zuhr (23 December 1497 Venice Ibn Zuhr Liber Teisir incunabulum)
- fr:Tetrabiblos (20 December 1493 Venice Claudius Ptolemy Quadripartitum incunabulum)
- de:Codex Iustinianus (30 January 1488 Nuremberg Anton Koberger illuminated Codex Iustinianus with Emperor Justinian miniature)
- en:Code of Justinian (30 January 1488 Nuremberg Anton Koberger illuminated Codex Iustinianus with Emperor Justinian miniature)
- en:Jerome Emser (1516-1518 Kraków Jan Haller title page of Opuscula Hieronimi Emser)
- en:Pierre François Tardieu (ante 1771 105 MP panoramic engraving Vue occidentale du Pont du Gard)
- pl:Kajetan Kraszewski (1882 Warsaw Konrad Brandel studio portrait of Kajetan Kraszewski)
- en:Union of Brest (1597 Kraków first edition title page of Piotr Skarga's Synod brzeski)

Saves deterministic receipts to `wave85_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave85_wiki_receipts.json')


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
		title='Ibn Zuhr',
		anchor='== Schriften ==',
		place_before=False,
		filename='Ibn Zuhr Avenzoar and Averroes - Abhumeron Abynzoar Liber Teisir and Colliget medical incunabulum (Venice Otinus de Luna 23 December 1497 title page, Polona SD Inc.F.1259).jpg',
		caption='Titelseite der venezianischen Inkunabelausgabe von Ibn Zuhrs \'\'Liber Teisir\'\' und [[Averroes]]\' \'\'Colliget\'\' (\'\'Abhumeron Abynzoar\'\', Venedig, 23. Dezember 1497)',
		summary='Titelseite der Inkunabelausgabe von Ibn Zuhrs Liber Teisir (Venedig 1497) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Avenzoar',
		anchor='== Traités ==',
		place_before=False,
		filename='Ibn Zuhr Avenzoar and Averroes - Abhumeron Abynzoar Liber Teisir and Colliget medical incunabulum (Venice Otinus de Luna 23 December 1497 title page, Polona SD Inc.F.1259).jpg',
		caption='Page de titre de l\'incunable vénitien réunissant le \'\'Liber Teisir\'\' d\'Avenzoar (\'\'Abhumeron Abynzoar\'\') et le \'\'Colliget\'\' d\'[[Averroès]] (Venise, 23 décembre 1497)',
		summary='Ajout de la page de titre de l\'incunable vénitien de 1497 d\'Avenzoar et Averroès (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Tetrabiblos',
		anchor='== Überlieferung und Weiterleben ==',
		place_before=False,
		filename='Claudius Ptolemy - Quadripartitum Tetrabiblos with Octavianus Scotus woodcut device (Venice Bonetus Locatellus 20 December 1493 incunabulum title page, Polona SD Inc.F.1112).jpg',
		caption='Titelseite der lateinischen Inkunabelausgabe des \'\'Quadripartitum\'\' (\'\'Tetrabiblos\'\') von Claudius Ptolemäus (Venedig, Bonetus Locatellus für Octavianus Scotus, 20. Dezember 1493)',
		summary='Titelseite der Inkunabelausgabe des Quadripartitum (Tetrabiblos, Venedig 1493) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='Friedrich Gottlob Endler',
		anchor='== Werk ==',
		place_before=False,
		filename='Friedrich Gottlob Endler - Schloss Greiffenstein Gryf Castle Lower Silesia 50 MP copperplate engraving (ante 1822, Polona G.8837-I).jpg',
		caption='\'\'Schloss Greiffenstein\'\' (Burg Greiffenstein in Niederschlesien), Kupferstich von Friedrich Gottlob Endler (vor 1822)',
		summary='Kupferstich Schloss Greiffenstein von Friedrich Gottlob Endler ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Ibn Zuhr',
		anchor='===Kitab al-Taysir===',
		place_before=False,
		filename='Ibn Zuhr Avenzoar and Averroes - Abhumeron Abynzoar Liber Teisir and Colliget medical incunabulum (Venice Otinus de Luna 23 December 1497 title page, Polona SD Inc.F.1259).jpg',
		caption='Title page of the 1497 Venetian Latin incunabulum edition combining Ibn Zuhr\'s \'\'Liber Teisir\'\' (\'\'Abhumeron Abynzoar\'\') and [[Averroes]]\'s \'\'Colliget\'\' (printed by Otinus de Luna)',
		summary='Add 1497 Venice incunabulum title page of Ibn Zuhr\'s Liber Teisir and Averroes\'s Colliget (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Tetrabiblos',
		anchor='== Contenu de l\'ouvrage ==',
		place_before=False,
		filename='Claudius Ptolemy - Quadripartitum Tetrabiblos with Octavianus Scotus woodcut device (Venice Bonetus Locatellus 20 December 1493 incunabulum title page, Polona SD Inc.F.1112).jpg',
		caption='Page de titre de l\'édition incunable vénitienne du \'\'Quadripartitum\'\' (\'\'Tetrabiblos\'\') de Ptolémée (Venise, Bonetus Locatellus pour Octavianus Scotus, 20 décembre 1493)',
		summary='Ajout de la page de titre de l\'incunable de 1493 du Tetrabiblos (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Codex Iustinianus',
		anchor='== Ausgaben ==',
		place_before=False,
		filename='Codex Iustinianus with Glossa ordinaria of Accursius illuminated Emperor Justinian miniature (Nuremberg Anton Koberger 30 January 1488 incunabulum folio I, Polona SD Inc.F.1744).jpg',
		caption='Koloriertes Eröffnungsblatt des \'\'Codex Iustinianus\'\' mit der \'\'Glossa ordinaria\'\' des [[Accursius]] und Miniatur Kaiser Justinians I. (Nürnberg, [[Anton Koberger]], 30. Januar 1488)',
		summary='Illuminiertes Inkunabelblatt des Codex Iustinianus (Nürnberg, Anton Koberger, 1488) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Code of Justinian',
		anchor='== Rediscovery ==',
		place_before=False,
		filename='Codex Iustinianus with Glossa ordinaria of Accursius illuminated Emperor Justinian miniature (Nuremberg Anton Koberger 30 January 1488 incunabulum folio I, Polona SD Inc.F.1744).jpg',
		caption='Hand-illuminated opening folio of the \'\'Codex Iustinianus\'\' with Accursius\'s \'\'Glossa ordinaria\'\' and miniature of Emperor Justinian I (Nuremberg, [[Anton Koberger]], 30 January 1488)',
		summary='Add 1488 Nuremberg illuminated incunabulum folio of the Codex Iustinianus (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='en',
		title='Jerome Emser',
		anchor='==Works==',
		place_before=False,
		filename='Hieronymus Emser - Opuscula Hieronimi Emser ducalis secretarii (Krakow Jan Haller 1516-1518 title page, Polona BJ St. Dr. Cim. 4140).jpg',
		caption='Title page of Hieronymus Emser\'s \'\'Opuscula\'\' (Kraków, [[Jan Haller]], 1516–1518)',
		summary='Add 1516-1518 Kraków title page of Hieronymus Emser\'s Opuscula (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='en',
		title='Pierre François Tardieu',
		anchor='==References==',
		place_before=True,
		filename='Pierre-Francois Tardieu - Vue occidentale du Pont du Gard Roman aqueduct panoramic engraving 105 MP (Paris ante 1771, Polona G.32078).jpg',
		caption='\'\'Vue occidentale du Pont du Gard\'\', panoramic copperplate engraving by Pierre-François Tardieu (ante 1771)',
		summary='Add panoramic engraving Vue occidentale du Pont du Gard by Pierre-François Tardieu (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='pl',
		title='Kajetan Kraszewski',
		anchor='== Życiorys ==',
		place_before=False,
		filename='Konrad Brandel - Studio portrait of Polish writer and astronomer Kajetan Kraszewski (Warsaw 1882 albumen carte-de-visite, Polona Kraszewscy 46).jpg',
		caption='Kajetan Kraszewski, fotografia gabinetowa [[Konrad Brandel|Konrada Brandla]] (Warszawa, 1882)',
		summary='Dodanie historycznego portretu fotograficznego Kajetana Kraszewskiego z 1882 r. autorstwa Konrada Brandla (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='en',
		title='Union of Brest',
		anchor='=== Proclamation ===',
		place_before=False,
		filename='Piotr Skarga - Synod brzeski Union of Brest first edition with Jesuit IHS emblem (Krakow Andrzej Piotrkowczyk 1597 title page, Polona mf. B17).jpg',
		caption='Title page of the 1597 Kraków first edition of [[Piotr Skarga]]\'s \'\'Synod brzeski\'\', the contemporary Polish account of the 1596 Union of Brest',
		summary='Add 1597 Kraków first edition title page of Piotr Skarga\'s Synod brzeski (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
)


def main() -> None:
	'''Apply Wave 85 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 85 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
