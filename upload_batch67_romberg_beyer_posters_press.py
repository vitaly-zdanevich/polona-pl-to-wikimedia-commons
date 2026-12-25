'''Download full-resolution IIIF scans and upload Polona.pl Batch 67 (28 verified 1824-1895 verso-inspected 19th-century photographs, monumental 1824-1882 concert/opera/circus posters up to 168 MP, and Wikidata-linked 19th-century Polish periodicals: including Karol Beyer 1861 4.5 MP higher-resolution Warsaw Municipal Delegation group portrait, ca. 1865 Milan Cathedral & Galleria Vittorio Emanuele II albumen prints, 1877 & 1879 Robert Halm Bohemian Switzerland prints, ca. 1890 Stanisław Witkiewicz Zakopane Villa Chata & Jadwiga Janczewska prints, 1895 65-68 MP Władysław Maleszewski Naples cyanotypes, 20 December 1824 82 MP Vilnius Town Hall Bernhard Romberg cello concert poster, 1837 Warsaw Teatr Wielki Rossini Il turco in Italia poster, 1846 red Warsaw Teatr Wielki Flotow Alessandro Stradella poster, 1854 115 MP red concert poster of 11-year-old pianist Aleksander Bogucki, 1859 127 MP Nowy Sącz Polish Theatre Eudoksia Czartoryjska poster, 168 MP red Kraków Cyrk Beketow poster, 1870 79 MP green Kraków Wielki Bal & Bal Akademicki posters, 1873 Chełm bilingual Russian-Polish theatre playbill, 1882 163.5 MP Kraków illustrated Cyrk Teodora Sidolego poster, plus Wikidata-linked front pages of Przyjaciel Ludu 1841 & 1843, Lech 1878 Cardinal Alessandro Franchi, Kłosy 1881 & 1883, Wędrowiec 1881 & 1885, and Kurjer Warszawski 1888) to Wikimedia Commons.

Saves deterministic upload receipts to `batch67_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch67_discovery/meta.json')
FULL_DIR = Path('downloads/batch67_full')
RECEIPTS_PATH = Path('batch67_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Beyer, Karol (1818-1877)': 1877,
	'Halm, Robert (1828-1910)': 1910,
	'Witkiewicz, Stanisław (1851-1915)': 1915,
	'Maleszewski, Władysław (1869-1941)': 1941,
}


@dataclass(frozen=True)
class CuratedBatch67Item:
	'''Curated upload specification for one Polona Batch 67 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH67_ITEMS: tuple[CuratedBatch67Item, ...] = (
	CuratedBatch67Item(
		seq=2,
		stem='Karol Beyer - Warsaw Municipal Delegation Delegacja Miejska group portrait (Warsaw 1861 full mounted albumen print, Polona F.6691)',
		description_en=(
			'Full-resolution 1861 mounted group portrait photograph (photomontage) by Polish pioneer photographer '
			'Karol Beyer (1818–1877) depicting the 14 members of the Warsaw Municipal Delegation (Delegacja Miejska) '
			'including Józef Ignacy Kraszewski, Leopold Kronenberg, Tytus Chałubiński, Mathias Rosen, and Karol '
			'Beyer himself; manuscript key on verso; National Library of Poland.'
		),
		categories=('Karol Beyer', 'Warsaw in the 1860s', '19th-century photographs of Poland'),
		author_override='Karol Beyer (1818–1877)',
		date_override='1861',
	),
	CuratedBatch67Item(
		seq=3,
		stem='Milan Cathedral Duomo di Milano west facade (ca. 1865 albumen photograph, Polona F.80755-W)',
		description_en=(
			'Early ca. 1865 albumen architectural photograph showing the Gothic west facade and spires of Milan '
			'Cathedral (Duomo di Milano) from Piazza del Duomo; verso inspected clean; National Library of Poland.'
		),
		categories=('Duomo (Milan)', '19th-century photographs of Italy'),
		author_override='Anonymous (ca. 1865 Italian photographer)',
		date_override='ca. 1865',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=4,
		stem='Galleria Vittorio Emanuele II Milan interior arcade (ca. 1865 albumen photograph, Polona F.80752-W)',
		description_en=(
			'Early albumen architectural photograph of the glass-vaulted shopping arcade of Galleria Vittorio '
			'Emanuele II in Milan, ca. 1865; verso inspected clean; National Library of Poland.'
		),
		categories=('Galleria Vittorio Emanuele II (Milan)', '19th-century photographs of Italy'),
		author_override='Anonymous (ca. 1865 Italian photographer)',
		date_override='ca. 1865',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=8,
		stem='Robert Halm - Bohemian Switzerland hillside pavilion and terrace (1877 24 MP cabinet print, Polona F.25089-G)',
		description_en=(
			'Mounted 24 MP 1877 albumen photograph by Robert Halm (1828–1910) depicting a hillside wooden resort '
			'pavilion with arched stone terraces in Bohemian Switzerland (Böhmische Schweiz); verso inspected clean; '
			'National Library of Poland.'
		),
		categories=('České Švýcarsko',),
		author_override='Robert Halm (1828–1910)',
		date_override='1877',
	),
	CuratedBatch67Item(
		seq=9,
		stem='Robert Halm - Bohemian Switzerland sandstone rock ledges with visitors (1879 27 MP cabinet print, Polona F.25090-G)',
		description_en=(
			'Mounted 27 MP 1879 landscape albumen photograph by Robert Halm (1828–1910) showing hikers atop layered '
			'sandstone formations in Bohemian Switzerland (Böhmische Schweiz); verso inspected clean; National '
			'Library of Poland.'
		),
		categories=('České Švýcarsko',),
		author_override='Robert Halm (1828–1910)',
		date_override='1879',
	),
	CuratedBatch67Item(
		seq=11,
		stem='Stanislaw Witkiewicz - Dembowski Villa Chata in Zakopane in winter snow (Zakopane ca. 1890 photograph, Polona Pamiatki-8a)',
		description_en=(
			'ca. 1890 winter photograph by Polish painter, architect, and creator of the Zakopane Style Stanisław '
			'Witkiewicz (1851–1915), showing the snow-covered Dembowski Villa "Chata" among pines in Zakopane; '
			'National Library of Poland.'
		),
		categories=('Zakopane', '19th-century photographs of Poland'),
		author_override='Stanisław Witkiewicz (1851–1915)',
		date_override='ca. 1890',
	),
	CuratedBatch67Item(
		seq=12,
		stem='Stanislaw Witkiewicz - Portrait of Jadwiga Janczewska in Villa Chata Zakopane (Zakopane ca. 1890 photograph, Polona Pamiatki-8d)',
		description_en=(
			'ca. 1890 interior portrait photograph by Stanisław Witkiewicz (1851–1915) showing Jadwiga Janczewska '
			'seated in a wicker armchair at Villa "Chata" in Zakopane; National Library of Poland.'
		),
		categories=('Zakopane', '19th-century photographs of Poland'),
		author_override='Stanisław Witkiewicz (1851–1915)',
		date_override='ca. 1890',
	),
	CuratedBatch67Item(
		seq=15,
		stem='Wladyslaw Maleszewski - Harbor sailing ships and quayside in Naples cyanotype (Naples 1895 65 MP blue cyanotype, Polona F.81407-AFF.IV-17)',
		description_en=(
			'Large-format 65 MP 1895 blue cyanotype photograph by Polish photographer Władysław Maleszewski '
			'(1869–1941) capturing masted sailing vessels and dockworkers along the waterfront of Naples; National '
			'Library of Poland.'
		),
		categories=('Cyanotypes', 'Naples in the 1890s', 'Naples in the 19th century', '19th-century photographs of Italy'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch67Item(
		seq=16,
		stem='Wladyslaw Maleszewski - Horse carriage and historic street buildings in Naples cyanotype (Naples 1895 68 MP blue cyanotype, Polona F.81338-AFF.IV-17)',
		description_en=(
			'Large-format 68 MP 1895 blue cyanotype street photograph by Polish photographer Władysław Maleszewski '
			'(1869–1941) depicting a horse-drawn carriage and neoclassical storefronts in Naples; National Library '
			'of Poland.'
		),
		categories=('Cyanotypes', 'Naples in the 1890s', 'Naples in the 19th century', '19th-century photographs of Italy'),
		author_override='Władysław Maleszewski (1869–1941)',
		date_override='1895',
	),
	CuratedBatch67Item(
		seq=18,
		stem='Bernhard Romberg Vilnius Town Hall cello concert poster 20 December 1824 (Vilnius 1824 82 MP poster, Polona BJ Muz. DZS 2-17)',
		description_en=(
			'Monumental 82 MP 1824 Polish concert poster announcing a vocal and instrumental concert by renowned '
			'German cello virtuoso and composer Bernhard Romberg (1767–1841), together with his son Karl and '
			'daughter Bernardine, at Vilnius Town Hall ("W Sali Ratuszowej") on 20 December 1824; Jagiellonian '
			'Library, Kraków.'
		),
		categories=('Bernhard Romberg', 'Concert posters', '1824 posters', 'Vilnius in the 19th century', 'Biblioteka Jagiellońska'),
		author_override='Anonymous (1824 Vilnius printer)',
		date_override='1824-12-20',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=19,
		stem='Teatr Wielki Warsaw 4 July 1837 opera playbill - Gioachino Rossini Turek we Wloszech Il turco in Italia (Warsaw 1837 25 MP poster, Polona DZS XIXA 6a)',
		description_en=(
			'25 MP 1837 Warsaw Grand Theatre (Wielki Teatr) playbill announcing the 4 July 1837 Polish performance '
			'of Gioachino Rossini\'s comic opera "Turek we Włoszech" (Il turco in Italia), featuring Vienna court '
			'ballerina Helena Schlanzowska in the ballet divertissement; National Library of Poland.'
		),
		categories=('Grand Theatre in Warsaw', 'Gioachino Rossini', '1837 posters', 'Theatre posters of Poland'),
		author_override='Grand Theatre, Warsaw',
		date_override='1837-07-04',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=20,
		stem='Teatr Wielki Warsaw 20 June 1846 red premiere playbill - Friedrich von Flotow Alexander Stradella (Warsaw 1846 23 MP poster, Polona DZS XIXA 6a)',
		description_en=(
			'Red-printed 23 MP 1846 Warsaw Grand Theatre (Wielki Teatr) premiere playbill announcing the first '
			'Warsaw performance on 20 June 1846 of Friedrich von Flotow\'s romantic opera "Alessandro Stradella" '
			'("Alexander Stradella"); National Library of Poland.'
		),
		categories=('Grand Theatre in Warsaw', 'Alessandro Stradella (opera)', '1846 posters', 'Theatre posters of Poland'),
		author_override='Grand Theatre, Warsaw',
		date_override='1846-06-20',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=21,
		stem='Eleven-year-old pianist Aleksander Bogucki bilingual concert poster 1854 (1854 115 MP red-printed poster, Polona BJ Muz. DZS 4-8)',
		description_en=(
			'Monumental 115 MP red-ink bilingual German-Polish concert poster from 1854 advertising a recital by '
			'eleven-year-old piano prodigy Aleksander Bogucki; Jagiellonian Library, Kraków.'
		),
		categories=('Concert posters', '1854 posters', 'Posters of Poland', 'Biblioteka Jagiellońska'),
		author_override='Anonymous (1854 printer)',
		date_override='1854',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=22,
		stem='Nowy Sacz Polish Theatre 11 September 1859 playbill - Eudoksia Czartoryjska czyli Tatarzy na Podolu (Nowy Sacz J. Pisz 1859 127 MP poster, Polona 224660 IV 22-67)',
		description_en=(
			'Monumental 127 MP 1859 Polish theatre playbill printed in Nowy Sącz by J. Pisz announcing the 11 '
			'September 1859 premiere of the historical drama "Eudoksia Czartoryjska czyli Tatarzy na Podolu"; '
			'National Library of Poland.'
		),
		categories=('1859 posters', 'Theatre posters of Poland', 'Nowy Sącz', 'Posters of Poland'),
		author_override='J. Pisz printing house (Nowy Sącz)',
		date_override='1859-09-11',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=23,
		stem='Cyrk Beketow Krakow Plac Wielopolski red circus poster (Krakow ca. 1860 168 MP poster, Polona 224652 V 14)',
		description_en=(
			'Monumental 168 MP red-printed Kraków circus poster for Beketow Circus ("Cyrk Beketow", Plac '
			'Wielopolski), advertising two gala performances featuring the Howarth-Nielsens and "La Espagnola"; '
			'National Library of Poland.'
		),
		categories=('Circus posters', 'Posters of Kraków', '1860 posters', 'Posters of Poland'),
		author_override='Anonymous (mid-19th-century Kraków printer)',
		date_override='ca. 1860',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=24,
		stem='Krakow Kleparz Hotel Lwowski 16 January 1870 green bilingual Wielki Bal Grosser Ball poster (Krakow 1870 79 MP poster, Polona 224657 V 2-8)',
		description_en=(
			'Large-format 79 MP green-tinted bilingual Polish-German ball poster advertising "Wielki Bal / Grosser '
			'Ball" on 16 January 1870 at Hotel Lwowski in Kleparz, Kraków; National Library of Poland.'
		),
		categories=('1870 posters', 'Posters of Kraków', '19th-century posters', 'Posters of Poland'),
		author_override='Anonymous (1870 Kraków printer)',
		date_override='1870-01-16',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=25,
		stem='Krakow 12 January 1870 Bal Akademicki university ball poster (Krakow 1870 poster, Polona 224657 V 2-11)',
		description_en=(
			'Bold typographic 1870 Kraków poster announcing the "Bal Akademicki" (Academic Ball) on Wednesday '
			'12 January 1870; National Library of Poland.'
		),
		categories=('1870 posters', 'Posters of Kraków', '19th-century posters', 'Posters of Poland'),
		author_override='Anonymous (1870 Kraków printer)',
		date_override='1870-01-12',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=26,
		stem='Chelm 1873 bilingual Russian-Polish theatre playbill - Majster i Czeladnik and Dawne Grzechy (Chelm 1873 35 MP poster, Polona 224660 IV 4-4)',
		description_en=(
			'Large-format 35 MP 1873 bilingual Russian-Polish theatre playbill for Jan Okoński\'s troupe in Chełm, '
			'announcing performances of Józef Korzeniowski\'s "Majster i czeladnik" and "Dawne grzechy"; National '
			'Library of Poland.'
		),
		categories=('1873 posters', 'Theatre posters of Poland', 'Chełm', 'Posters of Poland'),
		author_override='Anonymous (1873 Chełm printer)',
		date_override='1873',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=27,
		stem='Cyrk Teodora Sidolego Krakow Hotel Klein illustrated bilingual circus poster (Krakow 1882 163.5 MP poster, Polona 224652 V 42)',
		description_en=(
			'Monumental 163.5 MP 1882 illustrated bilingual Polish-German circus poster for Theodor Sidoli\'s Circus '
			'in the garden of Hotel Klein in Kraków, featuring woodcut equestrian and acrobatic scenes; National '
			'Library of Poland.'
		),
		categories=('Circus posters', '1882 posters', 'Posters of Kraków', 'Posters of Poland'),
		author_override='Anonymous (1882 Kraków printer for Circus Th. Sidoli)',
		date_override='1882',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=28,
		stem='Przyjaciel Ludu Year 7 No. 30 - 23 January 1841 woodcut front page (Leszno Ernest Gunther 1841, Polona 443 III czasop.)',
		description_en=(
			'Front page of the Polish illustrated weekly "Przyjaciel Ludu" (Leszno: Ernest Günther), Year 7, Vol. 2, '
			'No. 30 (23 January 1841), featuring a classical architectural column woodcut; National Library of Poland.'
		),
		categories=('Przyjaciel Ludu',),
		author_override='Przyjaciel Ludu (Leszno: Ernest Günther)',
		date_override='1841-01-23',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=29,
		stem='Przyjaciel Ludu Year 10 No. 4 - 22 July 1843 front page (Leszno Ernest Gunther 1843, Polona 443 III czasop.)',
		description_en=(
			'Front page of the Polish illustrated weekly "Przyjaciel Ludu" (Leszno: Ernest Günther), Year 10, Vol. 1, '
			'No. 4 (22 July 1843); National Library of Poland.'
		),
		categories=('Przyjaciel Ludu',),
		author_override='Przyjaciel Ludu (Leszno: Ernest Günther)',
		date_override='1843-07-22',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=31,
		stem='Lech Tygodnik Illustrowany Year 1 No. 15 - 13 April 1878 Cardinal Alessandro Franchi portrait front page (Poznan Jozef Chociszewski 1878, Polona P.24626 A)',
		description_en=(
			'Illustrated front page of the Poznań weekly "Lech: tygodnik illustrowany" (Józef Chociszewski), Year 1, '
			'No. 15 (13 April 1878), featuring an engraved portrait of Vatican Cardinal Secretary of State Alessandro '
			'Franchi (1819–1878); National Library of Poland.'
		),
		categories=('Lech (Poznań periodical)', 'Alessandro Franchi'),
		author_override='Lech (Poznań: Józef Chociszewski)',
		date_override='1878-04-13',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=32,
		stem='Klosy Vol. 33 No. 847 - 22 September 1881 illustrated weekly front page (Warsaw S. Lewental 1881, Polona P.35004 A)',
		description_en=(
			'Illustrated front page of the Warsaw cultural weekly "Kłosy" (Salomon Lewental), Vol. 33, No. 847 '
			'(22 September 1881), featuring historical metalcraft illustrations beneath the ornate masthead; '
			'National Library of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Kłosy (Warsaw: Salomon Lewental)',
		date_override='1881-09-22',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=33,
		stem='Wedrowiec Series 3 Vol. 9 No. 232 - 9 June 1881 illustrated weekly front page (Warsaw Jozef Unger 1881, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of the Warsaw geographical and literary weekly "Wędrowiec" (Józef Unger), '
			'Series 3, Vol. 9, No. 232 (9 June 1881), featuring an ethnographic wood engraving from Kokand; National '
			'Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Wędrowiec (Warsaw: Józef Unger)',
		date_override='1881-06-09',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=34,
		stem='Klosy Vol. 36 No. 918 - 1 February 1883 illustrated weekly front page (Warsaw S. Lewental 1883, Polona P.35004 A)',
		description_en=(
			'Illustrated front page of the Warsaw cultural weekly "Kłosy" (Salomon Lewental), Vol. 36, No. 918 '
			'(1 February 1883), featuring an engraved Middle Eastern street scene under the classic masthead; '
			'National Library of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Kłosy (Warsaw: Salomon Lewental)',
		date_override='1883-02-01',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=35,
		stem='Wedrowiec Year 23 No. 19 - 7 May 1885 illustrated weekly front page (Warsaw 1885, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of the Warsaw weekly "Wędrowiec", Year 23, No. 19 (7 May 1885), featuring a '
			'wood engraving accompanying African expedition reports; National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Wędrowiec (Warsaw)',
		date_override='1885-05-07',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=36,
		stem='Kurjer Warszawski Year 68 No. 172 - 23 June 1888 morning edition with Dewajtis (Warsaw 1888, Polona 508 III czasop.)',
		description_en=(
			'Front page of the Polish daily newspaper "Kurjer Warszawski" (Year 68, No. 172, morning edition, '
			'23 June 1888), containing a serialized installment of Maria Rodziewiczówna\'s novel "Dewajtis"; '
			'National Library of Poland.'
		),
		categories=('Kurjer Warszawski',),
		author_override='Kurjer Warszawski (Warsaw)',
		date_override='1888-06-23',
		allow_anonymous_override=True,
	),
	CuratedBatch67Item(
		seq=37,
		stem='Kurjer Warszawski Year 68 No. 168 - 19 June 1888 morning edition (Warsaw 1888, Polona 508 III czasop.)',
		description_en=(
			'Front page of the Polish daily newspaper "Kurjer Warszawski" (Year 68, No. 168, morning edition, '
			'19 June 1888); National Library of Poland.'
		),
		categories=('Kurjer Warszawski',),
		author_override='Kurjer Warszawski (Warsaw)',
		date_override='1888-06-19',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 67 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 67 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 67 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH67_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH67_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH67_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH67_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 67,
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
			f'UPLOADED [{order:02d}/{len(BATCH67_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 67,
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
		print(f'BATCH 67 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
