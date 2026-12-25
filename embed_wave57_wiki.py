'''Embed verified Batch 63 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:On Wings of Song (Mendelssohn) [first image!] (1874-79 Breitkopf & Härtel Franz Liszt S. 547 transcription)
- en:The Queen of Spades (opera) (1890 Moscow P. Jurgenson premiere-year first edition vocal score cover)
- en:Piano Trio, Op. 11 (Beethoven) (1805 Offenbach Johann André lifetime edition title page)
- de:Klaviertrio op. 11 (Beethoven) (1805 Offenbach Johann André lifetime edition title page)
- en:Versuch einer gründlichen Violinschule (1791 Frankfurt & Leipzig 4th edition title page)
- en:Bertrand de La Tour (1401-1420 66 MP medieval manuscript leaf of Sermones, BJ Rkp. 1239 IV)
- en:Gabriel Bucelin (1664 Ulm copperplate map Polonia et pars Silesiae)
- en:Julius Schulhoff (1879 Warsaw lithographed score page of Barcarolle d'après Rossini Op. 59)
- en:Alexandre Goria (ca. 1860 Mainz Schott title page of Grande Fantaisie de Concert sur Il Corsaro Op. 48)

Saves deterministic receipts to `wave57_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave57_wiki_receipts.json')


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
		title='On Wings of Song (Mendelssohn)',
		anchor='== Adaptations ==',
		place_before=False,
		filename='Felix Mendelssohn and Franz Liszt - Auf Flugeln des Gesanges S. 547 No. 1 (Leipzig Breitkopf and Hartel 1874-1879 title page, Polona Mus.III.86.313).jpg',
		caption='Title page of [[Franz Liszt]]\'s piano transcription of \'\'Auf Flügeln des Gesanges\'\' (S. 547), published by [[Breitkopf & Härtel]] (Leipzig, 1874–1879)',
		summary='Add 1874-1879 Breitkopf & Härtel title page of Liszt\'s piano transcription of On Wings of Song (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='The Queen of Spades (opera)',
		anchor='==Composition history==',
		place_before=False,
		filename='Pyotr Ilyich Tchaikovsky - La Dame de Pique Pikovaya Dama The Queen of Spades (Moscow P. Jurgenson 1890 first edition vocal score cover, Polona Mus.III.101.932).jpg',
		caption='Cover of the premiere-year 1890 vocal score edition of \'\'The Queen of Spades\'\' (\'\'La Dame de Pique / Пиковая дама\'\'), published in Moscow by [[P. Jurgenson]]',
		summary='Add 1890 Moscow P. Jurgenson first-edition cover of Tchaikovsky\'s The Queen of Spades (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Piano Trio, Op. 11 (Beethoven)',
		anchor='==Structure==',
		place_before=False,
		filename='Ludwig van Beethoven - Grand Trio pour le Piano-Forte Clarinette ou Violon et Violoncelle Oeuvre 11 (Offenbach Johann Andre 1805 lifetime edition, Polona Mus.II.23.653 Cim.).jpg',
		caption='Engraved title page of the 1805 Offenbach lifetime edition of Beethoven\'s \'\'Grand Trio\'\', Op. 11 (published by [[Johann André]])',
		summary='Add 1805 Offenbach Johann André lifetime edition title page of Beethoven\'s Piano Trio Op. 11 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Klaviertrio op. 11 (Beethoven)',
		anchor='== Entstehung ==',
		place_before=False,
		filename='Ludwig van Beethoven - Grand Trio pour le Piano-Forte Clarinette ou Violon et Violoncelle Oeuvre 11 (Offenbach Johann Andre 1805 lifetime edition, Polona Mus.II.23.653 Cim.).jpg',
		caption='Titelblatt der zu Lebzeiten Beethovens erschienenen Ausgabe des Klaviertrios op. 11 (Offenbach am Main: [[Johann André (Komponist)|Johann André]], 1805)',
		summary='Titelblatt der Ausgabe Offenbach 1805 (Johann André) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Versuch einer gründlichen Violinschule',
		anchor='==Background and publication==',
		place_before=False,
		filename='Leopold Mozart - Grundliche Violinschule fourth edition title page (Frankfurt and Leipzig 1791, Polona Mus.I.174).jpg',
		caption='Title page of the fourth edition (\'\'Vierte Auflage\'\') of Leopold Mozart\'s \'\'Gründliche Violinschule\'\' (Frankfurt and Leipzig, 1791)',
		summary='Add 1791 fourth-edition title page of Leopold Mozart\'s Gründliche Violinschule (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Bertrand de La Tour',
		anchor='==Bibliography==',
		place_before=True,
		filename='Bertrandus de Turre Bertrand de La Tour - Sermones medieval manuscript leaf (ca. 1401-1420 66 MP rubricated folio, Polona BJ Rkp. 1239 IV).jpg',
		caption='Early 15th-century Gothic manuscript leaf of Bertrand de La Tour\'s \'\'Sermones\'\' (ca. 1401–1420, [[Jagiellonian Library]], Kraków)',
		summary='Add early 15th-century manuscript folio of Bertrand de La Tour\'s Sermones (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Gabriel Bucelin',
		anchor='==Works==',
		place_before=False,
		filename='Gabriel Bucelin - Polonia et pars Silesiae miniature copperplate map (Ulm Johann Gorlin 1664, Polona ZZK 54 257 A).jpg',
		caption='Copperplate map \'\'Polonia et pars Silesiae\'\' by Gabriel Bucelin (Ulm: Johann Görlin, 1664)',
		summary='Add 1664 Ulm copperplate map Polonia et pars Silesiae by Gabriel Bucelin (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Julius Schulhoff',
		anchor='==Life and career==',
		place_before=False,
		filename='Julius Schulhoff - Barcarolle d apres Rossini Op. 59 (Warsaw Echo Muzyczne 1879 score page, Polona Mus.III.162.139 Cim.).jpg',
		caption='1879 Warsaw edition score page of Julius Schulhoff\'s \'\'Barcarolle d\'après Rossini\'\', Op. 59',
		summary='Add 1879 Warsaw edition score page of Julius Schulhoff\'s Barcarolle Op. 59 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='en',
		title='Alexandre Goria',
		anchor='==Music==',
		place_before=False,
		filename='Alexandre Edouard Goria - Grande Fantaisie de Concert sur Il Corsaro de Verdi Op. 48 (Mainz B. Schott ca. 1860 title page, Polona Mus.III.97.020).jpg',
		caption='Title page of Alexandre Goria\'s \'\'Grande Fantaisie de Concert\'\' on Verdi\'s \'\'Il corsaro\'\', Op. 48 (Mainz: Schott, ca. 1860)',
		summary='Add ca. 1860 Mainz Schott title page of Alexandre Goria\'s Op. 48 fantasy on Verdi\'s Il corsaro (Polona.pl / Wikimedia Commons)',
	),
)


def main() -> None:
	'''Apply Wave 57 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 57 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
