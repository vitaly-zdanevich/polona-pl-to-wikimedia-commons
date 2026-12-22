'''Download full-resolution IIIF scans and upload Polona.pl Batch 36 (25 classical architecture treatises, Great Pyramid of Giza interior aquatints, Alhambra engravings, 1562-1805 European and Central American historic maps, and 1556-1841 Polish-Lithuanian botany/zoology works and floral watercolors: including 1556 Krakow Anton Schneeberger Catalogus medicamentorum, 1789 Pawel Czenpinski Zoologia, 1824 Jundzill Zoologia, 1710 d Aviler/Vignola Cours d Architecture, two 103 MP Thomas Milton after Luigi Mayer Great Pyramid aquatints, 1562 Venice Bertelli Germany/Central Europe map, 1667 Joan Blaeu Yucatan/Guatemala map, 1680 Johannes de Ram Hungary, 1700 Theodorus Danckerts Portugal, 1724 Jonas Nigrinus Teschen Silesia, and 1805 323 MP Artaria Hungary/Croatia/Transylvania map) to Wikimedia Commons.

Saves deterministic upload receipts to `batch36_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch36_arch_nat_maps/meta.json')
FULL_DIR = Path('downloads/batch36_full')
RECEIPTS_PATH = Path('batch36_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Aviler, Augustin-Charles d\' (1653-1701) ; Vignola, il (1507-1573)': 1701,
	'Aviler, Augustin-Charles d\' (1653-1701)Vignola, il (1507-1573)': 1701,
	'Milton, Thomas (ca 1743-1827)': 1827,
	'Wallis, Robert William Rytownik': 1878,
	'Goodall, Edward Rytownik': 1870,
	'Blaeu, Joan (1596-1673). Opracowanie Wydawca': 1673,
	'Ram, Johannes de (1648-1693)': 1693,
	'Danckerts, Theodor (1663-1727)': 1727,
	'Nigrinus, Jonas (?-1742)': 1742,
	'Schneeberger, Anton (1530-1581)': 1581,
	'Czenpiński, Paweł (1755-1793)': 1793,
	'Jundziłł, Bonifacy Stanisław (1761-1847)': 1847,
}


@dataclass(frozen=True)
class CuratedBatch36Item:
	'''Curated upload specification for one Polona Batch 36 architectural print, treatise, map, or natural history work.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH36_ITEMS: tuple[CuratedBatch36Item, ...] = (
	CuratedBatch36Item(
		seq=3,
		stem='Augustin-Charles d Aviler and Jacopo Barozzi da Vignola - Cours d Architecture qui comprend les Ordres de Vignole, Paris Jean Mariette 1710 title page (Polona BJ St. Dr. 905689 II-1)',
		description_en=(
			'Rubricated title page of Part 1 of French architect Augustin-Charles d\'Aviler\'s influential treatise '
			'"Cours d\'Architecture qui comprend les Ordres de Vignole" with commentary on Vignola and Michelangelo, '
			'published in Paris by Jean Mariette, 1710.'
		),
		categories=('Augustin-Charles d\'Aviler', 'Jacopo Barozzi da Vignola', '18th-century books about architecture'),
		author_override='Augustin-Charles d\'Aviler (1653–1701); Jacopo Barozzi da Vignola (1507–1573)',
		date_override='1710',
	),
	CuratedBatch36Item(
		seq=4,
		stem='Augustin-Charles d Aviler - Explication des Termes d Architecture (Suite du Cours d Architecture Vol. 2), Paris Jean Mariette 1710 title page (Polona BJ St. Dr. 905689 II-2)',
		description_en=(
			'Rubricated title page of Volume 2 ("Explication des Termes d\'Architecture") of Augustin-Charles '
			'd\'Aviler\'s "Cours d\'Architecture", an architectural dictionary with Latin etymologies and precepts, '
			'published in Paris by Jean Mariette, 1710.'
		),
		categories=('Augustin-Charles d\'Aviler', '18th-century books about architecture'),
		author_override='Augustin-Charles d\'Aviler (1653–1701)',
		date_override='1710',
	),
	CuratedBatch36Item(
		seq=7,
		stem='View of the Colosseum and Arch of Constantine in Rome (Widok Koloseum i Luku Konstantyna w Rzymie), pre-1780 original sepia wash drawing (Polona R.4525-WAF.38)',
		description_en=(
			'18th-century sepia ink and wash architectural drawing depicting the exterior arcades of the Colosseum '
			'and the Arch of Constantine in Rome, before 1780.'
		),
		categories=('Colosseum in art',),
		use_artwork_template=True,
		author_override='Anonymous draftsman (before 1780)',
		date_override='before 1780',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=11,
		stem='Arcus Constantini et Amphitheatri Flavii (Arch of Constantine and Colosseum ruins in Rome), pre-1800 engraving (Polona G.5429)',
		description_en=(
			'18th-century engraving depicting the Arch of Constantine and the ruins of the Flavian Amphitheatre '
			'(Colosseum) in Rome with cattle grazing in the foreground, before 1800.'
		),
		categories=('Colosseum in art',),
		use_artwork_template=True,
		author_override='Anonymous engraver (before 1800)',
		date_override='before 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=12,
		stem='Thomas Milton after Luigi Mayer - Chamber and Sarcophagus in the Great Pyramid of Giza, London R. Bowyer 1801 hand-colored aquatint (Polona G.35633-WAF.862)',
		description_en=(
			'Hand-colored Regency aquatint "Chamber and sarcophagus in the Great Pyramid of Gizah" depicting '
			'torch-bearing explorers inside the King\'s Chamber of the Great Pyramid of Giza, engraved by Thomas '
			'Milton (c. 1743–1827) after Luigi Mayer (1755–1803) for Robert Bowyer\'s Views in Egypt, London, 1801.'
		),
		categories=('Great Pyramid of Giza in art', 'Luigi Mayer', 'Thomas Milton'),
		use_artwork_template=True,
		author_override='Thomas Milton (c. 1743–1827) after Luigi Mayer (1755–1803)',
		date_override='1801',
	),
	CuratedBatch36Item(
		seq=13,
		stem='Thomas Milton after Luigi Mayer - Passage from the Second to the Third Gallery in the Great Pyramid of Giza, London R. Bowyer 1802 hand-colored aquatint (Polona G.35632-WAF.862)',
		description_en=(
			'Hand-colored Regency aquatint "Passage from the second to the third gallery in the Great Pyramid" '
			'showing explorers ascending the Grand Gallery of the Great Pyramid of Giza by torchlight, engraved by '
			'Thomas Milton (c. 1743–1827) after Luigi Mayer (1755–1803), published by R. Bowyer, London, 1802.'
		),
		categories=('Great Pyramid of Giza in art', 'Luigi Mayer', 'Thomas Milton'),
		use_artwork_template=True,
		author_override='Thomas Milton (c. 1743–1827) after Luigi Mayer (1755–1803)',
		date_override='1802',
	),
	CuratedBatch36Item(
		seq=14,
		stem='F. Shnelzer - Neoclassical Pyramid Tomb Design (Nagrobek w ksztalcie piramidy), ca. 1825 original drawing (Polona R.371-I)',
		description_en=(
			'Neoclassical architectural and sculptural pen drawing depicting a mourning figure leaning against an '
			'urn beside a monumental pyramid tomb ("Nagrobek w kształcie piramidy"), by F. Shnelzer, ca. 1825.'
		),
		categories=('Pyramids in art',),
		use_artwork_template=True,
		author_override='F. Shnelzer (active ca. 1825)',
		date_override='ca. 1825',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=15,
		stem='Robert Wallis after David Roberts - Hall of the Abencerages in the Alhambra, Granada, London 1834 steel engraving (Polona T.VII-917)',
		description_en=(
			'1834 British Romantic steel engraving "Hall of the Abencerages" depicting the Nasrid muqarnas dome '
			'and marble fountain inside the Alhambra palace in Granada, engraved by Robert Wallis (1794–1878) and '
			'published by Robert Jennings & Co., London, 28 October 1834.'
		),
		categories=('Sala de los Abencerrajes', 'Alhambra in art', 'Robert Wallis (engraver)'),
		use_artwork_template=True,
		author_override='Robert Wallis (1794–1878)',
		date_override='1834-10-28',
	),
	CuratedBatch36Item(
		seq=16,
		stem='Edward Goodall after David Roberts - The Alhambra from the Albaycin in Granada, London 1834 steel engraving (Polona T.VII-925)',
		description_en=(
			'1834 British Romantic steel engraving "The Alhambra from the Albaycin" overlooking the fortified '
			'Alhambra hilltop complex in Granada, engraved by Edward Goodall (1795–1870) and published by Robert '
			'Jennings & Co., London, 21 October 1834.'
		),
		categories=('Alhambra in art', 'Edward Goodall'),
		use_artwork_template=True,
		author_override='Edward Goodall (1795–1870)',
		date_override='1834-10-21',
	),
	CuratedBatch36Item(
		seq=17,
		stem='Moretti - Moonlit View of the Colosseum in Rome (Koloseum w Rzymie), ca. 1840 gouache and watercolor painting (Polona R.17626)',
		description_en=(
			'Romantic ca. 1840 nocturnal watercolor and gouache painting depicting the Roman Colosseum illuminated '
			'by a full moon with night watchmen in the foreground, signed Moretti.'
		),
		categories=('Colosseum in art',),
		use_artwork_template=True,
		author_override='Moretti (active ca. 1840)',
		date_override='ca. 1840',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=18,
		stem='Die Alhambra (Panoramic view of the Alhambra and Sierra Nevada in Granada), Hildburghausen Bibliographisches Institut ca. 1850 steel engraving (Polona G.5526-I)',
		description_en=(
			'Mid-19th-century German panoramic steel engraving "Die Alhambra" depicting the Alhambra fortress and '
			'surrounding hills of Granada, published by the Bibliographisches Institut in Hildburghausen, ca. 1850.'
		),
		categories=('Alhambra in art',),
		author_override='Bibliographisches Institut (Hildburghausen)',
		date_override='ca. 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=19,
		stem='Ferdinando Bertelli - Germaniae omniumque eius provinciarum (16th-century Venetian Lafreri-school map of Germany, Austria, Bohemia, Hungary and Poland), Venice 1562 map (Polona ZZK 26 906)',
		description_en=(
			'Rare 16th-century Venetian Lafreri-school copperplate map "Germaniae Omniumque eius prouinciarum, '
			'atque Austriae, Boemiae, Vngariae, Carinthiae, Coruatiae, Poloniae... nova et exacta descriptio", '
			'published by Ferdinando Bertelli in Venice, 1562.'
		),
		categories=('Old maps of Germany', 'Old maps of Austria', 'Old maps of Hungary'),
		author_override='Ferdinando Bertelli (publisher, active 1560s)',
		date_override='1562',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=22,
		stem='Joan Blaeu - Yucatan Conventus Iuridici Hispaniae Novae et Guatemala (Hand-colored 17th-century map of Yucatan, Guatemala and Central America), Amsterdam ca. 1667 map (Polona ZZK 27 648)',
		description_en=(
			'Hand-colored 17th-century Dutch map "Yvcatan Conventus Iuridici Hispaniae Nova Pars Occidentalis, '
			'et Gvatimala conventvs ivridicvs" depicting the Yucatán Peninsula, Belize, Guatemala, Honduras, and '
			'El Salvador with compass roses and galleons, published by Joan Blaeu in Amsterdam, ca. 1667.'
		),
		categories=('Old maps of Yucatán', 'Old maps of Central America', 'Joan Blaeu'),
		author_override='Joan Blaeu (1596–1673)',
		date_override='ca. 1667',
	),
	CuratedBatch36Item(
		seq=23,
		stem='Johannes de Ram - Regnum Hungariae in omnes suos comitatus (17th-century Dutch map of the Kingdom of Hungary with battle cartouche), Amsterdam 1680 map (Polona ZZK 1 083)',
		description_en=(
			'Detailed 1680 copperplate map "Regnum Hungariae in omnes suos comitatus" covering the Kingdom of '
			'Hungary, Transylvania, and the Danube basin with an allegorical Habsburg-Ottoman cavalry battle '
			'cartouche, published in Amsterdam by Johannes de Ram (1648–1693).'
		),
		categories=('Old maps of Hungary', 'Johannes de Ram'),
		author_override='Johannes de Ram (1648–1693)',
		date_override='1680',
	),
	CuratedBatch36Item(
		seq=24,
		stem='Theodorus Danckerts - Novissima Regnorum Portugalliae et Algarbiae descriptio (Hand-colored map of Portugal and Algarve), Amsterdam pre-1700 map (Polona ZZK 3 806)',
		description_en=(
			'Hand-colored late 17th-century Dutch copperplate map "Novissima Regnorum Portugalliae et Algarbiae '
			'descriptio" featuring the Portuguese royal arms, published in Amsterdam by Theodorus Danckerts '
			'(1663–1727) before 1700.'
		),
		categories=('Old maps of Portugal', 'Theodorus Danckerts'),
		author_override='Theodorus Danckerts (1663–1727)',
		date_override='before 1700',
	),
	CuratedBatch36Item(
		seq=25,
		stem='Johann Baptist Homann - Archiducatus Austriae Inferioris (Hand-colored 18th-century map of Lower Austria and Vienna), Nuremberg pre-1715 map (Polona ZZK 44 243 A)',
		description_en=(
			'Hand-colored early 18th-century map "Archiducatus Austriae Inferioris In omnes suas quadrantes '
			'ditiones divisi nova et exacta tabula" depicting Lower Austria and Vienna, published by Johann '
			'Baptist Homann (1664–1724) in Nuremberg before 1715.'
		),
		categories=('Old maps of Lower Austria', 'Old maps of Austria'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='before 1715',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=27,
		stem='Jonas Nigrinus - Ducatus Teschinensis in Silesia Superiore (Hand-colored 18th-century map of the Duchy of Teschen in Upper Silesia), ca. 1724 map (Polona ZZK 41 810 A)',
		description_en=(
			'Hand-colored 18th-century regional map "Ducatus Teschinensis in Silesia Superiore" detailing the '
			'Duchy of Cieszyn/Teschen with borderlands of Poland, Hungary, and Moravia, surveyed by Jonas '
			'Nigrinus (d. 1742), ca. 1724.'
		),
		categories=('Old maps of Teschen Silesia', 'Old maps of Silesia'),
		author_override='Jonas Nigrinus (d. 1742)',
		date_override='ca. 1724',
	),
	CuratedBatch36Item(
		seq=29,
		stem='Artaria and Co. - Mappa Novissima Regnorum Hungariae, Croatiae, Sclavoniae et Magni Principatus Transylvaniae, Vienna 1805 hand-colored map (Polona ZZK 13 746)',
		description_en=(
			'Monumental 1805 hand-colored engraved map "Mappa Novissima Regnorum Hungariae, Croatiae, Sclavoniae, '
			'nec non Magni Principatus Transylvaniae" dedicated to Archduke Alexander Leopold, published in Vienna '
			'by Artaria & Comp., 1805.'
		),
		categories=('Old maps of Hungary', 'Old maps of Croatia'),
		author_override='Artaria & Comp. (Vienna, publisher)',
		date_override='1805',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=31,
		stem='Anton Schneeberger - Catalogus medicamentorum simplicium (1556 Krakow first edition with Polish plant names), Krakow Lazarz Andrysowicz 1556 title page (Polona SD XVI.O.119)',
		description_en=(
			'First-edition title page of Swiss-Polish physician and botanist Anton Schneeberger\'s (1530–1581) '
			'plague pharmacology and herbal treatise "Medicamentorum simplicium corpus humanum a pestilentiae '
			'contagione praeservantium catalogus" incorporating Polish vernacular plant names, printed in Kraków '
			'by Łazarz Andrysowicz, January 1556.'
		),
		categories=('Books about botany', '16th-century books'),
		author_override='Anton Schneeberger (1530–1581)',
		date_override='1556-01',
	),
	CuratedBatch36Item(
		seq=32,
		stem='Early 17th-century Cyrillic woodcut floral headpiece with flower vases (Zastawka z ornamentem floralnym), pre-1619 woodcut (Polona G.69112-I)',
		description_en=(
			'Early 17th-century Cyrillic liturgical woodcut ornamental headpiece ("Zastawka z ornamentem floralnym '
			'i wazonami z kwiatami") printed in black and red ink, no later than 1619.'
		),
		categories=('17th-century woodcuts', 'Cyrillic script'),
		author_override='Anonymous woodcut printer (pre-1619)',
		date_override='not after 1619',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=34,
		stem='Pawel Czenpinski and Krzysztof Kluk - Zoologia czyli Zwierzetopismo dla Szkol Narodowych, Warsaw 1789 first-edition title page (Polona BJ St. Dr. 588733 I)',
		description_en=(
			'First-edition title page of the pioneering Polish school zoology textbook "Zoologia czyli '
			'Zwierzętopismo, dla Szkół Narodowych" by Paweł Czenpiński (1755–1793) and Jan Krzysztof Kluk, '
			'published in Warsaw by the Royal and Commission of National Education Press, 1789.'
		),
		categories=('Books about zoology', '18th-century books'),
		author_override='Paweł Czenpiński (1755–1793); Jan Krzysztof Kluk (1739–1796)',
		date_override='1789',
	),
	CuratedBatch36Item(
		seq=35,
		stem='Butterfly alighting on a red rose with German verse (Motyl na kwiecie rozy), pre-1800 gouache botanical album leaf (Polona R.6645-I)',
		description_en=(
			'Delicate 18th-century botanical gouache and ink album leaf depicting a butterfly hovering above a '
			'blooming red rose with calligraphic German verse beneath, before 1800.'
		),
		categories=('Butterflies in art', 'Roses in art'),
		use_artwork_template=True,
		author_override='Anonymous artist (before 1800)',
		date_override='before 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=36,
		stem='Two putti playing with a butterfly on a thread (Putta z motylem na sznurku), ca. 1800 oval stipple engraving (Polona G.68655)',
		description_en=(
			'Neoclassical ca. 1800 oval stipple engraving depicting two putti seated in a pastoral landscape '
			'playing with a tethered butterfly ("Putta z motylem na sznurku").'
		),
		categories=('Putti', 'Butterflies in art'),
		use_artwork_template=True,
		author_override='Anonymous engraver (ca. 1800)',
		date_override='ca. 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch36Item(
		seq=38,
		stem='Stanislaw Bonifacy Jundzill - Zoologia krotko zebrana Cz. 1 Zwierzeta ssace, Vilnius J. Zawadzki 1824 title page (Polona 2.043.994)',
		description_en=(
			'Title page of Part 1 ("Zwierzęta ssące" — Mammals) of Vilnius University naturalist Stanisław '
			'Bonifacy Jundziłł\'s (1761–1847) handbook "Zoologia krótko zebrana", printed in Vilnius by Józef '
			'Zawadzki, 1824.'
		),
		categories=('Stanisław Bonifacy Jundziłł', 'Books about zoology', '19th-century books'),
		author_override='Stanisław Bonifacy Jundziłł (1761–1847)',
		date_override='1824',
	),
	CuratedBatch36Item(
		seq=39,
		stem='A. Grotger - Still life of white and pink roses and wildflowers in a porcelain vase (Kwiaty w wazonie), pre-1838 watercolor painting (Polona R.3599-I)',
		description_en=(
			'Early 19th-century watercolor still life depicting white and pink roses, asters, and wildflowers '
			'arranged in a classical porcelain vase ("Kwiaty w wazonie"), signed A. Grotger, not after 1838.'
		),
		categories=('Roses in art',),
		use_artwork_template=True,
		author_override='A. Grotger (active ca. 1838)',
		date_override='not after 1838',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load previously recorded Batch 36 upload receipts if present.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically persist Batch 36 upload receipts to disk.'''
	tmp = RECEIPTS_PATH.with_suffix('.tmp')
	tmp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	tmp.replace(RECEIPTS_PATH)


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 36 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH36_ITEMS, 1):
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
			raise RuntimeError(f'Rights gate rejected [{order:02d}] seq={item.seq} ({oid}): {decision.reason}')
		if dry_run:
			title = commons_ops.sanitize_commons_filename(item.stem, '.jpg')
			print(
				f'DRY-RUN [{order:02d}/{len(BATCH36_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH36_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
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
				f'DOWNLOADED [{order:02d}/{len(BATCH36_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 36,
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
			f'UPLOADED [{order:02d}/{len(BATCH36_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 36,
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
		print(f'BATCH 36 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
