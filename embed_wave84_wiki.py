'''Embed verified Batch 90 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Michał Falkener [first image!] (29 May 1507 Kraków 28 MP Introductorium astronomiae Cracoviense title page)
- fr:Jan Nepomucen Umiński [first image!] (Ignacy Krieger photographic portrait of General Jan Nepomucen Umiński)
- de:Jan von Stobnica (1513 Kraków Florian Ungler title page of Introductio in Ptholomei Cosmographiam)
- en:Stanisław Sarnicki (1587 Kraków Aleksy Rodecki Senate dedication leaf of Annales)
- de:Bartosz Paprocki (1588 Prague title page of Pamięć nierządu w Polszcze)
- en:Edward Wells (theologian) (ca. 1700 Oxford 142 MP hand-colored map of Poland, Hungary, Walachia, and Moldavia)
- en:Second battle of Wawer (Georg Benedikt Wunder hand-colored lithograph of the 31 March 1831 battle)
- fr:Bataille d'Iganie (Georg Benedikt Wunder hand-colored lithograph of the 10 April 1831 battle)
- fr:Antoni Oleszczyński (ca. 1834 Paris engraving of Malbork Castle and Konrad von Wallenrode)
- fr:Bataille de Peterwardein (1716 48 MP engraved battlefield plan of Petrovaradin)

Saves deterministic receipts to `wave84_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave84_wiki_receipts.json')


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
		title='Michał Falkener',
		anchor='== Works ==',
		place_before=False,
		filename='Michal Falkener of Wroclaw - Introductorium astronomiae Cracoviense elucidans almanach heraldic woodcut (Krakow Jan Haller 29 May 1507 28 MP title page, Polona SD XVI.Qu.916).jpg',
		caption='Title page of Michał Falkener\'s \'\'Introductorium astronomiae Cracoviense elucidans almanach\'\' (Kraków, [[Jan Haller]], 29 May 1507), with woodcut arms of Poland, Lithuania, and Kraków Academy',
		summary='Add 1507 Kraków title page of Michał Falkener\'s Introductorium astronomiae Cracoviense (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Jan Nepomucen Umiński',
		anchor='== Biographie ==',
		place_before=False,
		filename='Ignacy Krieger - Portrait of Polish General Jan Nepomucen Uminski albumen carte-de-visite (Krakow ante 1889, Polona F.120642).jpg',
		caption='Portrait du général Jan Nepomucen Umiński (tirage sur papier albuminé d\'[[Ignacy Krieger]], Cracovie)',
		summary='Ajout d\'un portrait photographique historique du général Jan Nepomucen Umiński (Ignacy Krieger, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='de',
		title='Jan von Stobnica',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Jan of Stobnica - Introductio in Ptholomei Cosmographiam cum longitudinibus et latitudinibus (Krakow Florian Ungler 1513 title page, Polona mf. B123).jpg',
		caption='Titelseite von Jan von Stobnicas \'\'Introductio in Ptholomei Cosmographiam\'\' (Krakau, [[Florian Ungler]], 1513)',
		summary='Titelseite von Jan von Stobnicas Introductio in Ptholomei Cosmographiam (Krakau 1513) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Stanisław Sarnicki',
		anchor='== Published works ==',
		place_before=False,
		filename='Stanislaw Sarnicki - Annales sive De origine et rebus gestis Polonorum et Lituanorum libri octo (Krakow Aleksy Rodecki 1587 Senate dedication leaf, Polona SD XVI.F.422).jpg',
		caption='Senate dedication leaf of Stanisław Sarnicki\'s \'\'Annales sive De origine et rebus gestis Polonorum et Lituanorum\'\' (Kraków, Aleksy Rodecki, 1587)',
		summary='Add 1587 Kraków dedication leaf of Stanisław Sarnicki\'s Annales (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Bartosz Paprocki',
		anchor='== Werke ==',
		place_before=False,
		filename='Bartosz Paprocki - Pamiec nierzadu w Polszcze przez dwie fakcye uczynionego w roku 1587 (Prague Jan Schumann 1588 title page, Polona BJ St. Dr. Cim. 5036).jpg',
		caption='Titelseite von Bartosz Paprockis politischer Schrift \'\'Pamięć nierządu w Polszcze\'\' (Prag, 1588)',
		summary='Titelseite von Bartosz Paprockis Pamięć nierządu w Polszcze (Prag 1588) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Edward Wells (theologian)',
		anchor='==Works==',
		place_before=False,
		filename='Edward Wells engraved by Benjamin Cole - A new map of present Poland Hungary Walachia Moldavia Little Tartary 142 MP hand-colored map (Oxford ca. 1700, Polona ZZK 25 061).jpg',
		caption='Edward Wells\'s \'\'A new map of present Poland, Hungary, Walachia, Moldavia, Little Tartary &c.\'\' (Oxford, ca. 1700), engraved by Benjamin Cole',
		summary='Add ca. 1700 Oxford map of Poland and Hungary by Edward Wells (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='en',
		title='Second battle of Wawer',
		anchor='==See also==',
		place_before=True,
		filename='Georg Benedikt Wunder - Die Schlacht von Wawr am 31 Marz 1831 Second Battle of Wawer hand-colored lithograph (Nuremberg Friedrich Campe 1831-1846, Polona G.65963).jpg',
		caption='Contemporary hand-colored Nuremberg lithograph of the Second Battle of Wawer (31 March 1831) by Georg Benedikt Wunder',
		summary='Add 19th-century hand-colored lithograph of the Second Battle of Wawer by Georg Benedikt Wunder (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='fr',
		title='Bataille d\'Iganie',
		anchor='== Liens externes ==',
		place_before=True,
		filename='Georg Benedikt Wunder - Die Schlacht von Iganie am 10 April 1831 Battle of Iganie hand-colored lithograph (Nuremberg Friedrich Campe 1831-1846, Polona G.65962).jpg',
		caption='Lithographie coloriée de la bataille d\'Iganie (10 avril 1831) par Georg Benedikt Wunder (Nuremberg, Friedrich Campe)',
		summary='Ajout d\'une lithographie coloriée du XIXe siècle de la bataille d\'Iganie par Georg Benedikt Wunder (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='fr',
		title='Antoni Oleszczyński',
		anchor='== Collections et œuvres ==',
		place_before=False,
		filename='Antoni Oleszczynski - Habitations des chevaliers Teutons a Marienbourg et le portrait de Konrad von Wallenrode engraving (Paris ca. 1834, Polona G.1875).jpg',
		caption='Gravure d\'Antoni Oleszczyński représentant le château de Marienbourg et le portrait du grand maître [[Konrad von Wallenrode]] (Paris, vers 1834)',
		summary='Ajout d\'une gravure d\'Antoni Oleszczyński (vers 1834, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='fr',
		title='Bataille de Peterwardein',
		anchor='== Bataille et conséquences ==',
		place_before=False,
		filename='Battle of Petrovaradin 5 August 1716 Geometrischer Entwurff und Plan der Bataille bey Peterwardein 48 MP battlefield plan (1716, Polona BJ Graf. I. 23847).jpg',
		caption='Plan gravé contemporain de la bataille de Peterwardein du 5 août 1716 (\'\'Geometrischer Entwurff und Plan...\'\', 1716)',
		summary='Ajout d\'un plan gravé contemporain de la bataille de Peterwardein de 1716 (Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
)


def main() -> None:
	'''Apply Wave 84 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 84 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
