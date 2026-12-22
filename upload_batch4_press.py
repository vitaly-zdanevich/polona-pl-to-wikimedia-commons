'''Create Wikidata-linked Commons categories and upload Polona.pl Batch 4 (12 Belarusian historical periodicals + 1933 almanac).

Every uploaded periodical is placed in a dedicated Commons category connected to
its Wikidata item via P373, commonswiki sitelink, and {{Wikidata Infobox}}.
Saves receipts to `batch4_receipts.json` and `batch4_press_categories.json`.
'''

from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Any

from PIL import Image

import commons_ops
from polona_client import PolonaClient, parse_search_hit
import rights
import wikidata_ops


Image.MAX_IMAGE_PIXELS = None
B4_META = Path('downloads/batch4_belarusian_print/meta.json')
B4B_META = Path('downloads/batch4b_belarusian_classics/meta.json')
FULL_DIR = Path('downloads/batch4_full')
RECEIPTS_PATH = Path('batch4_receipts.json')
CATS_RECEIPTS_PATH = Path('batch4_press_categories.json')


@dataclass(frozen=True)
class PressCategorySpec:
	'''Specification for creating and Wikidata-linking one periodical category.'''

	category_name: str
	parent_categories: tuple[str, ...]
	existing_qid: str = ''
	# Used only when existing_qid is empty to create a new Wikidata item
	label_en: str = ''
	label_be: str = ''
	label_pl: str = ''
	desc_en: str = ''
	desc_be: str = ''
	instance_of_qid: str = 'Q11032'  # newspaper (Q41298 = magazine)
	inception_year: int | None = None
	place_qid: str = 'Q216'  # Vilnius
	lang_qid: str = 'Q9091'  # Belarusian


@dataclass(frozen=True)
class CuratedPressItem:
	'''Curated upload specification for one Polona Batch 4 periodical front page or almanac.'''

	source_pool: str
	idx: int
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	date_override: str
	anonymous_published_country: str
	author_override: str = ''
	press_category_name: str = ''


PRESS_CATEGORIES: tuple[PressCategorySpec, ...] = (
	PressCategorySpec(
		category_name='Biełaruski Front (newspaper)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius'),
		existing_qid='Q13028796',
	),
	PressCategorySpec(
		category_name='Biełaruski Radny',
		parent_categories=('Belarusian-language magazines', 'Belarusian-language newspapers', 'Newspapers published in Vilnius'),
		existing_qid='Q13028788',
	),
	PressCategorySpec(
		category_name='Asva (magazine)',
		parent_categories=('Belarusian-language magazines', 'Magazines of Belarus', 'Newspapers published in Vilnius'),
		existing_qid='Q13028561',
	),
	PressCategorySpec(
		category_name='Biełaruskaja Dola (1925)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius'),
		existing_qid='Q13028719',
	),
	PressCategorySpec(
		category_name='Biełaruski Klič (1930)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius'),
		existing_qid='Q13028782',
	),
	PressCategorySpec(
		category_name='Naša Praca (1927)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius'),
		existing_qid='Q32128915',
	),
	PressCategorySpec(
		category_name='Narod (1927–1929 newspaper)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius'),
		label_en='Narod',
		label_be='Народ',
		label_pl='Narod',
		desc_en='Belarusian-language newspaper published in Vilnius (1927–1929), organ of the Belarusian Peasant Party',
		desc_be='беларуская газета, орган Беларускай сялянскай партыі, выдавалася ў Вільні ў 1927–1929 гадах',
		instance_of_qid='Q11032',
		inception_year=1927,
		place_qid='Q216',
		lang_qid='Q9091',
	),
	PressCategorySpec(
		category_name='Zorka (1939 magazine)',
		parent_categories=('Belarusian-language magazines', 'Magazines of Belarus', 'Newspapers published in Vilnius'),
		label_en='Zorka',
		label_be='Зорка',
		label_pl='Zorka',
		desc_en='Belarusian-language children\'s magazine published in Vilnius (1938–1939) as a supplement to Chryścijanskaja Dumka',
		desc_be='беларускі дзіцячы часопіс, дадатак да «Хрысціянскай думкі», выдаваўся ў Вільні ў 1938–1939 гадах',
		instance_of_qid='Q41298',
		inception_year=1938,
		place_qid='Q216',
		lang_qid='Q9091',
	),
	PressCategorySpec(
		category_name='Golos Polesya (Luninets)',
		parent_categories=('Newspapers of Belarus',),
		label_en='Golos Polesya',
		label_be='Голас Палесся',
		label_pl='Głos Polesia',
		desc_en='weekly Russian-language newspaper published in Luninets, Polesie (1928)',
		desc_be='штотыднёвая грамадска-палітычная газета, выдавалася ў Лунінцы ў 1928 годзе',
		instance_of_qid='Q11032',
		inception_year=1928,
		place_qid='Q954007',  # Luninets
		lang_qid='Q7737',  # Russian
	),
	PressCategorySpec(
		category_name='Kooperacja (1921 Vilnius newspaper)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers published in Vilnius'),
		label_en='Kooperacja',
		label_be='Каператыўная газэта (Kooperacja)',
		label_pl='Kooperacja',
		desc_en='multilingual Polish-Belarusian-Russian cooperative newspaper published in Vilnius (1921)',
		desc_be='шматмоўная (польска-беларуска-руская) кааператыўная газета, выдавалася ў Вільні ў 1921 годзе',
		instance_of_qid='Q11032',
		inception_year=1921,
		place_qid='Q216',
		lang_qid='Q9091',
	),
)


BATCH4_ITEMS: tuple[CuratedPressItem, ...] = (
	CuratedPressItem(
		source_pool='b4',
		idx=1,
		stem='Da Zlucennia (Belarusian religious magazine), 1936 no. 3-4 (51-52) cover (Polona P.11803 A)',
		description_en='Front cover of the Belarusian religious periodical "Da Zlučeńnia" (Да Злучэньня), Year 5, No. 3–4 (51–52), March–April 1936, published by the Jesuit Eastern Mission in Albertyn/Wilno.',
		description_be='Вокладка беларускага рэлігійнага часопіса «Да Злучэньня», год V, № 3–4 (51–52), сакавік–красавік 1936 года, выдавецтва Таварыства Ісусавага, Вільня / Альбярцін.',
		categories=('Da zlučennia', 'Belarusian-language magazines', '1936 in Belarus'),
		date_override='March–April 1936',
		anonymous_published_country='PL_URAA_1996',
		author_override='Wydaviectva Tavarystva Isusavaha (Jesuit Eastern Mission)',
		press_category_name='Da zlučennia',
	),
	CuratedPressItem(
		source_pool='b4',
		idx=2,
		stem='Zlucennie (Belarusian Lacinka religious monthly), May 1938 no. 5 cover (Polona P.16290 A)',
		description_en='Front cover of the Belarusian Łacinka religious monthly "Złučeńnie" (continuation of "Da Zlučeńnia"), Year 1, No. 5, May 1938, published by the Jesuit Eastern Mission in Warsaw.',
		description_be='Вокладка беларускага рэлігійнага месячніка лацінкай «Złučeńnie» (працяг «Да Злучэньня»), год I, № 5, май 1938 года, выдавецтва Усходняй місіі айцоў езуітаў, Варшава.',
		categories=('Da zlučennia', 'Belarusian-language magazines', '1938 in Belarus'),
		date_override='May 1938',
		anonymous_published_country='PL_URAA_1996',
		author_override='Wydaviectwa Ŭschodniaje Misji oo. Jezuitaŭ',
		press_category_name='Da zlučennia',
	),
	CuratedPressItem(
		source_pool='b4',
		idx=4,
		stem='Golos Polesya (Luninets weekly newspaper), 26 January 1928 no. 2 front page (Polona P.21504 A)',
		description_en='Front page of the weekly newspaper "Golos Poles\'ia" (Голос Полесья), Year 1, No. 2, 26 January 1928, published in Luninets (Polesie, Belarus).',
		description_be='Першая старонка штотыднёвай газеты «Голос Полесья», год I, № 2 (26 студзеня 1928 года), Лунінец (Палессе, Беларусь).',
		categories=('Golos Polesya (Luninets)', '1928 in Belarus'),
		date_override='1928-01-26',
		anonymous_published_country='PL',
		press_category_name='Golos Polesya (Luninets)',
	),
	CuratedPressItem(
		source_pool='b4',
		idx=5,
		stem='Kooperacja - Kaperatyunaja Hazeta (Vilnius), 8 July 1921 no. 1-2 front page (Polona P.72130 A)',
		description_en='Front page of the trilingual Polish-Belarusian-Russian cooperative newspaper "Kooperacja / Каператыўная Газэта", Year 1, No. 1–2, 8 July 1921, published by the Vilnius Union of Cooperatives.',
		description_be='Першая старонка польска-беларуска-рускай кааператыўнай газеты «Kooperacja / Каператыўная Газэта», год I, № 1–2 (8 ліпеня 1921 года), Вільня.',
		categories=('Kooperacja (1921 Vilnius newspaper)', '1921 in Belarus'),
		date_override='1921-07-08',
		anonymous_published_country='PL',
		author_override='Wileński Związek Kooperatyw',
		press_category_name='Kooperacja (1921 Vilnius newspaper)',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=1,
		stem='Bielaruski Front (Vilnius Belarusian newspaper), 5 August 1938 no. 8 front page (Polona P.38172 A)',
		description_en='Front page of the Belarusian newspaper "Biełaruski Front" (Беларускі Фронт), Year 3, No. 8 (5 August 1938), published in Vilnius.',
		description_be='Першая старонка беларускай газеты «Беларускі Фронт», год III, № 8 (5 жніўня 1938 года), Вільня.',
		categories=('Biełaruski Front (newspaper)', '1938 in Belarus'),
		date_override='1938-08-05',
		anonymous_published_country='PL_URAA_1996',
		press_category_name='Biełaruski Front (newspaper)',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=2,
		stem='Bielaruski Radny (Vilnius Belarusian periodical), 7 November 1928 no. 8 front page (Polona P.21014 A)',
		description_en='Front page of the Belarusian local-government periodical "Biełaruski Radny" (Беларускі Радны), Year 2, No. 8 (10), 7 November 1928, published in Vilnius.',
		description_be='Першая старонка беларускага часопіса па самаўрадавых справах «Беларускі Радны», год II, № 8 (10), 7 лістапада 1928 года, Вільня.',
		categories=('Biełaruski Radny', '1928 in Belarus'),
		date_override='1928-11-07',
		anonymous_published_country='PL',
		press_category_name='Biełaruski Radny',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=3,
		stem='Narod (Belarusian Peasant Party newspaper, Vilnius), 8 February 1928 no. 5 front page (Polona P.40115 A)',
		description_en='Front page of the Belarusian Łacinka newspaper "Narod" (organ of the Belarusian Peasant Party), Year 2, No. 5, February 1928, published in Vilnius.',
		description_be='Першая старонка беларускай лацінкавай газеты «Narod» (орган Беларускай сялянскай партыі), год II, № 5, люты 1928 года, Вільня.',
		categories=('Narod (1927–1929 newspaper)', '1928 in Belarus'),
		date_override='1928-02-08',
		anonymous_published_country='PL',
		press_category_name='Narod (1927–1929 newspaper)',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=4,
		stem='Asva (Belarusian satirical magazine, Vilnius), 25 April 1934 no. 3 front page (Polona P.20932 A)',
		description_en='Front page of the Belarusian satirical and humor biweekly "Asva" (АСВА), Year 1, No. 3, 25 April 1934, published in Vilnius.',
		description_be='Першая старонка беларускага сатырычна-гумарыстычнага двухтыднёвіка «Асва», год I, № 3 (25 красавіка 1934 года), Вільня.',
		categories=('Asva (magazine)', '1934 in Belarus'),
		date_override='1934-04-25',
		anonymous_published_country='PL_URAA_1996',
		press_category_name='Asva (magazine)',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=5,
		stem='Bielaruskaja Dola (Vilnius Belarusian newspaper), 3 February 1925 no. 13 front page (Polona P.101925 A)',
		description_en='Front page of the Belarusian newspaper "Biełaruskaja Dola" (Беларуская Доля), Year 1, No. 13, 3 February 1925, published in Vilnius.',
		description_be='Першая старонка беларускай газеты «Беларуская Доля», год I, № 13 (3 лютага 1925 года), Вільня.',
		categories=('Biełaruskaja Dola (1925)', '1925 in Belarus'),
		date_override='1925-02-03',
		anonymous_published_country='PL',
		press_category_name='Biełaruskaja Dola (1925)',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=6,
		stem='Bielaruski Klic (Vilnius Belarusian Lacinka newspaper), 7 November 1930 no. 2 front page (Polona P.38174 A)',
		description_en='Front page of the Belarusian Łacinka newspaper "Biełaruski Klič", Year 1, No. 2, 7 November 1930 (post-confiscation edition), published in Vilnius.',
		description_be='Першая старонка беларускай лацінкавай газеты «Biełaruski Klič», год I, № 2 (7 лістапада 1930 года, пасля канфіскацыі), Вільня.',
		categories=('Biełaruski Klič (1930)', '1930 in Belarus'),
		date_override='1930-11-07',
		anonymous_published_country='PL',
		press_category_name='Biełaruski Klič (1930)',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=7,
		stem='Bielaruski Kalendar na 1933 hod (Vilnius Belarusian almanac cover) (Polona P.267648 A)',
		description_en='Illustrated front cover of the Belarusian annual almanac "Biełaruski Kalendar na 1933 hod" (Беларускі Календар 1933), published by Ja. Malecki in Vilnius, 1933.',
		description_be='Ілюстраваная вокладка штогадовага выдання «Беларускі Календар на 1933 год», выдавецтва Я. Малецкага, Вільня, 1933 год.',
		categories=('Belarusian books', '1933 in Belarus'),
		date_override='1933',
		anonymous_published_country='PL_URAA_1996',
		author_override='Vydannie Ja. Maleckaha (Vilnius)',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=8,
		stem='Nasa Praca (Vilnius Belarusian newspaper), 19 October 1927 no. 6 front page (Polona P.39050 A)',
		description_en='Front page of the Belarusian newspaper "Naša Praca" (Наша Праца), Year 1, No. 6, 19 October 1927, published in Vilnius.',
		description_be='Першая старонка беларускай газеты «Наша Праца», год I, № 6 (19 кастрычніка 1927 года), Вільня.',
		categories=('Naša Praca (1927)', '1927 in Belarus'),
		date_override='1927-10-19',
		anonymous_published_country='PL',
		press_category_name='Naša Praca (1927)',
	),
	CuratedPressItem(
		source_pool='4b',
		idx=9,
		stem='Zorka (Belarusian Lacinka childrens magazine, Vilnius), January 1939 no. 1 (12) front page (Polona P.1646 A)',
		description_en='Illustrated front page of the Belarusian Łacinka children\'s magazine "Zorka" (supplement to "Chryścijanskaja Dumka"), Year 2, No. 1 (12), January 1939, published in Vilnius.',
		description_be='Ілюстраваная першая старонка беларускага дзіцячага часопіса лацінкай «Zorka» (дадатак да «Хрысціянскай думкі»), год II, № 1 (12), студзень 1939 года, Вільня.',
		categories=('Zorka (1939 magazine)', '1939 in Belarus'),
		date_override='January 1939',
		anonymous_published_country='PL_URAA_1996',
		press_category_name='Zorka (1939 magazine)',
	),
)


def ensure_press_categories_and_wikidata() -> dict[str, str]:
	'''Create missing Wikidata items and Commons categories, linking every periodical category via P373 + sitelink.'''
	os.environ.setdefault('PYWIKIBOT_DIR', '/home/vitaly/.pywikibot')
	import pywikibot

	pywikibot.config.usernames['commons']['commons'] = 'Vitaly Zdanevich'
	pywikibot.config.usernames['wikidata']['wikidata'] = 'Vitaly Zdanevich'
	csite = pywikibot.Site('commons', 'commons')
	csite.login()
	wd = pywikibot.Site('wikidata', 'wikidata')
	wd.login()

	mapping: dict[str, str] = {'Da zlučennia': 'Q6485581'}
	if CATS_RECEIPTS_PATH.exists():
		mapping.update(json.loads(CATS_RECEIPTS_PATH.read_text(encoding='utf-8')))

	for spec in PRESS_CATEGORIES:
		qid = spec.existing_qid or mapping.get(spec.category_name, '')
		if not qid:
			# Create Commons category first (without QID), then create Wikidata item atomically with all claims + P373 + sitelink, then add {{Wikidata Infobox}}
			cat_page = pywikibot.Category(csite, f'Category:{spec.category_name}')
			parents = '\n'.join(f'[[Category:{p}]]' for p in spec.parent_categories)
			if not cat_page.exists():
				cat_page.text = f'{{{{Wikidata Infobox}}}}\n\n{parents}\n'
				cat_page.save(summary=f'Create category for periodical {spec.category_name}')
				print(f'CREATED COMMONS Category:{spec.category_name}', flush=True)

			claims_json: list[dict[str, Any]] = []
			for prop, target_qid in (('P31', spec.instance_of_qid), ('P407', spec.lang_qid), ('P291', spec.place_qid)):
				c = pywikibot.Claim(wd, prop)
				c.setTarget(pywikibot.ItemPage(wd, target_qid))
				claims_json.append(c.toJSON())
			if spec.inception_year:
				c_inc = pywikibot.Claim(wd, 'P571')
				c_inc.setTarget(pywikibot.WbTime(year=spec.inception_year))
				claims_json.append(c_inc.toJSON())
			c_cat = pywikibot.Claim(wd, 'P373')
			c_cat.setTarget(spec.category_name)
			claims_json.append(c_cat.toJSON())

			new_item = pywikibot.ItemPage(wd)
			data: dict[str, Any] = {
				'labels': {'en': spec.label_en, 'be': spec.label_be, 'pl': spec.label_pl},
				'descriptions': {'en': spec.desc_en, 'be': spec.desc_be},
				'claims': claims_json,
				'sitelinks': {'commonswiki': {'site': 'commonswiki', 'title': f'Category:{spec.category_name}'}},
			}
			new_item.editEntity(data, summary=f'Create Wikidata item for historical periodical {spec.label_en} linked to Commons')
			qid = new_item.id
			mapping[spec.category_name] = qid
			CATS_RECEIPTS_PATH.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
			print(f'CREATED+LINKED WIKIDATA {qid} <-> Category:{spec.category_name} (atomic)', flush=True)
			time.sleep(1.0)
			continue

		mapping[spec.category_name] = qid
		CATS_RECEIPTS_PATH.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

		cat_page = pywikibot.Category(csite, f'Category:{spec.category_name}')
		if not cat_page.exists():
			parents = '\n'.join(f'[[Category:{p}]]' for p in spec.parent_categories)
			cat_page.text = f'{{{{Wikidata Infobox|qid={qid}}}}}\n\n{parents}\n'
			cat_page.save(summary=f'Create category for periodical {spec.category_name} linked to Wikidata {qid}')
			print(f'CREATED COMMONS Category:{spec.category_name} -> {qid}', flush=True)

		res = wikidata_ops.link_commons_category_to_wikidata(
			qid,
			spec.category_name,
			f'Link Commons Category:{spec.category_name} to {qid}',
		)
		print(f'LINKED {qid} <-> Category:{spec.category_name}: {res}', flush=True)
		time.sleep(1.0)

	CATS_RECEIPTS_PATH.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	return mapping


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 4 receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 4 receipts cleanly to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
	'''Create periodical categories/Wikidata links and upload all 13 Batch 4 items sequentially.'''
	cat_qids = ensure_press_categories_and_wikidata()

	pools = {
		'b4': {int(r['idx']): r for r in json.loads(B4_META.read_text(encoding='utf-8'))},
		'4b': {int(r['idx']): r for r in json.loads(B4B_META.read_text(encoding='utf-8'))},
	}
	client = PolonaClient()
	FULL_DIR.mkdir(parents=True, exist_ok=True)

	receipts = load_receipts()
	done_oids = {str(r['object_id']) for r in receipts if r.get('status') in ('uploaded', 'skipped_sha1')}

	for spec in BATCH4_ITEMS:
		raw_row = pools[spec.source_pool][spec.idx]
		hit = raw_row.get('raw_search_hit') or {}
		rec = parse_search_hit(hit, raw_row['raw_object_json'])
		rec = replace(
			rec,
			old_id=rec.old_id or str(raw_row.get('old_id') or ''),
			call_number=rec.call_number or str(raw_row.get('call_number') or ''),
			start_year=rec.start_year or raw_row.get('start_year'),
			end_year=rec.end_year or raw_row.get('end_year'),
			title=rec.title or str(raw_row.get('title') or ''),
		)
		if rec.object_id in done_oids:
			print(f'SKIP already processed {spec.source_pool}#{spec.idx:02d} {rec.object_id}', flush=True)
			continue

		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			anonymous_published_country=spec.anonymous_published_country,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected {spec.source_pool}#{spec.idx:02d} ({rec.title}): {decision.reason}')

		tile0 = rec.tiles[0]
		local_path = FULL_DIR / f'{spec.source_pool}_{spec.idx:02d}_{rec.object_id[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10000:
			raw_bytes = local_path.read_bytes()
			sha1_hex = hashlib.sha1(raw_bytes).hexdigest()
			sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.time()
			raw_bytes, sha1_hex, sha256_hex = client.download_image(tile0.image_url('max'), local_path, timeout=240)
			print(
				f'DOWNLOADED {spec.source_pool}#{spec.idx:02d} {len(raw_bytes) / 1048576:.2f} MiB in {time.time() - t0:.1f}s',
				flush=True,
			)

		with Image.open(local_path) as im:
			w, h = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1_hex)
		if dup_sha1:
			print(f'SKIP SHA1 dup {spec.source_pool}#{spec.idx:02d}: {dup_sha1}', flush=True)
			receipts.append({
				'pool': spec.source_pool,
				'idx': spec.idx,
				'object_id': rec.object_id,
				'old_id': rec.old_id,
				'status': 'skipped_sha1',
				'existing_titles': dup_sha1,
				'sha1': sha1_hex,
			})
			save_receipts(receipts)
			continue

		target_filename = commons_ops.sanitize_commons_filename(spec.stem, '.jpg')
		wikitext = commons_ops.build_commons_wikitext(
			rec,
			decision,
			description_en=spec.description_en,
			description_be=spec.description_be,
			categories=spec.categories,
			page_index=0,
			use_artwork_template=False,
			author_override=spec.author_override,
			date_override=spec.date_override,
		)
		summary = (
			f'Upload archival public-domain periodical scan from Polona.pl ({w}×{h} px, {rec.call_number or rec.object_id}): '
			f'{rec.title}'
		)

		t_up = time.time()
		uploaded = commons_ops.upload_to_commons(local_path, target_filename, wikitext, summary)
		print(
			f'UPLOADED {spec.source_pool}#{spec.idx:02d} -> {uploaded["title"]} ({uploaded["width"]}x{uploaded["height"]}, '
			f'{uploaded["size"] / 1048576:.2f} MiB) in {time.time() - t_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'pool': spec.source_pool,
			'idx': spec.idx,
			'object_id': rec.object_id,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.item_url,
			'press_category': spec.press_category_name,
			'press_qid': cat_qids.get(spec.press_category_name, ''),
			'commons_title': uploaded['title'],
			'commons_url': uploaded['url'],
			'sha1': uploaded['sha1'],
			'sha256': sha256_hex,
			'width': uploaded['width'],
			'height': uploaded['height'],
			'bytes': uploaded['size'],
			'license': decision.license_wikitext,
			'status': 'uploaded',
		})
		save_receipts(receipts)
		time.sleep(2.0)

	print(f'BATCH 4 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	main()
