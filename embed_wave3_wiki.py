'''Embed verified high-resolution Polona.pl Batch 5 historical maps into zero/low-image Wikipedia articles.

Strict guardrails:
- Never edits lt.wikipedia.org.
- Only embeds >= 800 px strictly direct-subject archival maps.
- Uses verified infobox parameters or standard |thumb| syntax.
- 100% idempotent and saves deterministic receipts to `wave3_wiki_receipts.json`.
'''

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import time
from typing import Any


RECEIPTS_PATH = Path('wave3_wiki_receipts.json')


@dataclass(frozen=True)
class WikiEmbedSpec:
	'''Specification for one surgical Wikipedia image embed.'''

	lang: str
	title: str
	filename: str
	mode: str  # 'infobox_param' or 'section_thumb' or 'after_infobox_thumb'
	caption: str
	summary: str
	param_name: str = ''
	caption_param: str = ''
	section_heading: str = ''


EMBEDS: tuple[WikiEmbedSpec, ...] = (
	WikiEmbedSpec(
		lang='pl',
		title='Powiat borysowski',
		filename='Map of Barysau County, Minsk Governorate (Mappa powiatu borysowskiego Minskey Gubernii), 1847 manuscript (Polona M-5929).jpg',
		mode='infobox_param',
		param_name='zdjęcie',
		caption_param='opis zdjęcia',
		caption='Rękopiśmienna mapa powiatu borysowskiego z 1847 roku (z polecenia marszałka Eustachego Tyszkiewicza)',
		summary='Dodanie archiwalnej mapy powiatu borysowskiego z 1847 roku (Polona.pl) do infoboksu',
	),
	WikiEmbedSpec(
		lang='be',
		title='Барысаўскі павет',
		filename='Map of Barysau County, Minsk Governorate (Mappa powiatu borysowskiego Minskey Gubernii), 1847 manuscript (Polona M-5929).jpg',
		mode='after_infobox_thumb',
		caption='Рукапісная карта Барысаўскага павета Мінскай губерні, 1847 год (з даручэння маршалка Яўстахія Тышкевіча)',
		summary='Даданне архіўнай рукапіснай карты Барысаўскага павета 1847 года (Polona.pl)',
	),
	WikiEmbedSpec(
		lang='pl',
		title='Powiat oszmiański',
		filename='Map of Asmiany County (Powiat oszmianski 1896) by Czeslaw Jankowski, 1896 (Polona ZZK 28 298).jpg',
		mode='infobox_param',
		param_name='zdjęcie',
		caption_param='opis zdjęcia',
		caption='Mapa powiatu oszmiańskiego z 1896 roku (Czesław Jankowski)',
		summary='Dodanie historycznej mapy powiatu oszmiańskiego z 1896 roku (Polona.pl) do infoboksu',
	),
	WikiEmbedSpec(
		lang='be',
		title='Ашмянскі павет (Расійская імперыя)',
		filename='Map of Asmiany County (Powiat oszmianski 1896) by Czeslaw Jankowski, 1896 (Polona ZZK 28 298).jpg',
		mode='section_thumb',
		section_heading='== Ураднікі павета ==',
		caption='Карта Ашмянскага павета 1896 года (Чэслаў Янкоўскі)',
		summary='Даданне гістарычнай карты Ашмянскага павета 1896 года (Polona.pl)',
	),
	WikiEmbedSpec(
		lang='pl',
		title='Powiat piński (I Rzeczpospolita)',
		filename='Pinsk County in Southern Lithuania (Powiat Pinski w Litwie Poludniowey), 1772 multicolor manuscript map after Rizzi Zannoni (Polona ZZK 2 021).jpg',
		mode='section_thumb',
		section_heading='== Podział administracyjny ==',
		caption='Rękopiśmienna mapa powiatu pińskiego z 1772 roku (według G. A. Rizzi Zannoniego)',
		summary='Dodanie rękopiśmiennej mapy powiatu pińskiego z 1772 roku (Polona.pl)',
	),
	WikiEmbedSpec(
		lang='uk',
		title='Пінський повіт (Велике князівство Литовське)',
		filename='Pinsk County in Southern Lithuania (Powiat Pinski w Litwie Poludniowey), 1772 multicolor manuscript map after Rizzi Zannoni (Polona ZZK 2 021).jpg',
		mode='section_thumb',
		section_heading='== Історія ==',
		caption='Рукописна карта Пінського повіту 1772 року (за Дж. А. Ріцці Дзанноні)',
		summary='Додавання архівної рукописної карти Пінського повіту 1772 року (Polona.pl)',
	),
	WikiEmbedSpec(
		lang='be',
		title='Рымдзюны',
		filename='Geometric manuscript estate plan of Rymdziuny (Vilna Governorate), 1872 (Polona ZZK 24 816).jpg',
		mode='section_thumb',
		section_heading='== Гісторыя ==',
		caption='Рукапісны геаметрычны план маёнтка Рымдзюны (Віленскі павет), 1872 год',
		summary='Даданне архіўнага плана маёнтка Рымдзюны 1872 года (Polona.pl)',
	),
	WikiEmbedSpec(
		lang='be-tarask',
		title='Рымдзюны',
		filename='Manuscript estate plan of Rymdziuny (Zenkowycz heirs, Vilna Governorate), 1808 (Polona ZZK 24 817).jpg',
		mode='section_thumb',
		section_heading='== Крыніцы ==',
		caption='Рукапісны плян маёнтку Рымдзюны спадкаемцаў Зянковіча, 1808 год',
		summary='Даданьне архіўнага пляну маёнтку Рымдзюны 1808 году (Polona.pl)',
	),
	WikiEmbedSpec(
		lang='pl',
		title='Bitwa pod Leśną',
		filename='Plan of the Battle of Lesnaya (28 September 1708), bilingual Russian-French lithograph, Saint Petersburg 1819 (Polona ZZK 3 480).jpg',
		mode='section_thumb',
		section_heading='== Bitwa ==',
		caption='Plan bitwy pod Leśną (28 września 1708), dwujęzyczna litografia wojskowa z 1819 roku',
		summary='Dodanie historycznego planu bitwy pod Leśną (1819, Polona.pl)',
	),
	WikiEmbedSpec(
		lang='uk',
		title='Битва під Лісною',
		filename='Plan of the Battle of Lesnaya (28 September 1708), bilingual Russian-French lithograph, Saint Petersburg 1819 (Polona ZZK 3 480).jpg',
		mode='section_thumb',
		section_heading='== Див. також ==',
		caption='План битви під Лісною 28 вересня 1708 року, двомовна військово-історична літографія 1819 року',
		summary='Додавання історичного плану битви під Лісною (1819, Polona.pl)',
	),
	WikiEmbedSpec(
		lang='uk',
		title='Огінський канал',
		filename='Geographical map of the canals in Lithuania and Belarus (Geographische Charte von den Kanaelen in Lithauen), pre-1848 (Polona ZZK 5 756).jpg',
		mode='section_thumb',
		section_heading='== Історія ==',
		caption='Історична карта судноплавних каналів Білорусі та Литви з Огінським каналом (до 1848 року)',
		summary='Додавання історичної карти каналів із зображенням Огінського каналу (Polona.pl)',
	),
)


FILE_PREFIX = {
	'be': 'Файл',
	'be-tarask': 'Файл',
	'uk': 'Файл',
	'pl': 'Plik',
	'en': 'File',
	'ru': 'Файл',
}


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Wave 3 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Wave 3 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def apply_embed(text: str, spec: WikiEmbedSpec) -> str | None:
	'''Insert the curated image cleanly into page wikitext, returning None if already present or unmatched.'''
	if spec.filename in text or spec.filename.replace(' ', '_') in text:
		return None

	ns = FILE_PREFIX[spec.lang]
	thumb_line = f'[[{ns}:{spec.filename}|thumb|{spec.caption}]]'

	if spec.mode == 'infobox_param':
		pat = re.compile(rf'^(\s*\|\s*{re.escape(spec.param_name)}\s*=\s*)$', re.MULTILINE)
		if not pat.search(text):
			raise ValueError(f'Empty infobox param |{spec.param_name}= not found in {spec.lang}:{spec.title}')
		updated = pat.sub(rf'\g<1>{spec.filename}', text, count=1)
		if spec.caption_param and spec.caption:
			cap_pat = re.compile(rf'^(\s*\|\s*{re.escape(spec.caption_param)}\s*=\s*)$', re.MULTILINE)
			updated = cap_pat.sub(rf'\g<1>{spec.caption}', updated, count=1)
		return updated

	if spec.mode == 'after_infobox_thumb':
		# Insert immediately after first template line like {{адміністрацыйная адзінка}}
		m = re.search(r'^\{\{[^\n]+\}\}\n', text, re.MULTILINE)
		if not m:
			raise ValueError(f'Lead template not found in {spec.lang}:{spec.title}')
		return text[:m.end()] + thumb_line + '\n' + text[m.end():]

	if spec.mode == 'section_thumb':
		if spec.section_heading not in text:
			raise ValueError(f'Section heading {spec.section_heading!r} not found in {spec.lang}:{spec.title}')
		if spec.section_heading in ('== Крыніцы ==', '== Див. також ==', '== Ураднікі павета =='):
			# Place right BEFORE references/see-also/officials section so it illustrates the main body cleanly
			return text.replace(spec.section_heading, f'{thumb_line}\n\n{spec.section_heading}', 1)
		return text.replace(spec.section_heading, f'{spec.section_heading}\n{thumb_line}', 1)

	raise ValueError(f'Unsupported mode: {spec.mode}')


def main() -> None:
	'''Apply all 11 surgical Wikipedia embeds sequentially and log deterministic receipts.'''
	os.environ.setdefault('PYWIKIBOT_DIR', '/home/vitaly/.pywikibot')
	import pywikibot

	receipts = load_receipts()
	done_keys = {(r['lang'], r['title']) for r in receipts if r.get('status') in ('embedded', 'already_present')}
	sites: dict[str, Any] = {}

	for spec in EMBEDS:
		assert spec.lang != 'lt', 'Refusing to edit lt.wikipedia.org'
		if (spec.lang, spec.title) in done_keys:
			print(f'SKIP already done {spec.lang}:{spec.title}', flush=True)
			continue
		if spec.lang not in sites:
			pywikibot.config.usernames['wikipedia'][spec.lang] = 'Vitaly Zdanevich'
			s = pywikibot.Site(spec.lang, 'wikipedia')
			s.login()
			sites[spec.lang] = s
		page = pywikibot.Page(sites[spec.lang], spec.title)
		if not page.exists():
			raise RuntimeError(f'Target Wikipedia page missing: {spec.lang}:{spec.title}')
		new_text = apply_embed(page.text, spec)
		if new_text is None:
			print(f'ALREADY PRESENT {spec.lang}:{spec.title}', flush=True)
			receipts.append({
				'lang': spec.lang,
				'title': spec.title,
				'file': spec.filename,
				'status': 'already_present',
			})
			save_receipts(receipts)
			continue
		page.text = new_text
		page.save(summary=spec.summary, minor=False)
		print(f'EMBEDDED {spec.lang}:{spec.title} <- {spec.filename}', flush=True)
		receipts.append({
			'lang': spec.lang,
			'title': spec.title,
			'file': spec.filename,
			'mode': spec.mode,
			'status': 'embedded',
		})
		save_receipts(receipts)
		time.sleep(2.0)

	print(f'WAVE 3 WIKI COMPLETE: {len(receipts)} entries logged', flush=True)


if __name__ == '__main__':
	main()
