'''Embed verified Batch 93 Polona scans into zero/low-image direct-subject Wikipedia articles:
- pl:Paria (opera) [first image!] (ca. 1870 Warsaw Emanuel Kania Fantaisie sur l'opéra Paria Op. 37)
- de:Paria (Oper) (ca. 1870 Warsaw Emanuel Kania Fantaisie sur l'opéra Paria Op. 37)
- en:Marcus Antonius Muretus (1603 Ingolstadt Orationum M. Antonii Mureti volumen alterum)
- de:Marcus Antonius Muretus (1603 Ingolstadt Orationum M. Antonii Mureti volumen alterum)
- fr:Marc Antoine Muret (1603 Ingolstadt Orationum M. Antonii Mureti volumen alterum)
- en:Wilhelm Xylander (1603 Frankfurt Plutarch Moralia translated by Wilhelm Xylander)
- de:Jodocus Badius (November 1506 Lyon 27 MP Opera Salustiana with Jodocus Badius Ascensius commentary)
- fr:Justus Danckerts (ca. 1680 180 MP Justus Danckerts Ducatus Brabantiae tabula)
- en:Jabłonowski Palace (ante 1876 24 MP Konrad Brandel pre-1944 photo of Jabłonowski Palace / Warsaw City Hall)
- de:Ignacy Feliks Dobrzyński (1854 Warsaw Marsz żałobny Funeral March for Józef Elsner)
- en:Ignacy Feliks Dobrzyński (1854 Warsaw Marsz żałobny Funeral March for Józef Elsner)
- ru:Бахматович, Казимир (ca. 1836 Kazimierz Bachmatowicz three-panel Vilnius street scenes lithograph)
- pl:Wędrowiec (czasopismo) (17 October 1867 Wędrowiec Vol. 10 No. 250 front page with wood engraving of Jerusalem)

Saves deterministic receipts to `wave87_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave87_wiki_receipts.json')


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
		title='Paria (opera)',
		anchor='== Muzyka ==',
		place_before=False,
		filename='Emanuel Kania after Stanislaw Moniuszko - Fantaisie de concert sur l opera Paria Op. 37 (Warsaw Gebethner and Wolff ca. 1870 title page, Polona BJ Muz. 8010 III).jpg',
		caption='Strona tytułowa fantazji koncertowej \'\'Paria\'\' op. 37 [[Emanuel Kania|Emanuela Kani]] na motywach opery Stanisława Moniuszki (Warszawa, Gebethner i Wolff, ok. 1870)',
		summary='Dodanie strony tytułowej fantazji koncertowej na tematy z opery Paria (ok. 1870) ze zbiorów Biblioteki Jagiellońskiej (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
	WikiEmbed(
		lang='de',
		title='Paria (Oper)',
		anchor='=== Rezeption ===',
		place_before=False,
		filename='Emanuel Kania after Stanislaw Moniuszko - Fantaisie de concert sur l opera Paria Op. 37 (Warsaw Gebethner and Wolff ca. 1870 title page, Polona BJ Muz. 8010 III).jpg',
		caption='Titelseite der Konzertfantasie op. 37 von Emanuel Kania über Motive aus Moniuszkos Oper \'\'Paria\'\' (Warschau, Gebethner & Wolff, um 1870)',
		summary='Titelseite der Konzertfantasie über Moniuszkos Oper Paria (um 1870) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Marcus Antonius Muretus',
		anchor='==Works==',
		place_before=False,
		filename='Marc-Antoine Muret - Orationum M. Antonii Mureti presbyteri volumen alterum with Publilius Syrus Mimi (Ingolstadt Adam Sartorius 1603 title page, Polona SD XVII.2.1510).jpg',
		caption='Title page of Marc-Antoine Muret\'s \'\'Orationum volumen alterum\'\' with his edition of [[Publilius Syrus]]\'s \'\'Mimi\'\' (Ingolstadt, Adam Sartorius, 1603)',
		summary='Add 1603 Ingolstadt title page of Marc-Antoine Muret\'s Orationum volumen alterum (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Marcus Antonius Muretus',
		anchor='== Textausgaben, Übersetzungen, Kommentare ==',
		place_before=False,
		filename='Marc-Antoine Muret - Orationum M. Antonii Mureti presbyteri volumen alterum with Publilius Syrus Mimi (Ingolstadt Adam Sartorius 1603 title page, Polona SD XVII.2.1510).jpg',
		caption='Titelseite von Murets \'\'Orationum volumen alterum\'\' mit den \'\'Mimi\'\' des [[Publilius Syrus]] (Ingolstadt, Adam Sartorius, 1603)',
		summary='Titelseite von Murets Orationum volumen alterum (Ingolstadt 1603) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Marc Antoine Muret',
		anchor='== Publications ==',
		place_before=False,
		filename='Marc-Antoine Muret - Orationum M. Antonii Mureti presbyteri volumen alterum with Publilius Syrus Mimi (Ingolstadt Adam Sartorius 1603 title page, Polona SD XVII.2.1510).jpg',
		caption='Page de titre de l\'\'Orationum volumen alterum\'\' de Marc Antoine Muret accompagné des \'\'Mimi\'\' de [[Publilius Syrus]] (Ingolstadt, Adam Sartorius, 1603)',
		summary='Ajout de la page de titre de l\'Orationum volumen alterum de Marc Antoine Muret (Ingolstadt 1603, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Wilhelm Xylander',
		anchor='==Works==',
		place_before=False,
		filename='Plutarch translated by Wilhelm Xylander - Plutarchi Chaeronensis Moralia Quae Usurpantur (Frankfurt am Main Ruland and Roth 1603 title page, Polona BJ Bien. F. IV. 11a).jpg',
		caption='Title page of [[Plutarch]]\'s \'\'Moralia\'\' in Wilhelm Xylander\'s Latin translation with annotations (Frankfurt am Main, 1603)',
		summary='Add 1603 Frankfurt title page of Plutarch\'s Moralia translated by Wilhelm Xylander (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Jodocus Badius',
		anchor='== Werke ==',
		place_before=False,
		filename='Sallust with commentary by Jodocus Badius Ascensius - Opera Salustiana woodcut title page (Lyon Gueynard and Jean de Vingle November 1506 27 MP, Czartoryski 2348 III Cim).jpg',
		caption='Titelblatt der \'\'Opera Salustiana\'\' des [[Sallust]] mit Kommentar von Jodocus Badius Ascensius (Lyon, Jean de Vingle für Étienne Gueynard, November 1506)',
		summary='Titelblatt der Opera Salustiana mit Kommentar von Jodocus Badius (Lyon 1506) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='fr',
		title='Justus Danckerts',
		anchor='== Œuvres ==',
		place_before=False,
		filename='Justus Danckerts - Ducatus Brabantiae tabula 180 MP hand-colored map of the Duchy of Brabant (Amsterdam ca. 1680, Polona ZZK 4 016).jpg',
		caption='\'\'Ducatus Brabantiae tabula\'\', carte gravée et coloriée du [[duché de Brabant]] par Justus Danckerts (Amsterdam, vers 1680)',
		summary='Ajout de la carte Ducatus Brabantiae tabula de Justus Danckerts (vers 1680, Polona.pl / Wikimedia Commons)',
		thumb_kw='vignette',
		file_prefix='Fichier',
	),
	WikiEmbed(
		lang='en',
		title='Jabłonowski Palace',
		anchor='==History==',
		place_before=False,
		filename='Konrad Brandel - Ratusz L Hotel de Ville Jablonowski Palace Warsaw City Hall 24 MP pre-1944 albumen print (Warsaw ante 1876, Polona F.119183-III).jpg',
		caption='The Jabłonowski Palace serving as Warsaw City Hall (\'\'Ratusz\'\'), albumen photograph by [[Konrad Brandel]] (before 1876), shortly after its 1864–1869 Neo-Renaissance rebuilding',
		summary='Add pre-1876 Konrad Brandel historical photograph of the Jabłonowski Palace / Warsaw City Hall (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='de',
		title='Ignacy Feliks Dobrzyński',
		anchor='== Werke ==',
		place_before=False,
		filename='Ignacy Feliks Dobrzynski - Marsz zalobny Funeral March for Jozef Elsner piano edition (Warsaw J. V. Fleck 1854 title page, Polona Mus.III.127.952 Cim.).jpg',
		caption='Titelseite von Dobrzyńskis Trauermarsch (\'\'Marsz żałobny\'\') zum Begräbnis seines Lehrers [[Józef Elsner]] (Warschau, 1854)',
		summary='Titelseite von Dobrzyńskis Trauermarsch für Józef Elsner (Warschau 1854) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Ignacy Feliks Dobrzyński',
		anchor='==Life==',
		place_before=False,
		filename='Ignacy Feliks Dobrzynski - Marsz zalobny Funeral March for Jozef Elsner piano edition (Warsaw J. V. Fleck 1854 title page, Polona Mus.III.127.952 Cim.).jpg',
		caption='Title page of Dobrzyński\'s \'\'Marsz żałobny\'\' (Funeral March) composed for the 1854 Warsaw funeral of his teacher [[Józef Elsner]]',
		summary='Add 1854 Warsaw title page of Dobrzyński\'s Funeral March for Józef Elsner (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='File',
	),
	WikiEmbed(
		lang='ru',
		title='Бахматович, Казимир',
		anchor='== Творчество ==',
		place_before=False,
		filename='Kazimierz Bachmatowicz - Wilno typy uliczne three-panel Vilnius street life lithograph (ca. 1836, Polona G.11295).jpg',
		caption='«Вильно» (уличные сценки и типы), литография Казимира Бахматовича (около 1836)',
		summary='Добавлена литография Казимира Бахматовича «Вильно» (ок. 1836, Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='pl',
		title='Wędrowiec (czasopismo)',
		anchor='== Historia ==',
		place_before=False,
		filename='Wedrowiec Polish illustrated weekly Vol. 10 No. 250 with wood engraving of Jerusalem pilgrims (Warsaw Jozef Unger 17 October 1867 front page, Polona mf. 31302).jpg',
		caption='Strona tytułowa nr 250 tygodnika \'\'Wędrowiec\'\' z 17 października 1867 r. (wyd. [[Józef Unger]]) z drzeworytem przedstawiającym pielgrzymów pod Jerozolimą',
		summary='Dodanie strony tytułowej nr 250 tygodnika Wędrowiec z 1867 r. (Polona.pl / Wikimedia Commons)',
		thumb_kw='thumb',
		file_prefix='Plik',
	),
)


def main() -> None:
	'''Apply Wave 87 Wikipedia thumbnail embeds and write deterministic receipts.'''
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
	print(f'WAVE 87 COMPLETE: {len(receipts)} receipts saved to {RECEIPTS_PATH}', flush=True)


if __name__ == '__main__':
	main()
