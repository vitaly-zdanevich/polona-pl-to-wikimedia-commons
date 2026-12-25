'''Embed verified Batch 71 Polona scans into zero/low-image direct-subject Wikipedia articles:
- fr:Eugène Ketterer [first image!] (ca. 1870 Paris Choudens score page of Au printemps Op. 275)
- en:Eugène Ketterer (ca. 1870 Paris Choudens score page of Au printemps Op. 275)
- en:George Alexander Osborne (ca. 1880 Mainz Schott score page of Ah che la morte / Miserere from Il trovatore)
- en:Konrad Wimpina (1497 Leipzig incunabulum title page of Oratio invocatoria in missa quodlibet Lipsiensi)
- en:François Baudouin (1573 Paris title page of De Legatione Polonica Oratio)
- de:François Baudouin (1573 Paris title page of De Legatione Polonica Oratio)
- en:Prague Slavic Congress, 1848 (1848 Prague original printed program broadside)
- en:Un mari à la porte (1866 Kraków Polish premiere playbill Mąż za drzwiami)
- fr:Un mari à la porte (1866 Kraków Polish premiere playbill Mąż za drzwiami)
- de:Indigo und die 40 Räuber (1876 Kraków theatrical playbill for Indigo)
- fr:Émile Prudent (1845-1846 Mainz Schott title page of Caprice-Étude de concert sur La Sonnambula)

Saves deterministic receipts to `wave65_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave65_wiki_receipts.json')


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
		title='Eugène Ketterer',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Eugene Ketterer after Charles Gounod - Au printemps melodie for piano Op. 275 (Paris Choudens ca. 1870 engraved score page, Polona Mus.III.88.079).jpg',
		caption='Partition de la transcription pour piano \'\'Au printemps\'\' (op. 275) d\'Eugène Ketterer d\'après Charles Gounod (Paris, Choudens, vers 1870)',
		summary='Ajout d\'une partition originale d\'Eugène Ketterer (Au printemps, op. 275, Paris, vers 1870) (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Eugène Ketterer',
		anchor='==Compositions==',
		place_before=False,
		filename='Eugene Ketterer after Charles Gounod - Au printemps melodie for piano Op. 275 (Paris Choudens ca. 1870 engraved score page, Polona Mus.III.88.079).jpg',
		caption='Score page of Eugène Ketterer\'s piano transcription \'\'Au printemps\'\' (Op. 275) after Charles Gounod (Paris: Choudens, ca. 1870)',
		summary='Add ca. 1870 Paris score page of Eugène Ketterer\'s Au printemps Op. 275 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='George Alexander Osborne',
		anchor='==Music==',
		place_before=False,
		filename='George Alexander Osborne after Giuseppe Verdi - Ah che la morte and Miserere from Il Trovatore (Mainz B. Schott ca. 1880 score page, Polona Mus.III.70.041).jpg',
		caption='Score page of George Alexander Osborne\'s piano transcription of \'\'Ah che la morte\'\' and the \'\'Miserere\'\' from Verdi\'s \'\'Il trovatore\'\' (Mainz: Schott, ca. 1880)',
		summary='Add ca. 1880 Schott score page of George Alexander Osborne\'s Il trovatore transcription (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Konrad Wimpina',
		anchor='==Works==',
		place_before=False,
		filename='Konrad Wimpina - Oratio invocatoria in missa quodlibet Lipsiensi (Leipzig Martin Landsberg 1497 incunabulum title page, Polona BJ St. Dr. Inc. 161).jpg',
		caption='Title page of Konrad Wimpina\'s 1497 Leipzig incunabulum \'\'Oratio invocatoria in missa quodlibet Lipsiensi\'\' (Martin Landsberg)',
		summary='Add 1497 Leipzig incunabulum title page of Konrad Wimpina\'s Oratio invocatoria (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='François Baudouin',
		anchor='==Writings==',
		place_before=False,
		filename='Francois Baudouin - De Legatione Polonica Oratio to Jan Zamoyski (Paris Pierre L Huillier 1573 first edition title page, Polona BJ St. Dr. Cim. 5382).jpg',
		caption='Title page of François Baudouin\'s \'\'De Legatione Polonica Oratio\'\' addressed to Jan Zamoyski (Paris: Pierre L\'Huillier, 1573)',
		summary='Add 1573 Paris title page of François Baudouin\'s De Legatione Polonica Oratio (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='François Baudouin',
		anchor='== Ausgewählte Schriften ==',
		place_before=False,
		filename='Francois Baudouin - De Legatione Polonica Oratio to Jan Zamoyski (Paris Pierre L Huillier 1573 first edition title page, Polona BJ St. Dr. Cim. 5382).jpg',
		caption='Titelblatt von François Baudouins \'\'De Legatione Polonica Oratio\'\' an Jan Zamoyski (Paris: Pierre L\'Huillier, 1573)',
		summary='Titelblatt der Erstausgabe von François Baudouins De Legatione Polonica Oratio (1573) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Prague Slavic Congress, 1848',
		anchor='== Congress Commissions ==',
		place_before=False,
		filename='Prague Slavic Congress 1848 Polish program broadside Program przedmiotow ktore maja byc roztrzane na zjezdzie slowianskim (Prague Haase 1848, Polona DZS IIA 4).jpg',
		caption='Original 1848 printed Polish-language program of items for discussion at the Prague Slavic Congress (Prague: Haase, 1848)',
		summary='Add original 1848 Prague printed program broadside of the Prague Slavic Congress (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Un mari à la porte',
		anchor='== Synopsis ==',
		place_before=False,
		filename='Jacques Offenbach - Maz za drzwiami Un mari a la porte Krakow Polish premiere poster (Krakow 22 May 1866 red-and-black playbill, Polona DZS XIXA 7).jpg',
		caption='1866 playbill for the Kraków premiere of Jacques Offenbach\'s \'\'Un mari à la porte\'\' (\'\'Mąż za drzwiami\'\', 22 May 1866)',
		summary='Add 1866 Kraków premiere playbill of Offenbach\'s Un mari à la porte (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='fr',
		title='Un mari à la porte',
		anchor='== Historique ==',
		place_before=False,
		filename='Jacques Offenbach - Maz za drzwiami Un mari a la porte Krakow Polish premiere poster (Krakow 22 May 1866 red-and-black playbill, Polona DZS XIXA 7).jpg',
		caption='Affiche de la première à Cracovie d\'\'Un mari à la porte\'\' (\'\'Mąż za drzwiami\'\') de Jacques Offenbach (22 mai 1866)',
		summary='Ajout de l\'affiche de la première cracovienne d\'Un mari à la porte (1866) (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Indigo und die 40 Räuber',
		anchor='== Rezeption und Musik ==',
		place_before=False,
		filename='Johann Strauss II Indigo and Offenbach Les Brigands Letni Teatr Krakowski benefit poster for Rufin Morozowicz (Krakow 16 September 1876 playbill, Polona DZS XIXA 5).jpg',
		caption='Krakauer Theaterzettel für eine Aufführung von Johann Strauss’ Operette \'\'Indigo\'\' (\'\'Indigo und die vierzig Räuber\'\', 16. September 1876)',
		summary='Historischen Krakauer Theaterzettel von 1876 für Indigo und die 40 Räuber ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Émile Prudent',
		anchor='== Biographie ==',
		place_before=False,
		filename='Emile Prudent after Vincenzo Bellini - Caprice-Etude de concert sur La Sonnambula (Mainz B. Schott 1845-1846 title page, Polona Mus.III.96.028).jpg',
		caption='Page de titre du \'\'Caprice-Étude de concert sur La Sonnambula de Bellini\'\' d\'Émile Prudent (Mayence, Schott, 1845–1846)',
		summary='Ajout de la page de titre du Caprice-Étude de concert sur La Sonnambula d\'Émile Prudent (1845-1846) (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
)


def main() -> None:
	'''Apply Wave 65 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 65 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
