'''Create Wikidata-linked Commons categories and upload Polona.pl Batch 6 (13 Belarusian & regional periodicals + 6 rare books/leaflets).

Every uploaded periodical is placed in a dedicated Commons category connected to
its Wikidata item via P373, commonswiki sitelink, and {{Wikidata Infobox}}.
Saves deterministic receipts to `batch6_receipts.json` and `batch6_press_categories.json`.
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
B6_META = Path('downloads/batch6_belarusian_press_books/meta.json')
B6B_META = Path('downloads/batch6b_ephemera_regional_press/meta.json')
FULL_DIR = Path('downloads/batch6_full')
RECEIPTS_PATH = Path('batch6_receipts.json')
CATS_RECEIPTS_PATH = Path('batch6_press_categories.json')


@dataclass(frozen=True)
class PressCategorySpec:
	'''Specification for creating and Wikidata-linking one Batch 6 periodical category.'''

	category_name: str
	parent_categories: tuple[str, ...]
	existing_qid: str = ''
	label_en: str = ''
	label_be: str = ''
	label_pl: str = ''
	desc_en: str = ''
	desc_be: str = ''
	instance_of_qid: str = 'Q11032'
	inception_year: int | None = None
	place_qid: str = 'Q216'
	lang_qid: str = 'Q9091'


@dataclass(frozen=True)
class CuratedBatch6Item:
	'''Curated upload specification for one Polona Batch 6 periodical, book, or historical leaflet.'''

	source_pool: str  # 'periodicals', 'books', 'regional', 'ephemera'
	idx: int  # 1-based index in that pool
	stem: str
	description_en: str
	description_be: str
	categories: tuple[str, ...]
	date_override: str
	anonymous_published_country: str = ''
	author_override: str = ''
	author_death_years: dict[str, int] | None = None
	allow_anonymous_override: bool = False
	press_category_name: str = ''


PRESS_CATEGORIES: tuple[PressCategorySpec, ...] = (
	PressCategorySpec(
		category_name='Pravasłaŭny Biełarus',
		parent_categories=('Belarusian-language magazines', 'Magazines of Belarus', 'Newspapers of Warsaw'),
		existing_qid='Q124518741',
	),
	PressCategorySpec(
		category_name='Życie Nowogródzkie',
		parent_categories=('Newspapers of Belarus', 'Newspapers in Polish', 'Newspapers of Poland', 'Navahrudak'),
		existing_qid='Q109668080',
	),
	PressCategorySpec(
		category_name='Hołas Praŭdy (1931 newspaper)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius'),
		label_en='Hołas Praŭdy',
		label_be='Голас праўды',
		label_pl='Hołas Praudy',
		desc_en='Belarusian-language political, social, and literary periodical published in Vilnius in 1931',
		desc_be='беларускі палітычны, грамадскі і літаратурны часопіс, які выдаваўся ў Вільні ў 1931 годзе',
		instance_of_qid='Q11032',
		inception_year=1931,
		place_qid='Q216',
		lang_qid='Q9091',
	),
	PressCategorySpec(
		category_name='Ruch (1930 Belarusian newspaper)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers of Warsaw'),
		label_en='Ruch',
		label_be='Рух',
		label_pl='Ruch',
		desc_en='Belarusian-language weekly newspaper in Latin script published in Warsaw in 1930',
		desc_be='беларускі тыднёвік лацінкай, які выдаваўся ў Варшаве ў 1930 годзе',
		instance_of_qid='Q11032',
		inception_year=1930,
		place_qid='Q270',
		lang_qid='Q9091',
	),
	PressCategorySpec(
		category_name='Biełaruski Narodna-Haspadarski Kalendar',
		parent_categories=('Calendars of Belarus', 'Almanacs of Belarus', 'Belarusian-language books'),
		label_en='Biełaruski Narodna-Haspadarski Kalendar',
		label_be='Беларускі народна-гаспадарчы каляндар',
		label_pl='Biełaruski Narodna-Haspadarski Kalendar',
		desc_en='Belarusian-language annual economic almanac and calendar published in Vilnius (1934–1936)',
		desc_be='беларускі штогадовы народна-гаспадарчы каляндар-альманах, які выдаваўся ў Вільні ў 1934–1936 гадах',
		instance_of_qid='Q171341',
		inception_year=1934,
		place_qid='Q216',
		lang_qid='Q9091',
	),
	PressCategorySpec(
		category_name='Muzeum w Grodnie (journal)',
		parent_categories=('Magazines of Belarus', 'Magazines of Poland', 'Hrodna State Historico-Archaeological Museum'),
		label_en='Muzeum w Grodnie',
		label_be='Muzeum w Grodnie',
		label_pl='Muzeum w Grodnie',
		desc_en='annual yearbook published by the State Museum in Hrodna (Grodno, Belarus) in the 1920s',
		desc_be='штогоднік Дзяржаўнага музея ў Гродне, які выдаваўся ў 1920-х гадах',
		instance_of_qid='Q9311446',
		inception_year=1924,
		place_qid='Q181376',
		lang_qid='Q809',
	),
	PressCategorySpec(
		category_name='Nadniemeński Kurjer Polski',
		parent_categories=('Newspapers of Belarus', 'Newspapers in Polish', 'Newspapers of Poland', 'Hrodna'),
		label_en='Nadniemeński Kurjer Polski',
		label_be='Nadniemeński Kurjer Polski',
		label_pl='Nadniemeński Kurjer Polski',
		desc_en='Polish-language daily newspaper published in Hrodna (Grodno, Belarus) in 1924–1926',
		desc_be='польскамоўная штодзённая газета, якая выдавалася ў Гродне ў 1924–1926 гадах',
		instance_of_qid='Q11032',
		inception_year=1924,
		place_qid='Q181376',
		lang_qid='Q809',
	),
	PressCategorySpec(
		category_name='Ziemia Grodzieńska (1927–1928 newspaper)',
		parent_categories=('Newspapers of Belarus', 'Newspapers in Polish', 'Newspapers of Poland', 'Hrodna'),
		label_en='Ziemia Grodzieńska',
		label_be='Ziemia Grodzieńska',
		label_pl='Ziemia Grodzieńska',
		desc_en='Polish-language daily newspaper published in Hrodna (Grodno, Belarus) in 1927–1928',
		desc_be='польскамоўная штодзённая газета, якая выдавалася ў Гродне ў 1927–1928 гадах',
		instance_of_qid='Q11032',
		inception_year=1927,
		place_qid='Q181376',
		lang_qid='Q809',
	),
	PressCategorySpec(
		category_name='Słonimer Wort',
		parent_categories=('Newspapers of Belarus', 'Newspapers in Yiddish', 'Newspapers of Poland', 'Slonim'),
		label_en='Słonimer Wort',
		label_be='Слонімэр Ворт (Słonimer Wort)',
		label_pl='Słonimer Wort',
		desc_en='Yiddish-language weekly newspaper published in Słonim (Belarus) in 1929–1939',
		desc_be='штотыднёвая газета на ідыш, якая выдавалася ў Слоніме ў 1929–1939 гадах',
		instance_of_qid='Q11032',
		inception_year=1929,
		place_qid='Q863576',
		lang_qid='Q8641',
	),
	PressCategorySpec(
		category_name='Życie Polesia',
		parent_categories=('Newspapers of Belarus', 'Newspapers in Polish', 'Newspapers of Poland', 'Brest (Belarus)', 'Polesia'),
		label_en='Życie Polesia',
		label_be='Życie Polesia',
		label_pl='Życie Polesia',
		desc_en='Polish-language weekly newspaper devoted to Polesia, published in Brest-on-the-Bug (Belarus) in the 1920s',
		desc_be='польскамоўны тыднёвік, прысвечаны Палессю, які выдаваўся ў Брэсце-над-Бугам у 1920-х гадах',
		instance_of_qid='Q11032',
		inception_year=1924,
		place_qid='Q140147',
		lang_qid='Q809',
	),
	PressCategorySpec(
		category_name='Echo Szkolne (Brest)',
		parent_categories=('Magazines of Belarus', 'Magazines of Poland', 'Brest (Belarus)'),
		label_en='Echo Szkolne',
		label_be='Echo Szkolne',
		label_pl='Echo Szkolne',
		desc_en='student quarterly magazine of the Polish Educational Society Girls\' Gymnasium in Brest-on-the-Bug (Belarus, 1930–1931)',
		desc_be='вучнёўскі штоквартальнік жаночай гімназіі Польскай школьнай маціцы ў Брэсце-над-Бугам (1930–1931)',
		instance_of_qid='Q41298',
		inception_year=1930,
		place_qid='Q140147',
		lang_qid='Q809',
	),
	PressCategorySpec(
		category_name='Młodzieńcza Myśl (Brest)',
		parent_categories=('Magazines of Belarus', 'Magazines of Poland', 'Brest (Belarus)'),
		label_en='Młodzieńcza Myśl',
		label_be='Młodzieńcza Myśl',
		label_pl='Młodzieńcza Myśl',
		desc_en='student quarterly magazine of the R. Traugutt State Gymnasium in Brest-on-the-Bug (Belarus, 1930)',
		desc_be='вучнёўскі штоквартальнік Дзяржаўнай гімназіі імя Р. Траўгута ў Брэсце-над-Бугам (1930)',
		instance_of_qid='Q41298',
		inception_year=1930,
		place_qid='Q140147',
		lang_qid='Q809',
	),
	PressCategorySpec(
		category_name='Sielanin (1925 Vilnius newspaper)',
		parent_categories=('Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius'),
		label_en='Sielanin',
		label_be='Селянін (аднаднёўка, 1925)',
		label_pl='Sielanin',
		desc_en='Belarusian-language one-day newspaper published in Vilnius on 8 August 1925',
		desc_be='беларуская газета-аднаднёўка, выдадзеная ў Вільні 8 жніўня 1925 года',
		instance_of_qid='Q11032',
		inception_year=1925,
		place_qid='Q216',
		lang_qid='Q9091',
	),
)


BATCH6_ITEMS: tuple[CuratedBatch6Item, ...] = (
	CuratedBatch6Item(
		source_pool='periodicals',
		idx=1,
		stem='Bielaruski Kalendar na 1925 hod (Vilnius Belarusian Civic Assembly almanac cover) (Polona P.6090 A)',
		description_en='High-resolution archival cover scan of "Biełaruski Kalendar na 1925 hod" (Belarusian Almanac for 1925), published in Vilnius by the Belarusian Civic Assembly (Biełaruskaje Hramadzianskaje Sabrańnie).',
		description_be='Архіўны скан высокага разрознення вокладкі выдання «Беларускі каляндар на 1925 год» (Вільня, выданне Беларускага грамадзянскага сабрання).',
		categories=('Biełaruski kalendar', 'Calendars of Belarus', 'Almanacs of Belarus', 'Belarusian-language books', '1925 books'),
		date_override='1925',
		anonymous_published_country='PL',
		author_override='Biełaruskaje Hramadzianskaje Sabrańnie (Vilnius)',
		press_category_name='Biełaruski kalendar',
	),
	CuratedBatch6Item(
		source_pool='periodicals',
		idx=2,
		stem='Bielaruski Narodna-Haspadarski Kalendar na 1936 hod (Vilnius economic almanac cover) (Polona P.3556 A)',
		description_en='Cover of "Biełaruski Narodna-Haspadarski Kalendar na 1936 hod" (Belarusian National-Economic Almanac for 1936, Year 3), published in Vilnius, 1936.',
		description_be='Вокладка выдання «Беларускі народна-гаспадарчы каляндар на 1936 год» (год выдання 3), Вільня, 1936.',
		categories=('Biełaruski Narodna-Haspadarski Kalendar', 'Calendars of Belarus', 'Almanacs of Belarus', 'Belarusian-language books'),
		date_override='1936',
		anonymous_published_country='PL_URAA_1996',
		press_category_name='Biełaruski Narodna-Haspadarski Kalendar',
	),
	CuratedBatch6Item(
		source_pool='periodicals',
		idx=4,
		stem='Holas Praudy (Vilnius Belarusian periodical), 15 November 1931 no. 5 front page (Polona P.40780 A)',
		description_en='Front page of the Belarusian political, social, and literary periodical "Hołas Praŭdy" (Голас праўды, Year 1, No. 5, 15 November 1931), published in Vilnius by Fabian Akinčyc.',
		description_be='Першая старонка беларускага палітычнага, грамадскага і літаратурнага часопіса «Голас праўды» (год 1, № 5, 15 лістапада 1931 года), Вільня.',
		categories=('Hołas Praŭdy (1931 newspaper)', 'Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius', '1931 newspapers'),
		date_override='1931-11-15',
		anonymous_published_country='PL_URAA_1996',
		press_category_name='Hołas Praŭdy (1931 newspaper)',
	),
	CuratedBatch6Item(
		source_pool='periodicals',
		idx=7,
		stem='Pravaslauny Bielarus (Warsaw Belarusian magazine), 21 June 1925 no. 9 cover by Jazep Drazdovic (Polona P.76646 A)',
		description_en='Front cover of the Belarusian church-national biweekly magazine "Pravasłaŭny Biełarus" (Праваслаўны беларус, Year 1, No. 9, Sunday 21 June 1925), published in Warsaw-Praga; cover artwork designed by Belarusian artist Jazep Drazdovič (1888–1954).',
		description_be='Вокладка беларускага царкоўна-народнага двухтыднёвіка «Праваслаўны беларус» (год 1, № 9, нядзеля 21 чэрвеня 1925 года, Варшава-Прага); мастацкае афармленне вокладкі працы Язэпа Драздовіча (1888–1954).',
		categories=('Pravasłaŭny Biełarus', 'Jazep Drazdovič', 'Belarusian-language magazines', 'Magazines of Belarus', 'Newspapers of Warsaw', '1925 newspapers'),
		date_override='1925-06-21',
		author_override='Cover design by Jazep Drazdovič (1888–1954); published by Ivan Pačopka (Warsaw)',
		author_death_years={'Drazdovič, Jazep (1888-1954)': 1954},
		press_category_name='Pravasłaŭny Biełarus',
	),
	CuratedBatch6Item(
		source_pool='periodicals',
		idx=8,
		stem='Ruch (Warsaw Belarusian Lacinka weekly), 16 August 1930 no. 1 front page (Polona P.39827 A)',
		description_en='Front page of the Belarusian Latin-script (Łacinka) weekly newspaper "Ruch : Tydniowik" (Year 1, No. 1, 16 August 1930), published in Warsaw by Mikałaj Vieramiej.',
		description_be='Першая старонка беларускага тыднёвіка лацінкай «Ruch : Tydniowik» (год 1, № 1, 16 жніўня 1930 года), Варшава, выдавец Мікалай Верамей.',
		categories=('Ruch (1930 Belarusian newspaper)', 'Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers of Warsaw', '1930 newspapers'),
		date_override='1930-08-16',
		anonymous_published_country='PL',
		press_category_name='Ruch (1930 Belarusian newspaper)',
	),
	CuratedBatch6Item(
		source_pool='regional',
		idx=1,
		stem='Muzeum w Grodnie (Hrodna State Museum yearbook), vol. 2 for 1924, published 1925 cover (Polona P.17880 IIegz)',
		description_en='Cover of the annual yearbook "Muzeum w Grodnie" (Vol. II for 1924, published in Hrodna in 1925 by the State Museum in Hrodna, Belarus).',
		description_be='Вокладка штогодніка «Muzeum w Grodnie» (том II за 1924 год), выдадзенага Дзяржаўным музеем у Гродне (Беларусь) у 1925 годзе.',
		categories=('Muzeum w Grodnie (journal)', 'Hrodna State Historico-Archaeological Museum', 'Hrodna', 'Magazines of Belarus', '1925 books'),
		date_override='1925',
		anonymous_published_country='PL',
		author_override='State Museum in Hrodna (Muzeum Państwowe w Grodnie)',
		press_category_name='Muzeum w Grodnie (journal)',
	),
	CuratedBatch6Item(
		source_pool='regional',
		idx=2,
		stem='Nadniemienski Kurjer Polski (Hrodna daily), 8 October 1924 no. 68 front page (Polona mf.111443)',
		description_en='Front page of the Hrodna (Grodno, Belarus) daily newspaper "Nadniemeński Kurjer Polski" (Year 1, No. 68, 8 October 1924), published in Hrodna by A. Miłobędzki.',
		description_be='Першая старонка гродзенскай штодзённай газеты «Nadniemeński Kurjer Polski» (год 1, № 68, 8 кастрычніка 1924 года), Гродна.',
		categories=('Nadniemeński Kurjer Polski', 'Newspapers of Belarus', 'Newspapers in Polish', 'Hrodna', '1924 newspapers'),
		date_override='1924-10-08',
		anonymous_published_country='PL',
		press_category_name='Nadniemeński Kurjer Polski',
	),
	CuratedBatch6Item(
		source_pool='regional',
		idx=3,
		stem='Ziemia Grodzienska (Hrodna daily), 3 January 1928 no. 2 front page (Polona P.100364 A)',
		description_en='Front page of the Hrodna (Grodno, Belarus) daily newspaper "Ziemia Grodzieńska" (Year 2, No. 2 / overall No. 9, 3 January 1928), published in Hrodna.',
		description_be='Першая старонка гродзенскай штодзённай газеты «Ziemia Grodzieńska» (год 2, № 2, 3 студзеня 1928 года), Гродна.',
		categories=('Ziemia Grodzieńska (1927–1928 newspaper)', 'Newspapers of Belarus', 'Newspapers in Polish', 'Hrodna', '1928 newspapers'),
		date_override='1928-01-03',
		anonymous_published_country='PL',
		press_category_name='Ziemia Grodzieńska (1927–1928 newspaper)',
	),
	CuratedBatch6Item(
		source_pool='regional',
		idx=12,
		stem='Zycie Nowogrodzkie (Navahrudak newspaper), 22 September 1929 no. 261 front page (Polona P.37861 A)',
		description_en='Front page of the Navahrudak (Nowogródek, Belarus) regional newspaper "Życie Nowogródzkie" (Year 3, No. 261, 22 September 1929), published in Navahrudak.',
		description_be='Першая старонка навагрудскай рэгіянальнай газеты «Życie Nowogródzkie» (год 3, № 261, 22 верасня 1929 года), Навагрудак.',
		categories=('Życie Nowogródzkie', 'Newspapers of Belarus', 'Newspapers in Polish', 'Navahrudak', '1929 newspapers'),
		date_override='1929-09-22',
		anonymous_published_country='PL',
		press_category_name='Życie Nowogródzkie',
	),
	CuratedBatch6Item(
		source_pool='regional',
		idx=18,
		stem='Slonimer Wort (Slonim Yiddish weekly), 27 July 1930 no. 24 front page (Polona P.100388 A)',
		description_en='Front page of the Yiddish-language weekly newspaper "Słonimer Wort" (סלאנימער ווארט, Year 2, No. 24 / overall No. 40, 27 July 1930), published in Słonim (Hrodna Region, Belarus) by Sz. Guzowski and printed by Druk. Prozowskiego.',
		description_be='Першая старонка слонімскай штотыднёвай газеты на ідыш «Słonimer Wort» (год 2, № 24, 27 ліпеня 1930 года), Слонім (Гродзенская вобласць, Беларусь).',
		categories=('Słonimer Wort', 'Newspapers of Belarus', 'Newspapers in Yiddish', 'Slonim', '1930 newspapers'),
		date_override='1930-07-27',
		anonymous_published_country='PL',
		press_category_name='Słonimer Wort',
	),
	CuratedBatch6Item(
		source_pool='regional',
		idx=19,
		stem='Zycie Polesia (Brest-on-the-Bug weekly), 7 March 1926 no. 10 front page (Polona mf. 90783)',
		description_en='Front page of the weekly newspaper "Życie Polesia" (Year 3, No. 10, 7 March 1926), devoted to the affairs of Polesia and published in Brest-on-the-Bug (Brześć nad Bugiem, Belarus).',
		description_be='Першая старонка палескага тыднёвіка «Życie Polesia» (год 3, № 10, 7 сакавіка 1926 года), Брэст-над-Бугам (Беларусь).',
		categories=('Życie Polesia', 'Newspapers of Belarus', 'Newspapers in Polish', 'Brest (Belarus)', 'Polesia', '1926 newspapers'),
		date_override='1926-03-07',
		anonymous_published_country='PL',
		press_category_name='Życie Polesia',
	),
	CuratedBatch6Item(
		source_pool='regional',
		idx=4,
		stem='Echo Szkolne (Brest Girls Gymnasium quarterly), November 1930 no. 1 front page (Polona P.72266 A)',
		description_en='Front page of "Echo Szkolne" (Year 1, No. 1, November 1930), student quarterly magazine of the Polish Educational Society Girls\' Gymnasium in Brest-on-the-Bug (Brześć nad Bugiem, Belarus).',
		description_be='Першая старонка вучнёўскага штоквартальніка «Echo Szkolne» (год 1, № 1, лістапад 1930 года) жаночай гімназіі Польскай школьнай маціцы ў Брэсце-над-Бугам (Беларусь).',
		categories=('Echo Szkolne (Brest)', 'Magazines of Belarus', 'Brest (Belarus)', '1930 newspapers'),
		date_override='1930-11',
		anonymous_published_country='PL',
		press_category_name='Echo Szkolne (Brest)',
	),
	CuratedBatch6Item(
		source_pool='regional',
		idx=8,
		stem='Mlodziencza Mysl (Brest Traugutt State Gymnasium quarterly), March 1930 no. 1 cover (Polona P.26419 A)',
		description_en='Front cover of "Młodzieńcza Myśl" (Year 1, No. 1, March 1930), student quarterly magazine of the Romuald Traugutt State Gymnasium in Brest-on-the-Bug (Brześć nad Bugiem, Belarus).',
		description_be='Вокладка вучнёўскага штоквартальніка «Młodzieńcza Myśl» (год 1, № 1, сакавік 1930 года) Дзяржаўнай гімназіі імя Рамуальда Траўгута ў Брэсце-над-Бугам (Беларусь).',
		categories=('Młodzieńcza Myśl (Brest)', 'Magazines of Belarus', 'Brest (Belarus)', '1930 newspapers'),
		date_override='1930-03',
		anonymous_published_country='PL',
		press_category_name='Młodzieńcza Myśl (Brest)',
	),
	CuratedBatch6Item(
		source_pool='ephemera',
		idx=14,
		stem='Sielanin (Vilnius Belarusian one-day newspaper), 8 August 1925 front page (Polona DZS IK 2a)',
		description_en='Front page of the Belarusian one-day newspaper "Sielanin : adnadnioŭka" (Селянін : аднаднёўка), published in Vilnius on Saturday, 8 August 1925.',
		description_be='Першая старонка беларускай газеты-аднаднёўкі «Селянін» (Вільня, субота, 8 жніўня 1925 года).',
		categories=('Sielanin (1925 Vilnius newspaper)', 'Belarusian-language newspapers', 'Newspapers of Belarus', 'Newspapers published in Vilnius', '1925 newspapers'),
		date_override='1925-08-08',
		anonymous_published_country='PL',
		press_category_name='Sielanin (1925 Vilnius newspaper)',
	),
	CuratedBatch6Item(
		source_pool='ephemera',
		idx=34,
		stem='Muzyckaja Prauda no. 6 by Kastus Kalinouski, 1862-1863 archival spread (Polona DZS IA 4f Cim.)',
		description_en='High-resolution archival scan of "Mużyckaja Prauda" (Мужыцкая праўда) Issue No. 6 (1862–1863), the pioneering clandestine Belarusian-language newspaper authored by Kastuś Kalinoŭski (Konstanty Kalinowski, 1838–1864) during the January Uprising.',
		description_be='Архіўны скан высокага разрознення нумара 6 нелегальнай беларускамоўнай газеты «Мужыцкая праўда» (1862–1863), створанай Кастусём Каліноўскім (1838–1864) напярэдадні і ў час паўстання 1863–1864 гадоў.',
		categories=('Mużyckaja prauda', 'Konstanty Kalinowski', 'January Uprising', '1863 in Belarus', 'Belarusian-language newspapers', 'Newspapers of Belarus'),
		date_override='1862–1863',
		author_override='Kastuś Kalinoŭski (Konstanty Kalinowski, 1838–1864)',
		author_death_years={'Kalinowski, Konstanty (1838-1864)': 1864},
	),
	CuratedBatch6Item(
		source_pool='ephemera',
		idx=5,
		stem='Strike announcement by senior students of Hrodna Boys Gymnasium, November 1905 hektograph leaflet (Polona DZS IA 4h Cim.)',
		description_en='November 1905 handwritten hektograph leaflet ("Izveshchenie") issued by senior-class students of the Hrodna (Grodno) Boys\' Gymnasium announcing a student strike from Tuesday, 22 November 1905 during the 1905 Revolution.',
		description_be='Гектографаваная лістоўка («Извещение») вучняў старэйшых класаў Гродзенскай мужчынскай гімназіі (лістапад 1905 года) пра спыненне заняткаў з аўторка 22 лістапада 1905 года падчас рэвалюцыі 1905 года.',
		categories=('Hrodna', '1905 in Belarus'),
		date_override='1905-11',
		author_override='Senior-class students of the Hrodna Boys\' Gymnasium',
	),
	CuratedBatch6Item(
		source_pool='books',
		idx=4,
		stem='Dudka bielaruskaja by Francisak Bahusevic (Maciej Buraczok), Wilno 1921 edition cover (Polona 441.698)',
		description_en='High-resolution archival scan of the 1921 Vilnius edition cover of "Dudka biełaruskaja" (The Belarusian Flute) by Francišak Bahuševič (1840–1900, pseudonym Maciej Buračok), printed by "Druk", Vilnius, 1921.',
		description_be='Архіўны скан высокага разрознення вокладкі віленскага выдання 1921 года зборніка «Дудка беларуская» Францішка Багушэвіча (1840–1900, Мацей Бурачок), друкарня «Друк», Вільня.',
		categories=('Dudka biełaruskaja', 'Francišak Bahuševič', 'Belarusian-language books', 'Belarusian literature', '1921 books'),
		date_override='1921',
		author_override='Francišak Bahuševič (1840–1900)',
	),
	CuratedBatch6Item(
		source_pool='books',
		idx=26,
		stem='Narod by Stanislau Hrynkiewicz, Wilnia 1927 cover (Polona 506.344)',
		description_en='Front cover of "Narod" (The Nation) by Belarusian writer and physician Stanisłaŭ Hrynkievič (1902–1939), published by "Biełaruskaja Krynica" and printed at the Francysk Skaryna Belarusian Printing House, Vilnius, 1927.',
		description_be='Вокладка кнігі «Narod» беларускага пісьменніка і грамадскага дзеяча Станіслава Грынкевіча (1902–1939), Вільня, выдавецтва «Беларуская крыніца», Беларуская друкарня імя Ф. Скарыны, 1927 год.',
		categories=('Belarusian-language books', 'Belarusian books', 'Belarusian literature', '1927 books'),
		date_override='1927',
		author_override='Stanisłaŭ Hrynkievič (1902–1939)',
	),
	CuratedBatch6Item(
		source_pool='books',
		idx=32,
		stem='Arytmetycny zadacnik dla pacatkovych skol Part 2 by Symon Rak-Michajlouski, Vilnius 1923 cover (Polona 632.609)',
		description_en='Front cover of "Arytmetyčny zadačnik dla pačatkovych škoł" (Arithmetic Problem Book for Elementary Schools, Part 2) by Belarusian educator and statesman Symon Rak-Michajłoŭski (1885–1938), published by B. A. Kleckin Belarusian Department, Vilnius, 1923.',
		description_be='Вокладка падручніка «Арытметычны задачнік для пачатковых школ» (частка II) беларускага педагога і грамадскага дзеяча Сымона Рак-Міхайлоўскага (1885–1938), Вільня, «Віленскае выдавецтва» Б. А. Клецкіна, 1923 год.',
		categories=('Belarusian-language books', 'Belarusian books', '1923 books'),
		date_override='1923',
		author_override='Symon Rak-Michajłoŭski (1885–1938)',
	),
	CuratedBatch6Item(
		source_pool='books',
		idx=33,
		stem='Dachapalisia by Jan Vasileuski, Vilnius 1927 cover (Polona 507.506)',
		description_en='Front cover of "Dachapalisia!.. : pravincyjalnyja abrazki z niadaŭniaj minuŭščyny" by Jan Vasileŭski (1885–1948), printed at the Francysk Skaryna Belarusian Printing House, Vilnius, 1927.',
		description_be='Вокладка кнігі «Дахапаліся!.. : правінцыяльныя абразкі з нядаўняй мінуўшчыны» Яна Васілеўскага (1885–1948), Вільня, Беларуская друкарня імя Ф. Скарыны, 1927 год.',
		categories=('Belarusian-language books', 'Belarusian books', 'Belarusian literature', '1927 books'),
		date_override='1927',
		author_override='Jan Vasileŭski (1885–1948)',
	),
)


def load_json(path: Path, default: Any) -> Any:
	'''Load JSON from disk or return default if missing.'''
	if path.exists():
		return json.loads(path.read_text(encoding='utf-8'))
	return default


def save_json(path: Path, payload: Any) -> None:
	'''Persist formatted JSON cleanly to disk.'''
	path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def create_wikidata_periodical_item(spec: PressCategorySpec) -> str:
	'''Create a structured Wikidata item for a historical Belarusian/regional periodical and return its QID.'''
	os.environ.setdefault('PYWIKIBOT_DIR', '/home/vitaly/.pywikibot')
	import pywikibot

	pywikibot.config.usernames['wikidata']['wikidata'] = 'Vitaly Zdanevich'
	repo = pywikibot.Site('wikidata', 'wikidata')
	repo.login()

	labels: dict[str, str] = {}
	if spec.label_en:
		labels['en'] = spec.label_en
	if spec.label_be:
		labels['be'] = spec.label_be
	if spec.label_pl:
		labels['pl'] = spec.label_pl

	descriptions: dict[str, str] = {}
	if spec.desc_en:
		descriptions['en'] = spec.desc_en
	if spec.desc_be:
		descriptions['be'] = spec.desc_be

	claims: list[dict[str, Any]] = []

	def _item_claim(prop: str, target_qid: str) -> dict[str, Any]:
		c = pywikibot.Claim(repo, prop)
		c.setTarget(pywikibot.ItemPage(repo, target_qid))
		return c.toJSON()

	claims.append(_item_claim('P31', spec.instance_of_qid))
	if spec.lang_qid:
		claims.append(_item_claim('P407', spec.lang_qid))
	if spec.place_qid:
		claims.append(_item_claim('P291', spec.place_qid))
	if spec.inception_year:
		c_inc = pywikibot.Claim(repo, 'P571')
		c_inc.setTarget(pywikibot.WbTime(year=spec.inception_year))
		claims.append(c_inc.toJSON())

	c_p373 = pywikibot.Claim(repo, 'P373')
	c_p373.setTarget(spec.category_name)
	claims.append(c_p373.toJSON())

	item = pywikibot.ItemPage(repo)
	item.editEntity(
		{
			'labels': labels,
			'descriptions': descriptions,
			'claims': claims,
			'sitelinks': {
				'commonswiki': {
					'site': 'commonswiki',
					'title': f'Category:{spec.category_name}',
				}
			},
		},
		summary=f'Create Wikidata item for historical periodical {spec.label_en or spec.category_name} (Polona.pl)',
	)
	return str(item.getID())


def ensure_press_categories() -> dict[str, str]:
	'''Create all Batch 6 periodical categories on Commons and connect every single one to Wikidata.'''
	os.environ.setdefault('PYWIKIBOT_DIR', '/home/vitaly/.pywikibot')
	import pywikibot

	pywikibot.config.usernames['commons']['commons'] = 'Vitaly Zdanevich'
	cm_site = pywikibot.Site('commons', 'commons')
	cm_site.login()

	cat_map: dict[str, str] = load_json(CATS_RECEIPTS_PATH, {})
	for spec in PRESS_CATEGORIES:
		if spec.category_name in cat_map:
			print(f'SKIP category already linked: Category:{spec.category_name} -> {cat_map[spec.category_name]}', flush=True)
			continue

		cat_page = pywikibot.Category(cm_site, f'Category:{spec.category_name}')
		if not cat_page.exists():
			parent_block = '\n'.join(f'[[Category:{p}]]' for p in spec.parent_categories)
			cat_page.text = f'{{{{Wikidata Infobox}}}}\n\n{parent_block}\n'
			cat_page.save(
				summary=f'Create Commons category for periodical {spec.category_name} with Wikidata Infobox',
				minor=False,
			)
			print(f'CREATED Category:{spec.category_name}', flush=True)
			time.sleep(1.0)

		if spec.existing_qid:
			qid = spec.existing_qid
			wikidata_ops.link_commons_category_to_wikidata(
				qid,
				f'Category:{spec.category_name}',
				summary=f'Link Commons category Category:{spec.category_name} (P373 + sitelink)',
			)
			print(f'LINKED Category:{spec.category_name} <-> {qid}', flush=True)
		else:
			qid = create_wikidata_periodical_item(spec)
			print(f'CREATED Wikidata {qid} <-> Category:{spec.category_name}', flush=True)

		cat_map[spec.category_name] = qid
		save_json(CATS_RECEIPTS_PATH, cat_map)
		time.sleep(1.0)

	return cat_map


def main() -> None:
	'''Create Wikidata-backed periodical categories and upload all 20 curated Batch 6 scans.'''
	cat_map = ensure_press_categories()

	b6_meta = json.loads(B6_META.read_text(encoding='utf-8'))
	b6b_meta = json.loads(B6B_META.read_text(encoding='utf-8'))
	pools = {
		'periodicals': {i + 1: row for i, row in enumerate(b6_meta['periodicals'])},
		'books': {i + 1: row for i, row in enumerate(b6_meta['books'])},
		'regional': {i + 1: row for i, row in enumerate(b6b_meta['regional'])},
		'ephemera': {i + 1: row for i, row in enumerate(b6b_meta['ephemera'])},
	}

	client = PolonaClient(timeout=30)
	FULL_DIR.mkdir(parents=True, exist_ok=True)

	receipts: list[dict[str, Any]] = load_json(RECEIPTS_PATH, [])
	done_oids = {str(r['object_id']) for r in receipts if r.get('status') in ('uploaded', 'skipped_sha1')}

	for order_num, spec in enumerate(BATCH6_ITEMS, 1):
		raw_row = pools[spec.source_pool][spec.idx]
		rec = parse_search_hit(raw_row['raw_search_hit'], raw_row['raw_object_json'])
		if rec.object_id in done_oids:
			print(f'SKIP already processed [{order_num:02d}/{len(BATCH6_ITEMS)}] {rec.object_id}', flush=True)
			continue

		# Periodicals often carry exact year inside title/date_override while Polona dateDescriptive is blank
		if rec.end_year is None:
			year_str = spec.date_override[:4]
			if year_str.isdigit():
				yr = int(year_str)
				rec = replace(rec, start_year=yr, end_year=yr)
			elif '1863' in spec.date_override:
				rec = replace(rec, start_year=1862, end_year=1863)
		if spec.author_death_years and not rec.creators:
			rec = replace(rec, creators=tuple(spec.author_death_years.keys()))

		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=spec.author_death_years,
			allow_anonymous_override=spec.allow_anonymous_override,
			anonymous_published_country=spec.anonymous_published_country,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order_num:02d}] ({rec.title}): {decision.reason}')

		tile0 = rec.tiles[0]
		local_path = FULL_DIR / f'{order_num:02d}_{spec.source_pool}_{spec.idx:02d}_{rec.object_id[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10000:
			raw_bytes = local_path.read_bytes()
			sha1_hex = hashlib.sha1(raw_bytes).hexdigest()
			sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.time()
			raw_bytes, sha1_hex, sha256_hex = client.download_image(tile0.image_url('max'), local_path, timeout=240)
			print(
				f'DOWNLOADED [{order_num:02d}/{len(BATCH6_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {time.time() - t0:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			w, h = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1_hex)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order_num:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'idx': spec.idx,
				'source_pool': spec.source_pool,
				'object_id': rec.object_id,
				'old_id': rec.old_id,
				'status': 'skipped_sha1',
				'existing_titles': dup_sha1,
				'sha1': sha1_hex,
			})
			save_json(RECEIPTS_PATH, receipts)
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
			f'Upload archival public-domain scan from Polona.pl ({w}×{h} px, {rec.call_number or rec.object_id}): '
			f'{rec.title}'
		)

		t_up = time.time()
		uploaded = commons_ops.upload_to_commons(local_path, target_filename, wikitext, summary)
		print(
			f'UPLOADED [{order_num:02d}/{len(BATCH6_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) '
			f'in {time.time() - t_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'idx': spec.idx,
			'source_pool': spec.source_pool,
			'object_id': rec.object_id,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.item_url,
			'commons_title': uploaded['title'],
			'commons_url': uploaded['url'],
			'sha1': uploaded['sha1'],
			'sha256': sha256_hex,
			'width': uploaded['width'],
			'height': uploaded['height'],
			'bytes': uploaded['size'],
			'license': decision.license_wikitext,
			'press_category': spec.press_category_name,
			'press_qid': cat_map.get(spec.press_category_name, ''),
			'status': 'uploaded',
		})
		save_json(RECEIPTS_PATH, receipts)
		time.sleep(2.0)

	uploaded_count = len([r for r in receipts if r.get('status') == 'uploaded'])
	print(f'BATCH 6 COMPLETE: {uploaded_count} uploaded, {len(cat_map)} periodical categories linked', flush=True)


if __name__ == '__main__':
	main()
