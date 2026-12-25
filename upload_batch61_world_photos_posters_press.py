'''Download full-resolution IIIF scans and upload Polona.pl Batch 61 (26 museum-grade 1836-1895 verso-verified 19th-century world photographs, monumental 1846-1887 bilingual historic posters & broadsides up to 165 MP, and Wikidata-linked 19th-century Polish periodicals: including ca. 1862 49-50 MP Anton Wilhelm Hammerschmidt Cairo Citadel & Cairo panorama, ca. 1865 Auguste Garcin Cascade de Barberine waterfall, ca. 1870 70 MP Félix Bonfils Jerusalem Dome of the Rock interior & pre-1885 69 MP Athens Acropolis, ca. 1870 69 MP 4-panel Jerusalem albumen sheet, 1877 & 1883 Robert Halm Bohemian Switzerland views, ca. 1880 W. & D. Downey London portrait of Sarah Bernhardt, ca. 1880 25 MP Bernese Oberland Trümmelbach Falls, ca. 1895 37 MP Elliott & Fry London portrait of Joseph Lister, 1846 Kraków Uprising Austro-Russian occupation proclamation, 1860 165 MP & 78 MP Lviv bilingual German-Polish ball posters, 5 January 1864 Warsaw January Uprising underground broadside, 1878 146 MP & 139 MP Kraków Sidoli Circus illustrated posters featuring human cannonball John Holtum, 1882 39 MP Lviv Alfred Młocki obituary broadside, 1887 Częstochowa Kolej Żelazna playbill, plus Wikidata-linked front pages of Przyjaciel Ludu 1836 & 1847, Kłosy 1868, Wędrowiec 1871 & 1884 Henri Martin, and Kurjer Warszawski 1888) to Wikimedia Commons.

Saves deterministic upload receipts to `batch61_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch61_discovery/meta.json')
FULL_DIR = Path('downloads/batch61_full')
RECEIPTS_PATH = Path('batch61_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Hammerschmidt, Wilhelm (18..-1869)': 1887,
	'Garcin, Auguste (1816-1895)': 1895,
	'Bonfils, Félix (1831-1885)': 1885,
	'Halm, Robert (1828-1910)': 1910,
}


@dataclass(frozen=True)
class CuratedBatch61Item:
	'''Curated upload specification for one Polona Batch 61 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH61_ITEMS: tuple[CuratedBatch61Item, ...] = (
	CuratedBatch61Item(
		seq=1,
		stem='Anton Wilhelm Hammerschmidt - Cairo Citadel and Mosque of Muhammad Ali viewed from the north (ca. 1862 49 MP albumen print, Polona F.24875-AFF.IV-10)',
		description_en=(
			'Large-format 49 MP albumen print photograph by German pioneer photographer Anton Wilhelm Hammerschmidt '
			'(1822–1887) showing the Cairo Citadel and the Mosque of Muhammad Ali viewed from the north, ca. 1862; '
			'verso inspected clean; National Library of Poland.'
		),
		categories=(
			'Wilhelm Hammerschmidt',
			'Cairo Citadel',
			'Cairo in the 1860s',
			'19th-century photographs of Egypt',
		),
		author_override='Anton Wilhelm Hammerschmidt (1822–1887)',
		date_override='ca. 1862',
	),
	CuratedBatch61Item(
		seq=2,
		stem='Anton Wilhelm Hammerschmidt - Panorama of Cairo with historic mosques and minarets (ca. 1862 50 MP albumen print, Polona F.24876-AFF.IV-10)',
		description_en=(
			'Large-format 50 MP albumen print photograph by German pioneer photographer Anton Wilhelm Hammerschmidt '
			'(1822–1887) showing a rooftop panorama of historic Cairo, ca. 1862; verso inspected clean; National '
			'Library of Poland.'
		),
		categories=(
			'Wilhelm Hammerschmidt',
			'Cairo in the 1860s',
			'19th-century photographs of Egypt',
		),
		author_override='Anton Wilhelm Hammerschmidt (1822–1887)',
		date_override='ca. 1862',
	),
	CuratedBatch61Item(
		seq=3,
		stem='Auguste Garcin - Cascade de Barberine waterfall in the Swiss Alps (ca. 1865 albumen print, Polona F.80775-W)',
		description_en=(
			'Early Alpine landscape albumen print photograph by Swiss photographer Auguste Garcin (1816–1895) '
			'depicting travelers before the Cascade de Barberine waterfall in Valais, Switzerland, ca. 1865; studio '
			'monogram verified on verso; National Library of Poland.'
		),
		categories=(
			'Auguste Garcin',
			'Waterfalls in Switzerland',
			'Canton of Valais',
			'19th-century photographs of Switzerland',
		),
		author_override='Auguste Garcin (1816–1895)',
		date_override='ca. 1865',
	),
	CuratedBatch61Item(
		seq=7,
		stem='Felix Bonfils - Interior of the Dome of the Rock in Jerusalem (ca. 1870 70 MP albumen print, Polona F.20325-AFF.III-54)',
		description_en=(
			'Large-format 70 MP albumen print photograph by French photographer Félix Bonfils (1831–1885) titled '
			'"Jérusalem, intérieur de la mosquée d\'Omar", showing the interior arcade and screen of the Dome of the '
			'Rock in Jerusalem, ca. 1870; National Library of Poland.'
		),
		categories=(
			'Félix Bonfils',
			'Interior of the Dome of the Rock',
			'Jerusalem in the 1870s',
			'19th-century photographs of Palestine',
		),
		author_override='Félix Bonfils (1831–1885)',
		date_override='ca. 1870',
	),
	CuratedBatch61Item(
		seq=8,
		stem='Jerusalem four-panel mounted albumen photograph album leaf (ca. 1870 69 MP, Polona F.20321-AFF.III-54)',
		description_en=(
			'Mounted 69 MP four-panel albumen photograph album sheet titled "Jérusalem", presenting four views of '
			'Jerusalem landmarks and surrounding hills, ca. 1870; National Library of Poland.'
		),
		categories=(
			'Jerusalem in the 1870s',
			'Jerusalem in the 19th century',
			'19th-century photographs of Palestine',
		),
		author_override='Anonymous (19th-century photographer)',
		date_override='ca. 1870',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=9,
		stem='Robert Halm - Bohemian Switzerland resort pavilion in the Elbe Sandstone Mountains (1877 27 MP cabinet print, Polona F.25086-G)',
		description_en=(
			'Mounted 27 MP 1877 albumen photograph by photographer Robert Halm (1828–1910) depicting a multi-story '
			'wooden resort hotel pavilion in Bohemian Switzerland (Böhmische Schweiz); verso inspected clean; '
			'National Library of Poland.'
		),
		categories=('České Švýcarsko',),
		author_override='Robert Halm (1828–1910)',
		date_override='1877',
	),
	CuratedBatch61Item(
		seq=10,
		stem='W. and D. Downey London - Studio portrait of Sarah Bernhardt with parasol (London ca. 1880 cabinet photograph, Polona F.30240-AFF.III-63)',
		description_en=(
			'Mounted studio cabinet portrait photograph of French stage actress Sarah Bernhardt (1844–1923) holding '
			'a lace parasol, photographed by W. & D. Downey (William Downey, 1829–1915, and Daniel Downey, '
			'1831–1881), 57 & 61 Ebury Street, Eaton Square, London, ca. 1880; studio imprint verified on verso; '
			'National Library of Poland.'
		),
		categories=('W. & D. Downey', 'Sarah Bernhardt'),
		author_override='W. & D. Downey (William Downey 1829–1915; Daniel Downey 1831–1881)',
		date_override='ca. 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=11,
		stem='Bernese Oberland - Trummelbach Falls upper cascade in Lauterbrunnen (ca. 1880 25 MP albumen cabinet print, Polona F.1876-G)',
		description_en=(
			'Mounted 25 MP albumen cabinet photograph captioned "Berner Oberland / No. 17. Trümmelbach, oberer Fall", '
			'depicting the upper glacial gorge cascade of Trümmelbach Falls near Lauterbrunnen, Switzerland, ca. 1880; '
			'verso inspected clean; National Library of Poland.'
		),
		categories=(
			'Trümmelbachfälle',
			'Lauterbrunnen',
			'Waterfalls in Switzerland',
			'19th-century photographs of Switzerland',
		),
		author_override='Anonymous (19th-century Swiss photographer)',
		date_override='ca. 1880',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=13,
		stem='Robert Halm - Bohemian Switzerland sandstone gorge panorama (1883 27 MP cabinet print, Polona F.25092-G)',
		description_en=(
			'Mounted 27 MP 1883 landscape albumen photograph by photographer Robert Halm (1828–1910) depicting '
			'forested sandstone cliffs and rock formations in Bohemian Switzerland (Böhmische Schweiz); studio label '
			'verified on verso; National Library of Poland.'
		),
		categories=('České Švýcarsko',),
		author_override='Robert Halm (1828–1910)',
		date_override='1883',
	),
	CuratedBatch61Item(
		seq=14,
		stem='Felix Bonfils - General view of the Acropolis of Athens (pre-1885 69 MP albumen print, Polona F.20387-AFF.III-54)',
		description_en=(
			'Large-format 69 MP albumen print photograph by French photographer Félix Bonfils (1831–1885) showing a '
			'general panoramic view of the Acropolis of Athens with the Parthenon, Erechtheion, Propylaea, and '
			'surrounding slopes, before 1885; National Library of Poland.'
		),
		categories=(
			'Félix Bonfils',
			'Acropolis of Athens',
			'Athens in the 19th century',
			'19th-century photographs of Greece',
		),
		author_override='Félix Bonfils (1831–1885)',
		date_override='before 1885',
	),
	CuratedBatch61Item(
		seq=16,
		stem='Elliott and Fry London - Portrait of Joseph Lister 1st Baron Lister (London ca. 1895 37 MP cabinet photograph, Polona F.72817-G)',
		description_en=(
			'Crisp 37 MP ca. 1895 studio cabinet photograph of British surgeon and pioneer of antiseptic surgery '
			'Joseph Lister, 1st Baron Lister (1827–1912), by Elliott & Fry, 55 Baker Street, London; studio imprint '
			'verified on verso; National Library of Poland.'
		),
		categories=('Elliott & Fry', 'Joseph Lister, 1st Baron Lister'),
		author_override='Elliott & Fry (55 Baker Street, London)',
		date_override='ca. 1895',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=18,
		stem='Krakow Uprising 1846 - Austro-Russian occupation proclamation signed by Generals Collin and Paniutin (Krakow March 1846 broadside, Polona DZS IA 2d Cim.)',
		description_en=(
			'Printed 1846 Polish broadside proclamation ("Ogłoszenie") issued in Kraków after the suppression of the '
			'1846 Kraków Uprising, announcing the joint entry of Imperial Russian and Imperial Austrian troops into '
			'the Free City of Kraków and signed by General Ludwig Collin and General Fyodor Paniutin; National '
			'Library of Poland.'
		),
		categories=('Kraków Uprising', '1846 in Poland'),
		author_override='Austro-Russian Military Command in Kraków (Generals Collin and Paniutin)',
		date_override='1846',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=19,
		stem='Lviv 1860 bilingual German-Polish Grosses Gartenfest mit Ball shooting range festival poster (Lviv 22 May 1860 165 MP poster, Polona 224653 IV 156)',
		description_en=(
			'Monumental 165 MP bilingual German and Polish poster advertising a grand garden festival and ball '
			'("Großes Gartenfest mit Ball / Festyn ogrodowy oraz Bal") on 22 May 1860 at the Lviv Shooting Range '
			'(Strzelnica) with regimental band music conducted by K. Leibold; National Library of Poland.'
		),
		categories=('1860 posters', '19th-century posters', 'Lviv in the 1860s', 'Lviv in the 19th century'),
		author_override='Anonymous (1860 Lviv printer)',
		date_override='1860-05-22',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=20,
		stem='Lviv 1860 bilingual German-Polish Redouten-Anzeige eighth masquerade ball poster (Lviv 15 February 1860 78 MP poster, Polona 224653 IV 166)',
		description_en=(
			'Monumental 78 MP bilingual German and Polish masquerade ball poster ("Redouten-Anzeige / Uwiadomienie o '
			'reducie — Der achte Masken-Ball / Ósmy Bal maskowy") held on 15 February 1860 in the Lviv Redoubt Hall '
			'(Sala Redutowa); National Library of Poland.'
		),
		categories=('1860 posters', '19th-century posters', 'Lviv in the 1860s', 'Lviv in the 19th century'),
		author_override='Anonymous (1860 Lviv printer)',
		date_override='1860-02-15',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=21,
		stem='January Uprising 1864 - Warsaw City Commander underground proclamation Bracia (Warsaw 5 January 1864 broadside, Polona DZS IA 4f Cim.)',
		description_en=(
			'Clandestine Polish National Government broadside issued by the Warsaw City Commander ("Naczelnik Miasta '
			'Warszawy. Bracia!") on 5 January 1864 during the January Uprising, urging citizens to refuse coerced '
			'loyalist addresses to the Russian Tsar; National Library of Poland.'
		),
		categories=('January Uprising', '1864 in Poland'),
		author_override='Warsaw City Commander (Polish National Government, January Uprising)',
		date_override='1864-01-05',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=22,
		stem='Cyrk T. Sidolego pod Zamkiem - illustrated bilingual Polish-German circus poster (Krakow 1878 146 MP poster, Polona 224652 V 26)',
		description_en=(
			'Monumental 146 MP illustrated bilingual Polish and German circus poster for Theodor Sidoli\'s Circus '
			'("Cyrk T. Sidolego pod Zamkiem / Circus Th. Sidoli am Castell-Platz") in Kraków, 1878, featuring '
			'woodcut equestrian and acrobatic vignettes; National Library of Poland.'
		),
		categories=('Circus posters', '1878 posters', 'Posters of Kraków', 'Posters of Poland'),
		author_override='Anonymous (1878 Kraków printer for Circus Th. Sidoli)',
		date_override='1878',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=23,
		stem='Cyrk T. Sidolego pod Zamkiem - John Holtum human cannonball illustrated bilingual circus poster (Krakow 1878 139 MP poster, Polona 224652 V 22)',
		description_en=(
			'Monumental 139 MP illustrated bilingual Polish and German circus poster advertising the farewell guest '
			'appearance of renowned Danish strongman and "human cannonball" catcher John Holtum ("atlety p. Holtum, '
			'homme canon") at Theodor Sidoli\'s Circus near Wawel Castle in Kraków, 1878; National Library of Poland.'
		),
		categories=('Circus posters', '1878 posters', 'Posters of Kraków', 'Posters of Poland'),
		author_override='Anonymous (1878 Kraków printer for Circus Th. Sidoli)',
		date_override='1878',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=25,
		stem='Alfred Mlocki 1804-1882 - Lviv obituary broadside (Lviv 27 March 1882 39 MP poster, Polona 224648 V M 82)',
		description_en=(
			'Large-format 39 MP decorative black-bordered funeral announcement broadside issued in Lviv on 27 March '
			'1882 for Polish writer, memoirist, and November Uprising veteran Alfred Młocki (1804–1882); National '
			'Library of Poland.'
		),
		categories=('Alfred Młocki', 'Lviv in the 19th century', '19th-century posters'),
		author_override='Anonymous (1882 Lviv printer)',
		date_override='1882-03-27',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=27,
		stem='Czestochowa 1887 theatre playbill - Kolej Zelazna Lublin Dramatic Society (Czestochowa M. Stochelski 1887 poster, Polona DZS XIXA 7)',
		description_en=(
			'1887 Polish theatre playbill printed by M. Stochelski in Częstochowa announcing a benefit performance '
			'of "Kolej Żelazna" by the Lublin Society of Dramatic Artists under Maurycy Kisielnicki for actress '
			'Józefa Piotrowska; National Library of Poland.'
		),
		categories=('1887 posters', 'Theatre posters of Poland', 'Częstochowa', 'Posters of Poland'),
		author_override='M. Stochelski printing house (Częstochowa)',
		date_override='1887',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=28,
		stem='Przyjaciel Ludu Year 3 No. 8 - 20 August 1836 Strasbourg Cathedral cover (Leszno Ernest Gunther 1836, Polona 443 III czasop.)',
		description_en=(
			'Front page of the pioneering Polish illustrated weekly "Przyjaciel Ludu" (Leszno: Ernest Günther), '
			'Year 3, Vol. 1, No. 8 (20 August 1836), featuring an architectural woodcut illustration of Strasbourg '
			'Cathedral; National Library of Poland.'
		),
		categories=('Przyjaciel Ludu', 'Cathédrale Notre-Dame de Strasbourg'),
		author_override='Przyjaciel Ludu (Leszno: Ernest Günther)',
		date_override='1836-08-20',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=29,
		stem='Przyjaciel Ludu Year 14 No. 49 - 4 December 1847 Lidzbark Warminski Castle cover (Leszno Ernest Gunther 1847, Polona 443 III czasop.)',
		description_en=(
			'Front page of the Polish illustrated weekly "Przyjaciel Ludu" (Leszno: Ernest Günther), Year 14, Vol. 2, '
			'No. 49 (4 December 1847), featuring an architectural woodcut of the Warmian Bishops\' Castle in Lidzbark '
			'Warmiński; National Library of Poland.'
		),
		categories=('Przyjaciel Ludu', 'Lidzbark Warmiński'),
		author_override='Przyjaciel Ludu (Leszno: Ernest Günther)',
		date_override='1847-12-04',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=30,
		stem='Klosy Vol. 7 No. 179 - 3 December 1868 illustrated weekly front page (Warsaw S. Lewental 1868, Polona P.35004 A)',
		description_en=(
			'Illustrated front page of the Warsaw weekly magazine "Kłosy" (Salomon Lewental), Vol. 7, No. 179 '
			'(3 December 1868), with decorative woodcut masthead and architectural vignette; National Library of Poland.'
		),
		categories=('Kłosy (magazine)',),
		author_override='Kłosy (Warsaw: Salomon Lewental)',
		date_override='1868-12-03',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=31,
		stem='Wedrowiec Series 2 Vol. 3 No. 58 - 9 February 1871 illustrated weekly front page (Warsaw Jozef Unger 1871, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of the Warsaw geographical and literary weekly "Wędrowiec" (Józef Unger), '
			'Series 2, Vol. 3, No. 58 (9 February 1871), featuring the classic engraved masthead and natural history '
			'illustration "Życie podziemne"; National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)',),
		author_override='Wędrowiec (Warsaw: Józef Unger)',
		date_override='1871-02-09',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=33,
		stem='Wedrowiec Year 22 No. 4 - 24 January 1884 Henri Martin portrait front page (Warsaw 1884, Polona P.35011 A)',
		description_en=(
			'Illustrated front page of the Warsaw literary and artistic weekly "Wędrowiec", Year 22, No. 4 '
			'(24 January 1884), featuring an engraved obituary portrait of French historian Henri Martin (1810–1883); '
			'National Library of Poland.'
		),
		categories=('Wędrowiec (magazine)', 'Henri Martin (historian)'),
		author_override='Wędrowiec (Warsaw)',
		date_override='1884-01-24',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=34,
		stem='Kurjer Warszawski Year 68 No. 164 - 15 June 1888 morning edition with Dewajtis (Warsaw 1888, Polona 508 III czasop.)',
		description_en=(
			'Front page of the Polish daily newspaper "Kurjer Warszawski" (Year 68, No. 164, morning edition, '
			'15 June 1888), including a serialized installment of Maria Rodziewiczówna\'s novel "Dewajtis" in the '
			'lower feuilleton; National Library of Poland.'
		),
		categories=('Kurjer Warszawski',),
		author_override='Kurjer Warszawski (Warsaw)',
		date_override='1888-06-15',
		allow_anonymous_override=True,
	),
	CuratedBatch61Item(
		seq=35,
		stem='Kurjer Warszawski Year 68 No. 163 - 14 June 1888 morning edition with Dewajtis (Warsaw 1888, Polona 508 III czasop.)',
		description_en=(
			'Front page of the Polish daily newspaper "Kurjer Warszawski" (Year 68, No. 163, morning edition, '
			'14 June 1888), including a serialized installment of Maria Rodziewiczówna\'s novel "Dewajtis" in the '
			'lower feuilleton; National Library of Poland.'
		),
		categories=('Kurjer Warszawski',),
		author_override='Kurjer Warszawski (Warsaw)',
		date_override='1888-06-14',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 61 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 61 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 61 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH61_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH61_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH61_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH61_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 61,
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
			f'UPLOADED [{order:02d}/{len(BATCH61_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 61,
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
		print(f'BATCH 61 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
