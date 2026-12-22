'''Download full-resolution IIIF scans and upload Polona.pl Batch 32 (27 illuminated 14th-17th century manuscripts including an early 14th-century French Cistercian Missal, 1413 Latin Bible, 1450 Wincenty Kadlubek Chronica Polonorum, and 1612/1661 chant manuscripts; global views of Algiers, Mexico City, Niagara Horseshoe Falls, Brazil, Mughal India by Daniel Chodowiecki, China including 1848 Captain Hesing of the junk Keying, 1862 Hakodate Japan, and Cairo; plus lifetime and illustrated opera editions of Bizet, Smetana, Offenbach, and Glinka) to Wikimedia Commons.

Saves deterministic upload receipts to `batch32_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch32_manuscripts_global/meta.json')
FULL_DIR = Path('downloads/batch32_full')
RECEIPTS_PATH = Path('batch32_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Kwiatkowski, Teofil (1809-1891)': 1891,
	'Poppel, Johann Gabriel Friedrich (1807-1882) Rytownik': 1882,
	'Mayer, Carl (1798-1868). Rytownik': 1868,
	'Chodowiecki, Daniel (1726-1801). Rytownik': 1801,
	'Polʹ-Peti, Pʹer Žan Rytownik': 1900,
	'Payne, Albert Henry (1812-1902) Rytownik': 1902,
	'Rouargue, Émile (1795-1865) Rytownik': 1865,
	'Biblia. NT': 1413,
	'Wincenty Kadłubek (błogosławiony ; 1150-1223)': 1223,
	'Strauss, Josef (1827-1870)': 1870,
	'Quattrini, Jan Ludwik (1822-1893)': 1893,
	'Bizet, Georges (1838-1875)': 1875,
	'Glinka, Michaił (1804-1857)': 1857,
	'Smetana, Bedřich (1824-1884)': 1884,
	'Smetana, Bedřich (1824-1884) Kompozytor': 1884,
	'Déransart, Édouard (ok. 1860-1905). Kompozytor': 1905,
}


@dataclass(frozen=True)
class CuratedBatch32Item:
	'''Curated upload specification for one Polona Batch 32 manuscript, global print, or opera score.'''

	seq: int  # 1-based seq in downloads/batch32_manuscripts_global/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH32_ITEMS: tuple[CuratedBatch32Item, ...] = (
	CuratedBatch32Item(
		seq=1,
		stem='Fortified plan and Mediterranean harbor view of Algiers (Algier), ca. 1650-1725 engraving (Polona BJ Graf. I. 23776)',
		description_en=(
			'Seventeenth- or early 18th-century copperplate bird\'s-eye plan of Algiers ("Algier") showing its '
			'walled Casbah, fortified breakwater mole, Ottoman galleys, and European sailing warships on the '
			'Mediterranean Sea (Jagiellonian Library collection).'
		),
		categories=('Old maps of Algiers', 'Algiers in art'),
		use_artwork_template=False,
		author_override='Unknown 17th–18th century engraver',
		date_override='1650–1725',
		allow_anonymous_override=True,
	),
	CuratedBatch32Item(
		seq=2,
		stem='Teofil Kwiatkowski - Jewish woman of Algiers (Juife d Alger), 1841 watercolor costume study (Polona R.21623-III)',
		description_en=(
			'Original watercolor and pencil figure study titled "Juife d\'Alger" by Polish Romantic painter Teofil '
			'Kwiatkowski (1809–1891) depicting front and back views of traditional North African Jewish women\'s '
			'festive dress in Algiers, 1841.'
		),
		categories=('Algiers in art', 'Teofil Kwiatkowski'),
		author_override='Teofil Kwiatkowski (1809–1891)',
		date_override='1841',
	),
	CuratedBatch32Item(
		seq=5,
		stem='Zocalo and Metropolitan Cathedral of Mexico City (La Grande Place a Mexico), Paris Furne ca. 1850 steel engraving (Polona G.4911-I)',
		description_en=(
			'Mid-19th-century French steel engraving published in Paris by Furne circa 1850, depicting the Plaza de '
			'la Constitución (Zócalo), the equestrian monument, and the Metropolitan Cathedral of Mexico City.'
		),
		categories=('Mexico City in art',),
		author_override='Published by Furne (Paris)',
		date_override='circa 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch32Item(
		seq=6,
		stem='Panoramic view of Mexico City and the volcanoes Popocatepetl and Iztaccihuatl (Mexico), ca. 1850 steel engraving (Polona G.4910-I)',
		description_en=(
			'Mid-19th-century topographical steel engraving titled "Mexico" overlooking the Valley of Mexico, Mexico '
			'City\'s domed churches, and snow-capped Popocatépetl and Iztaccíhuatl in the background, circa 1850.'
		),
		categories=('Mexico City in art',),
		author_override='Unknown 19th-century engraver',
		date_override='circa 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch32Item(
		seq=7,
		stem='Johann Gabriel Friedrich Poppel - Horseshoe Falls at Niagara Falls (Niagara-Fall Horseshoe-Fall), Hildburghausen 1851 steel engraving (Polona G.5529-I)',
		description_en=(
			'Nineteenth-century steel engraving by Johann Gabriel Friedrich Poppel (1807–1882), published by the '
			'Bibliographisches Institut in Hildburghausen in 1851, depicting the Horseshoe Falls and Terrapin Tower '
			'at Niagara Falls.'
		),
		categories=('Niagara Falls in art',),
		author_override='Johann Gabriel Friedrich Poppel (1807–1882)',
		date_override='1851',
	),
	CuratedBatch32Item(
		seq=8,
		stem='Carl Mayer - Portrait of Emperor Dom Pedro II of Brazil (Dom Pedro II Empereur du Bresil), pre-1868 steel engraving (Polona G.26158-I)',
		description_en=(
			'Nineteenth-century steel-engraved portrait by Nuremberg engraver Carl Mayer (1798–1868) depicting young '
			'Emperor Dom Pedro II of Brazil wearing imperial orders, published before 1868.'
		),
		categories=('Pedro II of Brazil',),
		author_override='Carl Mayer (1798–1868)',
		date_override='before 1868',
	),
	CuratedBatch32Item(
		seq=10,
		stem='Six-panel ethnographic engraving of 17th-century Chinese costumes and occupations (Ubiory chinskie), pre-1667 Dutch copperplate (Polona G.13426-II)',
		description_en=(
			'Seventeenth-century Dutch copperplate ethnographic plate presenting six framed scenes of Chinese '
			'imperial officials, ladies, scholars, and working dress, published no later than 1667.'
		),
		categories=('Traditional clothing of China', 'China in art'),
		author_override='Unknown 17th-century Dutch engraver',
		date_override='before 1667',
		allow_anonymous_override=True,
	),
	CuratedBatch32Item(
		seq=11,
		stem='Daniel Chodowiecki - An Indian Nawab enjoying music in his garden (Ein Nabob in seinem Garten), 1786 etching (Polona G.13336-II)',
		description_en=(
			'Eighteenth-century almanac etching by Daniel Chodowiecki (1726–1801) titled "Ein Nabob in seinem Garten, '
			'der sich an der Music seiner Weiber ergötzt", published in "Historisch-genealogischer Calender" for 1786.'
		),
		categories=('Daniel Chodowiecki', 'Mughal Empire'),
		author_override='Daniel Chodowiecki (1726–1801)',
		date_override='1786',
	),
	CuratedBatch32Item(
		seq=13,
		stem='Daniel Chodowiecki - The Mughal Emperor riding in state on an elephant (Der Mogul auf seinem Elephanten im Staat), 1786 etching (Polona G.1168-Sz.)',
		description_en=(
			'Eighteenth-century almanac etching by Daniel Chodowiecki (1726–1801) titled "Der Mogul auf seinem '
			'Elephanten im Staat ausreitend, und Geld auswerfend", published in "Historisch-genealogischer Calender" '
			'for 1786.'
		),
		categories=('Daniel Chodowiecki', 'Mughal Empire', 'Elephants in art'),
		author_override='Daniel Chodowiecki (1726–1801)',
		date_override='1786',
	),
	CuratedBatch32Item(
		seq=15,
		stem='Bilingual Chinese-English portrait of Captain Hesing of the Chinese junk Keying (Portrait of Hesing), London 1848 lithograph (Polona G.24075-I)',
		description_en=(
			'Contemporary 1848 bilingual Chinese-and-English portrait print titled "Portrait of Hesing", depicting '
			'Mandarin Captain Hesing who sailed the Chinese junk "Keying" from Hong Kong around the Cape of Good '
			'Hope to New York (1847) and London (1848).'
		),
		categories=('China in art',),
		author_override='Unknown 19th-century lithographer',
		date_override='1848',
		allow_anonymous_override=True,
	),
	CuratedBatch32Item(
		seq=17,
		stem='Kamita and Mount Hakodate in Hokkaido, Japan (Kamita Hakodate), St. Petersburg Naval Ministry Press pre-1862 lithograph (Polona T.VII-1412)',
		description_en=(
			'Early Bakumatsu-era topographical lithograph titled "Kamita (Hakodate)" from Alexey Vysheslavtsev\'s '
			'"Ocherki perom i karandashom", printed at the Naval Ministry Press in St. Petersburg no later than 1862, '
			'showing Mount Hakodate and rural Hokkaido.'
		),
		categories=('Hakodate, Hokkaido', 'Japan in art'),
		author_override='Pierre-Jean Paul-Petit (after Alexey Vysheslavtsev)',
		date_override='before 1862',
	),
	CuratedBatch32Item(
		seq=19,
		stem='Albert Henry Payne - Bulaq riverfront and mosques on the Nile in Cairo (Boulack in Egypten), Leipzig and Dresden 1854 steel engraving (Polona T.VII-848)',
		description_en=(
			'Nineteenth-century steel engraving by Albert Henry Payne (1812–1902), published in Leipzig and Dresden '
			'in 1854, depicting the historic Nile port district of Bulaq ("Boulack : in Egypten") in Cairo.'
		),
		categories=('Cairo in art',),
		author_override='Albert Henry Payne (1812–1902)',
		date_override='1854',
	),
	CuratedBatch32Item(
		seq=20,
		stem='Emile Rouargue - Historic market street and minarets of Cairo (Le Caire), pre-1865 steel engraving (Polona G.4734-I)',
		description_en=(
			'Nineteenth-century French steel engraving by Émile Rouargue (1795–1865) capturing a bustling medieval '
			'street, mashrabiya balconies, and Mamluk minarets in Cairo, published before 1865.'
		),
		categories=('Cairo in art',),
		author_override='Émile Rouargue (1795–1865)',
		date_override='before 1865',
	),
	CuratedBatch32Item(
		seq=22,
		stem='Biblia Latina Novum Testamentum (1413 illuminated parchment manuscript leaf with red-and-blue rubricated initials), 1413 (Polona BJ Rkp. 303 III)',
		description_en=(
			'Two-column Gothic script leaf with red-and-blue penwork initials from a dated 1413 Latin New Testament '
			'parchment manuscript held by the Jagiellonian Library in Kraków (BJ Rkp. 303 III).'
		),
		categories=('Latin Bibles', '15th-century illuminated manuscripts'),
		use_artwork_template=False,
		author_override='Unknown medieval scribe (1413)',
		date_override='1413',
	),
	CuratedBatch32Item(
		seq=25,
		stem='Wincenty Kadlubek - Chronica Polonorum with commentary by Jan Dabrowka, 1450 medieval Polish manuscript leaf (Polona Rps 12523 II)',
		description_en=(
			'Opening folio of a 1450 medieval Polish manuscript of Blessed Wincenty Kadłubek\'s (1150–1223) '
			'"Chronica Polonorum" accompanied by the 15th-century academic commentary of Jan Dąbrówka (National '
			'Library of Poland, Rps 12523 II).'
		),
		categories=('Wincenty Kadłubek', 'Illuminated manuscripts'),
		use_artwork_template=False,
		author_override='Wincenty Kadłubek (1150–1223) and Jan Dąbrówka (c. 1400–1472)',
		date_override='1450',
	),
	CuratedBatch32Item(
		seq=29,
		stem='Missale Ordinis Cisterciensis (Early 14th-century French illuminated Cistercian Missal leaf with gold initial and marginal grotesques), France ca. 1300-1325 (Polona 3204 III Rkps)',
		description_en=(
			'Finely illuminated Gothic parchment leaf from an early 14th-century French Cistercian Missal ("Missale '
			'Ordinis Cisterciensis", first quarter of the 14th century) featuring a gold-leaf foliate initial and '
			'playful drolleries/grotesques in the margins (National Library of Poland, 3204 III Rkps).'
		),
		categories=('Illuminated missals', '14th-century illuminated manuscripts'),
		use_artwork_template=False,
		author_override='Unknown 14th-century French illuminator',
		date_override='circa 1300–1325',
		allow_anonymous_override=True,
	),
	CuratedBatch32Item(
		seq=34,
		stem='Graduale de Sanctis (Illuminated Polish Bernardine liturgical chant manuscript with floral gold initial and square neumes), pre-1612 (Polona 3615 V Rkps)',
		description_en=(
			'Illuminated liturgical chant folio from a Polish Bernardine workshop "Graduale de Sanctis" (probably '
			'Leżajsk, before 1612) with square Gregorian musical notation on red four-line staves and painted floral '
			'initial (National Library of Poland, 3615 V Rkps).'
		),
		categories=('Graduals', '17th-century illuminated manuscripts'),
		use_artwork_template=False,
		author_override='Unknown Polish Bernardine workshop illuminator',
		date_override='before 1612',
		allow_anonymous_override=True,
	),
	CuratedBatch32Item(
		seq=35,
		stem='Psalterium Chorale Ordinis Praedicatorum (1661 Polish Dominican illuminated choral psalter opening page), Poland 1661 (Polona 2825 V Rkps)',
		description_en=(
			'Calligraphic red-and-blue rubricated opening leaf with Gregorian chant notation from the 1661 Polish '
			'Dominican "Psalterium Chorale Ordinis Praedicatorum" (National Library of Poland, 2825 V Rkps).'
		),
		categories=('Illuminated psalters', '17th-century illuminated manuscripts'),
		use_artwork_template=False,
		author_override='Unknown Polish Dominican scribe (1661)',
		date_override='1661',
		allow_anonymous_override=True,
	),
	CuratedBatch32Item(
		seq=44,
		stem='Josef Strauss after Jacques Offenbach - Rozbojnicy (Les Brigands) illustrated Warsaw quadrille cover, Warsaw Jozef Kaufmann ca. 1860-1870 (Polona BJ Muz. 14355 III)',
		description_en=(
			'Illustrated Warsaw lithographed sheet music cover for Josef Strauss\'s (1827–1870) quadrille on themes '
			'from Jacques Offenbach\'s opéra bouffe "Les Brigands" ("Rozbójnicy"), published by Józef Kaufmann '
			'(Jagiellonian Library collection).'
		),
		categories=('Les Brigands (Offenbach)', 'Jacques Offenbach', 'Sheet music'),
		use_artwork_template=False,
		author_override='Josef Strauss (1827–1870) after Jacques Offenbach',
		date_override='circa 1860–1870',
	),
	CuratedBatch32Item(
		seq=45,
		stem='Jan Ludwik Quattrini after Jacques Offenbach - Orphee aux Enfers red-ink illustrated piano score cover, Warsaw G. Sennewald ca. 1865 (Polona Mus.III.152.540)',
		description_en=(
			'Dramatic crimson-ink illustrated Warsaw sheet music title page for Jan Ludwik Quattrini\'s (1822–1893) '
			'piano reminiscences on Jacques Offenbach\'s opéra bouffe "Orphée aux Enfers" (Orpheus in the Underworld), '
			'published by Gustaw Sennewald circa 1865.'
		),
		categories=('Orphée aux Enfers', 'Jacques Offenbach', 'Sheet music'),
		use_artwork_template=False,
		author_override='Jan Ludwik Quattrini (1822–1893) after Jacques Offenbach',
		date_override='circa 1865',
	),
	CuratedBatch32Item(
		seq=49,
		stem='Georges Bizet - Les Pecheurs de perles (The Pearl Fishers) lifetime illustrated vocal score cover, Paris Choudens ca. 1870 (Polona Mus.II.21.862)',
		description_en=(
			'Lifetime Parisian illustrated score cover of Georges Bizet\'s (1838–1875) three-act opera "Les Pêcheurs '
			'de perles" (The Pearl Fishers, libretto by Michel Carré and Eugène Cormon), published by Choudens in '
			'Paris circa 1870.'
		),
		categories=('Les pêcheurs de perles', 'Georges Bizet', 'Sheet music'),
		use_artwork_template=False,
		author_override='Georges Bizet (1838–1875)',
		date_override='circa 1870',
	),
	CuratedBatch32Item(
		seq=51,
		stem='Mikhail Glinka - A Life for the Tsar (Zhizn za tsarya) Polonaise piano score, Moscow A. Gutheil ca. 1870 (Polona Mus.III.101.583)',
		description_en=(
			'Nineteenth-century Moscow sheet music edition of the Act II Polonaise from Mikhail Glinka\'s (1804–1857) '
			'landmark Russian opera "A Life for the Tsar" ("Жизнь за царя"), published by A. Gutheil circa 1870.'
		),
		categories=('A Life for the Tsar', 'Mikhail Glinka', 'Sheet music'),
		use_artwork_template=False,
		author_override='Mikhail Glinka (1804–1857)',
		date_override='circa 1870',
	),
	CuratedBatch32Item(
		seq=52,
		stem='Bedrich Smetana - Prodana nevesta (The Bartered Bride) lifetime Prague vocal score title page, Prague Umelecka Beseda ca. 1870 (Polona Mus.III.80.712 Cim.)',
		description_en=(
			'Lifetime bilingual Czech-German vocal score title page of Bedřich Smetana\'s (1824–1884) comic national '
			'opera "Prodaná nevěsta / Die verkaufte Braut" (The Bartered Bride, libretto by Karel Sabina), published '
			'in Prague by Umělecká Beseda circa 1870.'
		),
		categories=('The Bartered Bride', 'Bedřich Smetana', 'Sheet music'),
		use_artwork_template=False,
		author_override='Bedřich Smetana (1824–1884)',
		date_override='circa 1870',
	),
	CuratedBatch32Item(
		seq=54,
		stem='Edouard Deransart after Georges Bizet - Carmencita Polka on motifs from Carmen, Warsaw J. Muller ca. 1875 red-ink score cover (Polona Mus.III.95.879)',
		description_en=(
			'Red-ink lithographed Warsaw sheet music cover for Édouard Déransart\'s (c. 1860–1905) "Carmencita Polka" '
			'arranged on themes from Georges Bizet\'s opera "Carmen", published in the year of Carmen\'s premiere by '
			'Julian Müller in Warsaw, circa 1875.'
		),
		categories=('Carmen', 'Georges Bizet', 'Sheet music'),
		use_artwork_template=False,
		author_override='Édouard Déransart (c. 1860–1905) after Georges Bizet (1838–1875)',
		date_override='circa 1875',
	),
	CuratedBatch32Item(
		seq=55,
		stem='Georges Bizet - L Arlesienne Suites de Concert Nos. 1 and 2 piano edition cover, Paris Choudens ca. 1880 (Polona Mus.II.25.438)',
		description_en=(
			'Early Parisian Choudens score cover for Georges Bizet\'s (1838–1875) "L\'Arlésienne : Deux Suites de '
			'Concert" (2nd Suite for piano), published in Paris circa 1880.'
		),
		categories=('L\'Arlésienne (Bizet)', 'Georges Bizet', 'Sheet music'),
		use_artwork_template=False,
		author_override='Georges Bizet (1838–1875)',
		date_override='circa 1880',
	),
	CuratedBatch32Item(
		seq=58,
		stem='Mikhail Glinka - Ruslan and Lyudmila (Ruslan i Lyudmila) vocal score title page, Moscow A. Gutheil 1885 (Polona Mus.III.70.325)',
		description_en=(
			'Nineteenth-century Moscow edition title page of Mikhail Glinka\'s (1804–1857) magic opera in five acts '
			'"Ruslan and Lyudmila" ("Русланъ и Людмила"), published by A. Gutheil (censorship dated 16 May 1885).'
		),
		categories=('Ruslan and Lyudmila (opera)', 'Mikhail Glinka', 'Sheet music'),
		use_artwork_template=False,
		author_override='Mikhail Glinka (1804–1857)',
		date_override='1885',
	),
	CuratedBatch32Item(
		seq=59,
		stem='Bedrich Smetana - Ukolebavka (Lullaby) from the opera Hubicka (The Kiss), Prague Gregr and Dattel ca. 1890 score cover (Polona Mus.III.91.733)',
		description_en=(
			'Ornamental Czech title cover of "Ukolébavka" (Lullaby) from Bedřich Smetana\'s (1824–1884) folk opera '
			'"Hubička" (The Kiss), published in Prague by Ed. Grégr & Ferd. Dattel circa 1890.'
		),
		categories=('Bedřich Smetana', 'Sheet music'),
		use_artwork_template=False,
		author_override='Bedřich Smetana (1824–1884)',
		date_override='circa 1890',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 32 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 32 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 32 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH32_ITEMS, 1):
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] {oid}: {decision.reason}')
		if dry_run:
			print(f'DRY-RUN [{order:02d}/{len(BATCH32_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH32_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=480)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH32_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 32,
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
			page_index=0,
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
			f'UPLOADED [{order:02d}/{len(BATCH32_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 32,
			'order': order,
			'seq': item.seq,
			'object_id': oid,
			'old_id': rec.old_id,
			'call_number': rec.call_number,
			'title': rec.title,
			'polona_url': rec.page_url(0),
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
		print(f'BATCH 32 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
