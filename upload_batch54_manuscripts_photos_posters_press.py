'''Download full-resolution IIIF scans and upload Polona.pl Batch 54 (26 verified 1406-1895 medieval & Renaissance manuscripts, verso-verified 19th-century European photography, monumental 22-365 MP historic theatre/concert/exhibition posters, and Wikidata-linked 19th-century Polish periodicals: including 1406-1418 50 MP Pier della Vigne Frederick II letters incipit folio, 1420 50 MP Tractatus varii iuridici, 1435-1436 Wincenty Kadłubek Chronica Polonorum, ca. 1425-1450 Andrzej z Kokorzyna Tractatus super officium missae rubricated dedication folio to Cardinal Zbigniew Oleśnicki, 1470s Bruges illuminated Psalterium, 1495-1515 & 16th-c. Jan Długosz Annales manuscripts, 1527 Święty Krzyż Monastery cartulary, verso-verified photographs by Karol Ferdynand Lang [Lviv ca. 1865], Vienna Schönbrunn ca. 1875 & St. Stephen's Cathedral ca. 1880, Paris Boulevard Haussmann ca. 1885 [Maison Octava], Warsaw 61 MP Załuski Library ca. 1890, Władysław Maleszewski 68.5 MP Rome Baths of Caracalla cyanotype 1895, Kraków 60 MP St. Mary's Basilica 1895, historic posters including 1834 Kalif Bagdadu playbill, 1859 Lviv bilingual Obwieszczenie, 1878 90 MP Lviv Piotr Douillet concert poster, 1884 Złoczów Kurpiński Zamek na Czorsztynie pink playbill, 1886 365 MP Kraków Adalbert von Olchváry concert poster, 1888 186 MP Nowy Sącz Sokół Exhibition poster, 1892 157 MP Radom Doering illustrated science show poster, plus Wikidata-linked periodicals Kłosy 1875, Lech 1879 No. 35, and Wędrowiec 1881 No. 217) to Wikimedia Commons.

Saves deterministic upload receipts to `batch54_receipts.json` and skips any item
already uploaded or whose exact archival SHA-1 already exists on Commons.
'''

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import time
from typing import Any

from PIL import Image

import commons_ops
from polona_client import PolonaClient, parse_search_hit
import rights


Image.MAX_IMAGE_PIXELS = None
META_PATH = Path('downloads/batch54_discovery/meta.json')
FULL_DIR = Path('downloads/batch54_full')
RECEIPTS_PATH = Path('batch54_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Pier delle Vigne (ca 1190-1249)': 1249,
	'Wincenty Kadłubek (błogosławiony ; 1150-1223)': 1223,
	'Andrzej z Kokorzyna (?-ca 1435)': 1435,
	'Długosz, Jan (1415-1480)': 1480,
	'Lang, Karol Ferdynand (1811-1906)': 1906,
	'Maleszewski, Władysław (1869-1941)': 1941,
}


@dataclass(frozen=True)
class CuratedBatch54Item:
	'''Curated upload specification for one Polona Batch 54 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH54_ITEMS: tuple[CuratedBatch54Item, ...] = (
	CuratedBatch54Item(
		seq=1,
		stem='Pier della Vigne - Querimoniae epistulae privilegia Friderici II imperatoris (1406-1418 50 MP Gothic manuscript incipit folio with red initial, Polona BJ Rkp. 440 III)',
		description_en=(
			'High-resolution 50-megapixel scan of the rubricated Gothic incipit folio (page 4) of a 1406–1418 medieval '
			'manuscript of Pier della Vigne\'s (Pietro della Vigna, ca. 1190–1249) "Querimoniae, epistulae, privilegia '
			'Friderici II imperatoris", the imperial chancery letters of Holy Roman Emperor Frederick II; Jagiellonian '
			'Library, Kraków.'
		),
		categories=('15th-century manuscripts', 'Pietro della Vigna', 'Frederick II, Holy Roman Emperor', 'Biblioteka Jagiellońska'),
		page_index=4,
		author_override='Pier della Vigne (ca. 1190–1249)',
		date_override='1406–1418',
	),
	CuratedBatch54Item(
		seq=2,
		stem='Tractatus varii iuridici (1420 50 MP medieval Gothic legal manuscript opening folio, Polona BJ Rkp. 405 III)',
		description_en=(
			'High-resolution 50-megapixel scan of the opening two-column Gothic folio of the 1420 medieval canon and '
			'civil law compendium "Tractatus varii iuridici"; Jagiellonian Library, Kraków.'
		),
		categories=('15th-century manuscripts', 'Biblioteka Jagiellońska'),
		author_override='Anonymous medieval scribe (1420)',
		date_override='1420',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=3,
		stem='Wincenty Kadlubek - Chronica Polonorum with commentary by Jan of Dabrowka (1435-1436 medieval manuscript spread, Polona Rps BOZ 73)',
		description_en=(
			'Opening spread of a 1435–1436 Gothic manuscript of Blessed Wincenty Kadłubek\'s (ca. 1150–1223) "Chronica '
			'Polonorum" accompanied by the famous fifteenth-century scholarly commentary of Jan of Dąbrówka (ca. 1400–1472); '
			'Zamoyski Library collection, National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Wincenty Kadłubek'),
		author_override='Wincenty Kadłubek (ca. 1150–1223); Jan of Dąbrówka (ca. 1400–1472)',
		date_override='1435–1436',
	),
	CuratedBatch54Item(
		seq=4,
		stem='Andrzej z Kokorzyna - Tractatus super officium missae dedicated to Bishop Zbigniew Olesnicki (ca. 1425-1450 illuminated Gothic manuscript incipit folio, Polona Rps BOZ 1097)',
		description_en=(
			'Rubricated Gothic incipit folio (page 8) with a large penwork red initial "R" opening Kraków University '
			'rector Andrzej z Kokorzyna\'s (ca. 1379–ca. 1435) liturgical treatise "Tractatus super officium missae", '
			'dedicated to Bishop (later Cardinal) Zbigniew Oleśnicki of Kraków, copied in Poland ca. 1425–1450; '
			'Zamoyski Library collection, National Library of Poland.'
		),
		categories=('15th-century manuscripts', '15th-century illuminated manuscripts'),
		page_index=8,
		author_override='Andrzej z Kokorzyna (ca. 1379–ca. 1435)',
		date_override='ca. 1425–1450',
	),
	CuratedBatch54Item(
		seq=5,
		stem='Flemish Illuminated Psalterium from Bruges (1470s full-page gold and floral border miniature manuscript folio, Polona 3023 I Rkps)',
		description_en=(
			'Illuminated full-page miniature framed by an intricate gold, acanthus, and floral border from a 1470s '
			'Flemish illuminated "Psalterium" created in Bruges; Czartoryski Library, Kraków.'
		),
		categories=('15th-century illuminated manuscripts', 'Illuminated psalters', 'Psalters'),
		use_artwork_template=True,
		author_override='Anonymous Bruges illuminator (1470s)',
		date_override='1470s',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=6,
		stem='Jan Dlugosz - Historiae polonicae liber duodecimus covering 1435-1480 (Krakow 16th-century humanist manuscript folio, Polona 1303 Rkps)',
		description_en=(
			'Sixteenth-century Kraków rubricated humanist manuscript opening Book XII (covering the years 1435–1480) '
			'of Polish chronicler Jan Długosz\'s (1415–1480) "Historiae Polonicae"; Czartoryski Library, Kraków.'
		),
		categories=('16th-century manuscripts', 'Jan Długosz'),
		author_override='Jan Długosz (1415–1480)',
		date_override='16th century',
	),
	CuratedBatch54Item(
		seq=8,
		stem='Jan Dlugosz - Annales seu Cronice incliti Regni Poloniae Books I-VIII (ca. 1495-1515 Gothic calligraphic manuscript title page, Polona Rps 3005 III)',
		description_en=(
			'Monumental calligraphic Gothic title leaf of an early manuscript copy (ca. 1495–1515) of Books I–VIII of '
			'Jan Długosz\'s (1415–1480) "Annales seu Cronice incliti Regni Poloniae"; National Library of Poland.'
		),
		categories=('16th-century manuscripts', 'Jan Długosz'),
		author_override='Jan Długosz (1415–1480)',
		date_override='ca. 1495–1515',
	),
	CuratedBatch54Item(
		seq=9,
		stem='Privilegia libertatum et exemptionum of the Benedictine Holy Cross Abbey at Swiety Krzyz (Swiety Krzyz 1527 Renaissance cartulary opening folio, Polona Rps 12536 II)',
		description_en=(
			'Opening calligraphic folio of the 1527 Renaissance monastic cartulary "Privilegia libertatum et exemptionum '
			'concessarum per reges et principes Poloniae bonis coenobii", compiled at the Benedictine Holy Cross Abbey '
			'(Święty Krzyż) in 1527; National Library of Poland.'
		),
		categories=('16th-century manuscripts', 'Holy Cross Monastery'),
		author_override='Benedictine Abbey of Święty Krzyż (1527)',
		date_override='1527',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=13,
		stem='Karol Ferdynand Lang - Cemetery in Lviv from Widoki Miasta Lwowa series (Lviv ca. 1865 albumen photograph, Polona F.89027-W)',
		description_en=(
			'Albumen photograph of a historic Lviv cemetery from the series "Widoki Miasta Lwowa" by pioneer Galician '
			'photographer Karol Ferdynand Lang (1811–1906, studio stamp verified on verso), taken around 1865; '
			'National Library of Poland.'
		),
		categories=('Karol Ferdynand Lang', 'Lviv in the 1860s', 'Lviv'),
		author_override='Karol Ferdynand Lang (1811–1906)',
		date_override='ca. 1865',
	),
	CuratedBatch54Item(
		seq=16,
		stem='Schonbrunn Palace garden facade and fountain in Vienna (Vienna ca. 1875 albumen architectural photograph, Polona F.80765-W)',
		description_en=(
			'Nineteenth-century commercial albumen photograph of the garden facade and fountain terrace of Schönbrunn '
			'Palace in Vienna ("K. k. Lustschloss Schönbrunn. Ansicht von der Gartenseite"), ca. 1875; National Library '
			'of Poland.'
		),
		categories=('Palace of Schönbrunn', 'Vienna in the 1870s'),
		author_override='Anonymous Viennese photographer (ca. 1875)',
		date_override='ca. 1875',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=19,
		stem='St. Stephen Cathedral Stephansdom spire and roof in Vienna (Vienna ca. 1880 29 MP albumen photograph, Polona F.111422 AFF.II-151)',
		description_en=(
			'High-resolution 29-megapixel scan of a ca. 1880 architectural albumen photograph capturing the Gothic '
			'south tower and glazed tile roof of St. Stephen\'s Cathedral (Stephansdom) in Vienna; National Library '
			'of Poland.'
		),
		categories=("St. Stephen's Cathedral, Vienna", 'Vienna in the 1880s'),
		author_override='Anonymous photographer (ca. 1880)',
		date_override='ca. 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=20,
		stem='Paris Boulevard Haussmann and Eglise Saint-Augustin with horse carriages (Paris Maison Octava ca. 1885 29 MP albumen street photograph, Polona F.73033-IV)',
		description_en=(
			'High-resolution 29-megapixel scan of a ca. 1885 albumen street photograph of Boulevard Haussmann and the '
			'dome of Église Saint-Augustin in Paris with horse-drawn carriages and pedestrians (verso bears print '
			'retailer stamp "Maison Octava, 7 Rue de Castiglione, Paris"); National Library of Poland.'
		),
		categories=('19th-century photographs of Paris', 'Paris in the 1880s', 'Boulevard Haussmann (Paris)', 'Église Saint-Augustin de Paris'),
		author_override='Anonymous French photographer / Maison Octava (Paris, ca. 1885)',
		date_override='ca. 1885',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=21,
		stem='Zaluski Library Building Dom pod Krolami in Warsaw (Warsaw ca. 1890 61 MP archival photograph, Polona F.56020-IVA)',
		description_en=(
			'High-resolution 61-megapixel scan of a ca. 1890 mounted archival photograph of the historic Załuski '
			'Library building (Dom pod Królami) on Daniłowiczowska Street in Warsaw; National Library of Poland.'
		),
		categories=('Załuski Library', 'Historical photographs of Warsaw', 'Warsaw in the 1890s'),
		author_override='Anonymous photographer (Warsaw, ca. 1890)',
		date_override='ca. 1890',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=23,
		stem='Wladyslaw Maleszewski - Baths of Caracalla arch in Rome (Rome 1895 68.5 MP cyanotype photograph, Polona F.81413 AFF.IV-17)',
		description_en=(
			'High-resolution 68.5-megapixel scan of Polish amateur photographer Władysław Maleszewski\'s (1869–1941) '
			'blue-toned cyanotype architectural study of a monumental Roman brick arch at the Baths of Caracalla in '
			'Rome, 1895; National Library of Poland.'
		),
		categories=('Baths of Caracalla', '19th-century photographs of Rome', 'Rome in the 1890s', 'Cyanotypes'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch54Item(
		seq=24,
		stem='St. Mary Basilica and Main Market Square in Krakow (Krakow Verlag von Kutrzeba & Murczynski 1895 60 MP archival photograph, Polona F.12658 F.T.IV A)',
		description_en=(
			'High-resolution 60-megapixel scan of an 1895 trilingual-captioned commercial architectural photograph '
			'of St. Mary\'s Basilica, the Cloth Hall corner, and horse cabs on Kraków\'s Main Market Square, '
			'published by Verlag von Kutrzeba & Murczyński in Kraków, 1895; National Library of Poland.'
		),
		categories=('Saint Mary Basilica in Kraków', 'Kraków in the 1890s'),
		author_override='Verlag von Kutrzeba & Murczyński (Kraków, 1895)',
		date_override='1895',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=26,
		stem='Kalif Bagdadu by Francois-Adrien Boieldieu Polish theatre playbill (19 January 1834 22 MP archival broadside, Polona DZS XIXA 6a)',
		description_en=(
			'High-resolution 22-megapixel scan of a 19 January 1834 Polish theatre playbill announcing a performance '
			'of François-Adrien Boieldieu\'s comic opera "Kalif Bagdadu" (Le calife de Bagdad) alongside the comedies '
			'"Kuzynek" and "Korespondencya"; National Library of Poland.'
		),
		categories=('Posters of Poland', 'Theatre posters', '19th-century posters'),
		author_override='Anonymous Polish theatre press (1834)',
		date_override='1834-01-19',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=27,
		stem='Obwieszczenie Kundmachung bilingual Polish-German Galician proclamation (Lviv M. F. Poremba 1859 46 MP broadside, Polona 224653 IV 71)',
		description_en=(
			'High-resolution 46-megapixel scan of an 1859 bilingual Polish and German official Galician broadside '
			'("Obwieszczenie / Kundmachung"), printed in Lviv (Lwów) by M. F. Poremba in 1859; Jagiellonian Library, Kraków.'
		),
		categories=('Posters of Poland', '19th-century posters', 'Lviv', 'Biblioteka Jagiellońska'),
		author_override='M. F. Poremba (Lviv, 1859)',
		date_override='1859',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=28,
		stem='Sztuczna wystawa obrazow historycznych i okolic w optycznym sposobie optical panorama poster (Krakow 1830-1860 broadside, Polona 224657 V 7-3)',
		description_en=(
			'Nineteenth-century Kraków broadside advertising an optical panorama exhibition of historical paintings '
			'and world cityscapes ("Sztuczna wystawa obrazów historycznych i okolic w optycznym sposobie"), printed '
			'in Kraków between 1830 and 1860; Jagiellonian Library, Kraków.'
		),
		categories=('Posters of Poland', '19th-century posters', 'Biblioteka Jagiellońska'),
		author_override='Anonymous Kraków printer (1830–1860)',
		date_override='1830–1860',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=29,
		stem='Koncert pianisty Piotra Douillet in Lviv Town Hall on 3 April 1878 (Lviv 1878 90 MP turquoise concert poster, Polona BJ Muz. DZS 4,19)',
		description_en=(
			'High-resolution 90-megapixel scan of an 1878 turquoise concert poster announcing a Bösendorfer piano '
			'recital by pianist Piotr (Pierre) Douillet with soprano Maria Dobrzańska at the Lviv Town Hall on '
			'3 April 1878; Jagiellonian Library, Kraków.'
		),
		categories=('Posters of Poland', 'Concert posters', '19th-century posters', 'Lviv in the 1870s', 'Biblioteka Jagiellońska'),
		author_override='Anonymous Lviv printer (1878)',
		date_override='1878-04-03',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=30,
		stem='Teatr Polski w Zloczowie playbill for Karol Kurpinski opera Zamek na Czorsztynie (Zolochiv O. Zukerkandel 21 December 1884 pink theatre poster, Polona 224660 IV 40-18)',
		description_en=(
			'Pink-paper Polish theatre playbill printed in Złoczów (Zolochiv) by O. Zukerkandel & Son announcing a '
			'benefit performance on 21 December 1884 of Karol Kurpiński\'s opera "Zamek na Czorsztynie" and "Godzina '
			'małżeństwa" by Piotr Woźniakowski\'s Polish Theatre troupe; Jagiellonian Library, Kraków.'
		),
		categories=('Posters of Poland', 'Theatre posters', '19th-century posters', 'Zolochiv', 'Karol Kurpiński', 'Biblioteka Jagiellońska'),
		author_override='Drukarnia O. Zukerkandla i Syna (Złoczów, 1884)',
		date_override='1884-12-21',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=31,
		stem='Wielki Koncert Adalbert von Olchvary in Park Krakowski on 10 September 1886 (Krakow W. Kornecki 1886 365 MP bilingual Polish-German concert poster, Polona BJ Muz. DZS 8,6)',
		description_en=(
			'Monumental 365-megapixel scan of a bilingual Polish and German concert poster printed in Kraków by '
			'W. Kornecki announcing a grand recital by Hungarian violin virtuoso Adalbert (Wojciech) von Olchváry '
			'in Park Krakowski on 10 September 1886; Jagiellonian Library, Kraków.'
		),
		categories=('Posters of Poland', 'Concert posters', '19th-century posters', 'Kraków in the 1880s', 'Biblioteka Jagiellońska'),
		author_override='W. Kornecki (Kraków, 1886)',
		date_override='1886-09-10',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=32,
		stem='Wystawa artystyczna i archeologiczna Sokol w Nowym Saczu (Nowy Sacz 9 June 1888 186 MP exhibition poster, Polona 224660 IV 22-71)',
		description_en=(
			'High-resolution 186-megapixel scan of an 1888 exhibition poster announcing the Artistic and Archaeological '
			'Exhibition organized by the Sokół Gymnastic Society in Nowy Sącz opening on 9 June 1888; Jagiellonian '
			'Library, Kraków.'
		),
		categories=('Posters of Poland', '19th-century posters', 'Nowy Sącz', 'Biblioteka Jagiellońska'),
		author_override='Anonymous printer (Nowy Sącz, 1888)',
		date_override='1888-06-09',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=33,
		stem='Fizyk angielski Doering w Teatrze Letnim w Radomiu illustrated science show poster (Radom Jozef Grodzicki 10 July 1892 157 MP poster, Polona 224628 V b-4)',
		description_en=(
			'High-resolution 157-megapixel scan of an illustrated 1892 Radom Summer Theatre poster printed by Józef '
			'Grodzicki announcing optical and scientific stage demonstrations by the "English physicist Doering" '
			'beginning 10 July 1892, featuring a large wood-engraved auditorium scene; Jagiellonian Library, Kraków.'
		),
		categories=('Posters of Poland', 'Theatre posters', '19th-century posters', 'Radom', 'Biblioteka Jagiellońska'),
		author_override='Józef Grodzicki (Radom, 1892)',
		date_override='1892-07-10',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=36,
		stem='Klosy czasopismo illustrowane tygodniowe 20-volume index 1865-1875 compiled by Maksymilian Glucksberg (Warsaw S. Lewental 1876 title page, Polona P.35004 A)',
		description_en=(
			'Title page of the ten-year cumulative index ("Spis rzeczy zawartych w dwudziestu tomach czasopisma '
			'illustrowanego tygodniowego Kłosy", 1 July 1865 – 1 July 1875) compiled by Maksymilian Glücksberg and '
			'published in Warsaw by Salomon Lewental in 1876; National Library of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Salomon Lewental; Maksymilian Glücksberg (1838–1894)',
		date_override='1876',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=37,
		stem='Lech Tygodnik Ilustrowany Year 2 No. 35 (Poznan Jozef Chociszewski 30 August 1879 front page with Zamek Wilczki, Polona 883 III czasop.)',
		description_en=(
			'Front page of the Poznań illustrated weekly "Lech: tygodnik ilustrowany", Year 2, No. 35 (30 August 1879), '
			'edited and published by Józef Chociszewski (1837–1914) with wood-engraved masthead; Jagiellonian Library, Kraków.'
		),
		categories=('Lech (Poznań periodical)', 'Biblioteka Jagiellońska'),
		author_override='Józef Chociszewski (1837–1914)',
		date_override='1879-08-30',
		allow_anonymous_override=True,
	),
	CuratedBatch54Item(
		seq=38,
		stem='Wedrowiec Series 3 Vol. 9 No. 217 (Warsaw Jozef Unger 24 February 1881 illustrated front page, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of the Warsaw weekly geographical and cultural magazine "Wędrowiec", Series 3, '
			'Vol. 9, No. 217 (24 February 1881), published by Józef Unger (1817–1874) and printed in Warsaw; '
			'National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Wędrowiec (Józef Unger, Warsaw, 1881)',
		date_override='1881-02-24',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 54 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 54 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 54 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH54_ITEMS, 1):
		row = meta[item.seq]
		rec = parse_search_hit(row['raw_search_hit'], row['raw_object_json'])
		oid = rec.object_id
		decision = rights.evaluate_rights(
			rec,
			visual_2d_verified=True,
			author_death_years=CREATOR_DEATH_YEARS,
			allow_anonymous_override=item.allow_anonymous_override,
			current_year=2026,
		)
		if not decision.eligible:
			raise RuntimeError(f'Rights gate rejected [{order:02d}] #{item.seq} ({oid}): {decision.reason}')
		if dry_run:
			title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
			print(
				f'DRY-RUN [{order:02d}/{len(BATCH54_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH54_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[item.page_index]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=600)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH54_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size
		if max(width, height) < 800:
			raise RuntimeError(f'Unexpectedly small full scan for {oid}: {width}x{height}')

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 54,
				'seq': item.seq,
				'object_id': oid,
				'old_id': rec.old_id,
				'status': 'skipped_sha1',
				'existing_titles': dup_sha1,
				'sha1': sha1,
			})
			save_receipts(receipts)
			continue

		wikitext = commons_ops.build_commons_wikitext(
			rec,
			decision,
			description_en=item.description_en,
			description_be='',
			categories=item.categories,
			page_index=item.page_index,
			use_artwork_template=item.use_artwork_template,
			author_override=item.author_override,
			date_override=item.date_override,
		)
		target_title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
		summary = (
			f'Upload archival public-domain scan from Polona.pl '
			f'({width}×{height} px, {rec.call_number or rec.object_id}): {rec.title}'
		)

		t1 = time.monotonic()
		uploaded = commons_ops.upload_to_commons(local_path, target_title, wikitext, summary)
		dt_up = time.monotonic() - t1
		print(
			f'UPLOADED [{order:02d}/{len(BATCH54_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 54,
			'order': order,
			'seq': item.seq,
			'object_id': oid,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.page_url(item.page_index),
			'commons_title': uploaded['title'],
			'commons_url': uploaded['url'],
			'sha1': uploaded['sha1'],
			'sha256': sha256,
			'width': uploaded['width'],
			'height': uploaded['height'],
			'bytes': uploaded['size'],
			'license': decision.license_wikitext,
			'status': 'uploaded',
		})
		save_receipts(receipts)
		time.sleep(2.0)

	if not dry_run:
		print(f'BATCH 54 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
