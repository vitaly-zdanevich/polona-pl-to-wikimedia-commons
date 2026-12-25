'''Embed verified Batch 55 Polona scans into zero/low-image direct-subject Wikipedia articles:
- en:Giovanni Sulpizio da Veroli [first image on article!] (1486 Strasbourg incunabulum title page of De arte grammatica)
- de:Adam Erdmann Mirus [first image on article!] (1717 Bautzen Lexicon Antiquitatum Ecclesiasticarum title page)
- de:August Reinhard [first image on article!] (1878 Berlin Concertierende Trios for violoncello, harmonium & piano)
- en:Alexander Fesca (ca. 1850 Braunschweig Fantaisie et Variations sur La Sonnambula cover)
- de:Alexander Fesca (ca. 1850 Braunschweig Fantaisie et Variations sur La Sonnambula cover)
- en:Pyotr Shchurovsky (ca. 1880 St. Petersburg Darum! Op. 45 title page)
- ru:Щуровский, Пётр Андреевич (ca. 1880 St. Petersburg Darum! Op. 45 title page)
- en:Zygmunt Noskowski (1886-1891 Breslau Wędrowny grajek / Fahrender Spielmann Op. 18 illustrated cover)

Saves deterministic receipts to `wave49_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any

import pywikibot


RECEIPTS_PATH = Path('wave49_wiki_receipts.json')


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
		title='Giovanni Sulpizio da Veroli',
		anchor='==Biography==',
		place_before=False,
		filename='Giovanni Sulpizio da Veroli - De arte grammatica sive De octo partibus orationis (Strasbourg Johannes Gruninger 1486 Gothic-type incunabulum title page, Polona BJ St. Dr. Inc. 348).jpg',
		caption='Title page of the 1486 Strasbourg incunabulum edition of Giovanni Sulpizio da Veroli\'s \'\'De arte grammatica\'\' (Johannes Grüninger)',
		summary='Add 1486 Strasbourg incunabulum title page of Giovanni Sulpizio da Veroli\'s De arte grammatica (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Adam Erdmann Mirus',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Adam Erdmann Mirus - Lexicon Antiquitatum Ecclesiasticarum (Bautzen David Richter 1717 red-and-black title page, Polona BJ St. Dr. 910436 I).jpg',
		caption='Titelblatt des \'\'Lexicon Antiquitatum Ecclesiasticarum\'\' von Adam Erdmann Mirus (Bautzen: David Richter, 1717)',
		summary='Titelblatt des Lexicon Antiquitatum Ecclesiasticarum (Bautzen, 1717) von Adam Erdmann Mirus ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='de',
		title='August Reinhard',
		anchor='== Reinhard und das Harmonium ==',
		place_before=False,
		filename='August Reinhard - Concertierende Trios for violoncello harmonium and piano (Berlin Carl Simon 1878 sheet music cover, Polona Mus.III.160.588).jpg',
		caption='Titelblatt von August Reinhards \'\'Concertierenden Trios\'\' für Violoncello, Harmonium und Klavier (Berlin: Carl Simon, 1878)',
		summary='Titelblatt von August Reinhards Concertierenden Trios für Harmonium (Berlin, 1878) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Alexander Fesca',
		anchor='==Works (partial list)==',
		place_before=False,
		filename='Alexander Fesca - Fantaisie et Variations sur La Sonnambula de Bellini (Braunschweig G. M. Meyer ca. 1850 ornamental title page, Polona Mus.III.87.773).jpg',
		caption='Title page of Alexander Fesca\'s \'\'Fantaisie et Variations\'\' on themes from [[Vincenzo Bellini|Bellini]]\'s \'\'La sonnambula\'\' (Braunschweig, ca. 1850)',
		summary='Add ca. 1850 sheet music title page of Alexander Fesca\'s Fantaisie et Variations on Bellini\'s La Sonnambula (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='de',
		title='Alexander Fesca',
		anchor='== Werke (Auswahl) ==',
		place_before=False,
		filename='Alexander Fesca - Fantaisie et Variations sur La Sonnambula de Bellini (Braunschweig G. M. Meyer ca. 1850 ornamental title page, Polona Mus.III.87.773).jpg',
		caption='Titelblatt von Alexander Fescas \'\'Fantaisie et Variations\'\' über Bellinis \'\'La sonnambula\'\' (Braunschweig, um 1850)',
		summary='Titelblatt von Alexander Fescas Fantaisie et Variations über Bellinis La Sonnambula (um 1850) ergänzt (Polona.pl / Wikimedia Commons)',
		thumb_kw='mini',
		file_prefix='Datei',
	),
	WikiEmbed(
		lang='en',
		title='Pyotr Shchurovsky',
		anchor='== Works ==',
		place_before=False,
		filename='Pyotr Shchurovsky - Darum Reponse au Warum de R. Schumann Fantasiestuck Op. 45 (Saint Petersburg A. Johansen ca. 1880 title page, Polona Mus.III.97.722).jpg',
		caption='Title page of Pyotr Shchurovsky\'s piano fantasy \'\'Darum! Réponse au "Warum" de R. Schumann\'\', Op. 45 (Saint Petersburg, ca. 1880)',
		summary='Add ca. 1880 Saint Petersburg title page of Pyotr Shchurovsky\'s Darum! Op. 45 (Polona.pl / Wikimedia Commons)',
	),
	WikiEmbed(
		lang='ru',
		title='Щуровский, Пётр Андреевич',
		anchor='== Семья ==',
		place_before=True,
		filename='Pyotr Shchurovsky - Darum Reponse au Warum de R. Schumann Fantasiestuck Op. 45 (Saint Petersburg A. Johansen ca. 1880 title page, Polona Mus.III.97.722).jpg',
		caption='Титульный лист фортепианной фантазии П. А. Щуровского «Darum!» (ор. 45), Санкт-Петербург, ок. 1880',
		summary='Добавлен титульный лист издания фантазии П. А. Щуровского «Darum!» ор. 45 (ок. 1880, Polona.pl / Викисклад)',
		thumb_kw='thumb',
		file_prefix='Файл',
	),
	WikiEmbed(
		lang='en',
		title='Zygmunt Noskowski',
		anchor='==Selected works==',
		place_before=False,
		filename='Zygmunt Noskowski - Wedrowny grajek Fahrender Spielmann mazurkas for chorus and piano four hands Op. 18 (Breslau Julius Hainauer 1886-1891 illustrated cover, Polona Mus.III.75.585).jpg',
		caption='Illustrated Polish–German cover of Zygmunt Noskowski\'s \'\'Wędrowny grajek / Fahrender Spielmann\'\' Op. 18 (Breslau: Julius Hainauer, 1886–1891)',
		summary='Add 1886-1891 illustrated cover of Zygmunt Noskowski\'s Wędrowny grajek Op. 18 (Polona.pl / Wikimedia Commons)',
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

	print(f'WAVE 49 WIKI COMPLETE: {len(receipts)} articles embedded', flush=True)


if __name__ == '__main__':
	main()
