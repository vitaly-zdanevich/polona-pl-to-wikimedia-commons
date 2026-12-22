'''Download full-resolution IIIF scans and upload Polona.pl Batch 30 (26 historic European city views, landmarks, and monumental maps: 1717 Siege of Belgrade, Brussels Royal Palace, 1839 Budapest, Cologne Town Hall & Gurzenich, Dresden x3, 1780 Geneva, 1874 St. Nicholas Church Hamburg, Heidelberg x2, 1822 Spain & Portugal postal map, Munich Maffei Works & Schrannenhalle, Nuremberg Sangerfesthalle, Riga & Daugavgriva 1701-1839 + 1782 Johannes van Keulen Baltic Sea chart, Philipp Johann von Strahlenberg 1730 453 MP Nova Descriptio Tattariae Magnae, 1739 Swedish Royal Survey Lake Malaren, Verona Scaliger Tombs, and Zurich) to Wikimedia Commons.

Saves deterministic upload receipts to `batch30_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch30_european_cities_maps/meta.json')
FULL_DIR = Path('downloads/batch30_full')
RECEIPTS_PATH = Path('batch30_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Probst, Georg Mathäus (17..-1788) Rytownik': 1788,
	'Mahlknecht, Karl (1810-1893). Rytownik': 1893,
	'Poppel, Johann Gabriel Friedrich (1807-1882) Rytownik': 1882,
	'Richter, Johann Carl August (1785-1853)': 1853,
	'Leizel, Balthasar Friedrich (175.-?)': 1812,
	'Outhwaite, Jean-Jacques (1836-1877) Rytownik': 1877,
	'Arnout, Jean Baptiste (1788-1865) Rytownik': 1865,
	'Strahlenberg, Philipp Johann von (1676-1747). Autor Autor dedykacji': 1747,
	'Deroy, Isidore-Laurent (1797-1886). Rytownik': 1886,
	'Sysang, Johann Christoph (1703-1757). Rytownik': 1757,
	'Lacauchie, Alexandre (czynny 1830-1860). Rytownik': 1886,
}


@dataclass(frozen=True)
class CuratedBatch30Item:
	'''Curated upload specification for one Polona Batch 30 European city view or historic map.'''

	seq: int  # 1-based seq in downloads/batch30_european_cities_maps/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH30_ITEMS: tuple[CuratedBatch30Item, ...] = (
	CuratedBatch30Item(
		seq=1,
		stem='Siege of Belgrade 1717 - Imperial Army march from Futog and panoramic prospect of Belgrade Fortress (March der Kayserlichen Armee), 1717 engraving (Polona BJ Graf. I. 23849)',
		description_en=(
			'Contemporary 1717 Austro-Turkish War broadsheet engraving titled "March der Kayserlichen Armee von Futak '
			'bis Belgrad Anno 1717. Prospect der Vestung Belgrad", combining a Danube operational map above with a '
			'detailed panoramic prospect of Belgrade Fortress below (Jagiellonian Library collection).'
		),
		categories=('Siege of Belgrade (1717)', 'Belgrade in art'),
		author_override='Unknown early 18th-century engraver',
		date_override='1717',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=8,
		stem='Georg Mathaus Probst - Hand-colored vue d optique of the Royal Palace in Brussels (Vue du Palais Roiale a Bruxelles), Augsburg pre-1788 engraving (Polona G.8878-II)',
		description_en=(
			'Eighteenth-century hand-colored optical perspective engraving (vue d\'optique) by Georg Mathäus Probst '
			'(d. 1788), published in Augsburg, depicting the Royal Palace and Place Royale in Brussels before 1788.'
		),
		categories=('Royal Palace, Brussels', 'Brussels-Capital Region in art'),
		author_override='Georg Mathäus Probst (died 1788)',
		date_override='before 1788',
	),
	CuratedBatch30Item(
		seq=12,
		stem='Karl Mahlknecht - Panoramic view of Buda and Pest across the Danube (Widok Budapesztu), 1839 engraving (Polona G.5701-II)',
		description_en=(
			'Nineteenth-century Danube panorama by Viennese engraver Karl Mahlknecht (1810–1893) showing Buda Castle, '
			'Gellért Hill, the pontoon bridge, and Pest riverfront before construction of the Széchenyi Chain Bridge, 1839.'
		),
		categories=('Budapest in art', '19th-century engravings'),
		author_override='Karl Mahlknecht (1810–1893)',
		date_override='1839',
	),
	CuratedBatch30Item(
		seq=14,
		stem='Johann Gabriel Friedrich Poppel - Historic Cologne City Hall (Das Rathhaus in Coeln), Darmstadt G. G. Lange ca. 1847 steel engraving (Polona T.VIII-692)',
		description_en=(
			'Architectural steel engraving by Johann Gabriel Friedrich Poppel (1807–1882), published by Gustav Georg '
			'Lange in Darmstadt circa 1847, depicting the Gothic tower and Renaissance loggia of Cologne City Hall (Rathaus).'
		),
		categories=('Rathaus Köln', 'Cologne in art', '19th-century engravings'),
		author_override='Johann Gabriel Friedrich Poppel (1807–1882)',
		date_override='circa 1847',
	),
	CuratedBatch30Item(
		seq=15,
		stem='Johann Gabriel Friedrich Poppel - Historic Gurzenich festival hall in Cologne (Haus Guerzenich in Coeln), Darmstadt G. G. Lange 1855 steel engraving (Polona T.VIII-694)',
		description_en=(
			'Architectural steel engraving by Johann Gabriel Friedrich Poppel (1807–1882), published by Gustav Georg '
			'Lange in Darmstadt in 1855, depicting the medieval Gothic Gürzenich civic hall in Cologne.'
		),
		categories=('Gürzenich', 'Cologne in art', '19th-century engravings'),
		author_override='Johann Gabriel Friedrich Poppel (1807–1882)',
		date_override='1855',
	),
	CuratedBatch30Item(
		seq=16,
		stem='Johann Carl August Richter - Hand-colored view of Augustus Bridge and Hofkirche in Dresden, ca. 1845 etching (Polona G.35553)',
		description_en=(
			'Hand-colored Biedermeier topographical etching by Dresden artist Johann Carl August Richter (1785–1853) '
			'showing pedestrians crossing the Augustus Bridge toward the Baroque Catholic Court Church (Hofkirche) '
			'and Brühl\'s Terrace in Dresden, circa 1845.'
		),
		categories=('Dresden in art',),
		author_override='Johann Carl August Richter (1785–1853)',
		date_override='circa 1845',
	),
	CuratedBatch30Item(
		seq=17,
		stem='Johann Carl August Richter - Hand-colored view of Neumarkt and Frauenkirche in Dresden, ca. 1845 etching (Polona G.35554)',
		description_en=(
			'Hand-colored topographical etching by Johann Carl August Richter (1785–1853) depicting bustling Neumarkt '
			'Square and the iconic Baroque dome of the Dresden Frauenkirche, circa 1845.'
		),
		categories=('Neumarkt, Dresden', 'Dresden in art'),
		author_override='Johann Carl August Richter (1785–1853)',
		date_override='circa 1845',
	),
	CuratedBatch30Item(
		seq=18,
		stem='Johann Carl August Richter - Hand-colored view of Pillnitz Castle gardens in Dresden, ca. 1845 etching (Polona G.35552)',
		description_en=(
			'Hand-colored topographical etching by Johann Carl August Richter (1785–1853) depicting the chinoiserie '
			'pavilions and formal gardens of Pillnitz Castle (Schloss Pillnitz) on the Elbe near Dresden, circa 1845.'
		),
		categories=('Pillnitz Castle', 'Dresden in art'),
		author_override='Johann Carl August Richter (1785–1853)',
		date_override='circa 1845',
	),
	CuratedBatch30Item(
		seq=20,
		stem='Balthasar Friedrich Leizel - Hand-colored vue d optique of Geneva from Lake Geneva (Prospect von der Stadt Geneve), Augsburg ca. 1780 engraving (Polona G.9096-II)',
		description_en=(
			'Eighteenth-century hand-colored optical perspective engraving (vue d\'optique) by Balthasar Friedrich '
			'Leizel, published in Augsburg circa 1780, showing the walled waterfront and cathedral skyline of Geneva '
			'viewed from Lake Geneva.'
		),
		categories=('Geneva in art',),
		author_override='Balthasar Friedrich Leizel (active 1750s–1812)',
		date_override='circa 1780',
	),
	CuratedBatch30Item(
		seq=24,
		stem='St. Nicholas Church in Hamburg upon completion of its spire (Die neue Kirche zu St. Nicolaus in Hamburg), ca. 1874 steel engraving (Polona T.VIII-746)',
		description_en=(
			'Nineteenth-century architectural steel engraving titled "Die neue Kirche zu St. Nicolaus in Hamburg" '
			'depicting George Gilbert Scott\'s Neo-Gothic St. Nicholas\' Church upon completion of its 147-meter spire '
			'(the world\'s tallest building from 1874 to 1876, destroyed in WWII bombing), circa 1874.'
		),
		categories=('St. Nikolai (Hamburg)', 'Hamburg in art', '19th-century engravings'),
		author_override='Unknown 19th-century engraver',
		date_override='circa 1874',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=26,
		stem='Jean-Jacques Outhwaite - Heidelberg Castle and Old Bridge over the Neckar (Ville et chateau de Heidelberg), pre-1877 steel engraving (Polona T.VIII-783)',
		description_en=(
			'Nineteenth-century Romantic steel engraving by Jean-Jacques Outhwaite (1836–1877) showing Heidelberg '
			'Castle overlooking the Old Bridge and the Neckar River, published no later than 1877.'
		),
		categories=('Heidelberg in art', '19th-century engravings'),
		author_override='Jean-Jacques Outhwaite (1836–1877)',
		date_override='before 1877',
	),
	CuratedBatch30Item(
		seq=27,
		stem='Heidelberg Castle and Hortus Palatinus in 1620 after Matthaus Merian (Heidelberg im Jahre 1620), 1882 chromolithograph (Polona ZZK 21 402)',
		description_en=(
			'Nineteenth-century tinted historical view titled "Heidelberg im Jahre 1620" after Matthäus Merian\'s '
			'famous bird\'s-eye engraving showing intact Heidelberg Castle and the terraced Renaissance Hortus '
			'Palatinus gardens overlooking the Neckar valley, 1882.'
		),
		categories=('Heidelberg in art',),
		author_override='After Matthäus Merian (1593–1650), published 1882',
		date_override='1882',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=29,
		stem='Charles Picquet - Carte des routes de postes et itineraires d Espagne et de Portugal (Postal road map of Spain and Portugal), Paris 1822 hand-colored map (Polona ZZK 13 186)',
		description_en=(
			'Large hand-colored early 19th-century French postal and highway map "Carte des routes de postes et '
			'itinéraires d\'Espagne et de Portugal" published in Paris by Charles Picquet in 1822, with inset plan '
			'of the Strait of Gibraltar.'
		),
		categories=('Old maps of Spain', 'Old maps of Portugal'),
		use_artwork_template=False,
		author_override='Charles Picquet (Paris)',
		date_override='1822',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=32,
		stem='J. A. Maffei Locomotive and Machine Works near Munich (Maffei Maschinenfabrick bei Munchen), Hildburghausen ca. 1845 steel engraving (Polona G.8898-I)',
		description_en=(
			'Early industrial steel engraving published by the Bibliographisches Institut in Hildburghausen circa '
			'1845 depicting Joseph Anton von Maffei\'s pioneering Hirschau locomotive and railway engineering factory '
			'(Maffei\'s Maschinenfabrik) on the Eisbach near Munich.'
		),
		categories=('J. A. Maffei', 'Munich in art', '19th-century engravings'),
		author_override='Bibliographisches Institut (Hildburghausen)',
		date_override='circa 1845',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=33,
		stem='Maximilians-Getreidehalle (Schrannenhalle) iron-and-glass grain market hall in Munich, 1856 architectural lithograph (Polona G.29494-II)',
		description_en=(
			'Nineteenth-century architectural perspective and ground plan print titled "Die Maximilians-Getreidehalle '
			'in München" depicting Karl Muffat\'s pioneering cast-iron and glass Schrannenhalle market hall near '
			'Viktualienmarkt in Munich, 1856.'
		),
		categories=('Schrannenhalle (München)', 'Munich in art'),
		author_override='Unknown 19th-century architectural draftsman',
		date_override='1856',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=37,
		stem='Nuremberg Choral Festival Hall (Sangerfesthalle in Nurnberg), ca. 1850-1861 architectural lithograph (Polona G.12114-I)',
		description_en=(
			'Tinted mid-19th-century architectural print titled "Sängerfesthalle in Nürnberg" depicting the monumental '
			'wooden Gothic-Revival festival hall erected in Nuremberg for the German Choral Festival.'
		),
		categories=('Nuremberg in art',),
		author_override='Unknown 19th-century artist',
		date_override='circa 1850–1861',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=40,
		stem='Siege of Riga by Saxon troops of King Augustus II the Strong in 1701 (Oblezenie Rygi 1701), Great Northern War engraved map (Polona ZZK 15 189)',
		description_en=(
			'Early 18th-century Great Northern War military copperplate map depicting the 1700–1701 Siege of Riga and '
			'fortified Daugava River approaches by Saxon troops of Augustus II the Strong.'
		),
		categories=('Old maps of Riga', 'Old maps of Latvia'),
		use_artwork_template=False,
		author_override='Unknown early 18th-century military cartographer',
		date_override='circa 1701',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=41,
		stem='Geometrischer Grundries der Dunamunder-Schantz (Star-bastion plan of Daugavgriva Fortress near Riga), Nuremberg Riegel ca. 1702 engraving (Polona ZZK 7 185)',
		description_en=(
			'Early 18th-century military fortress plan titled "Geometrischer Grundries Der Dünamünder-Schantz jetz '
			'sogenannter Augustusburg", published by Riegel in Nuremberg circa 1702, detailing the star-bastion '
			'fortifications of Daugavgrīva (Dünamünde) Fortress at the mouth of the Daugava River near Riga.'
		),
		categories=('Daugavgrīva', 'Old maps of Riga', 'Old maps of Latvia'),
		use_artwork_template=False,
		author_override='Published by Riegel (Nuremberg)',
		date_override='circa 1702',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=42,
		stem='Johannes van Keulen - Paskaart voor een Gedeelte van de Oost Zee (Hand-colored Dutch nautical chart of the Eastern Baltic with Riga, Gdansk, Konigsberg and Memel insets), Amsterdam 1782 map (Polona ZZK 33 708)',
		description_en=(
			'Monumental 18th-century hand-colored Dutch nautical chart "Paskaart voor een Gedeelte van de Oost Zee" '
			'published by Johannes van Keulen in Amsterdam in 1782, charting the Eastern Baltic Sea and Gulf of Riga '
			'with detailed harbor inset maps of Gdańsk, Königsberg, Klaipėda (Memel), and Riga.'
		),
		categories=('Old maps of the Baltic Sea', 'Old maps of Riga', 'Old maps of Latvia', 'Johannes van Keulen'),
		use_artwork_template=False,
		author_override='Johannes van Keulen (Amsterdam)',
		date_override='1782',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=43,
		stem='Harbor and skyline of Riga on the Daugava River (Ryga), ca. 1836 steel engraving (Polona G.5558-I)',
		description_en=(
			'Early 19th-century panoramic steel engraving titled "Ryga" depicting tall sailing ships moored along the '
			'Daugava River waterfront below the Gothic church spires of Riga, circa 1836.'
		),
		categories=('Riga in art', '19th-century engravings'),
		author_override='Unknown 19th-century engraver',
		date_override='circa 1836',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=44,
		stem='Jean-Baptiste Arnout - Historical panoramic battle plan of Riga (Plan bitwy pod Ryga), Paris Engelmann pre-1839 lithograph (Polona G.11003-III)',
		description_en=(
			'Large early 19th-century French lithograph by Jean-Baptiste Arnout (1788–1865), printed by Godefroy '
			'Engelmann in Paris no later than 1839, reproducing a historic bird\'s-eye view of Riga and naval/army '
			'operations along the Daugava River.'
		),
		categories=('Riga in art', 'Old maps of Riga'),
		author_override='Jean-Baptiste Arnout (1788–1865)',
		date_override='before 1839',
	),
	CuratedBatch30Item(
		seq=46,
		stem='Philipp Johann von Strahlenberg - Nova descriptio geographica Tattariae Magnae (Monumental map of Siberia, Russian Empire and Central Asia), Stockholm 1730 hand-colored map (Polona ZZK 6 700)',
		description_en=(
			'Landmark 18th-century hand-colored cartographic masterpiece "Nova descriptio geographica Tattariae '
			'Magnae tam orientalis quam occidentalis... una cum delineatione totius Imperii Russici imprimis '
			'Siberiae" compiled by Swedish officer and geographer Philipp Johann von Strahlenberg (1676–1747) during '
			'thirteen years of captivity in Siberia, published in Stockholm in 1730 (453-megapixel archival scan).'
		),
		categories=('Old maps of Siberia', 'Old maps of Russia'),
		use_artwork_template=False,
		author_override='Philipp Johann von Strahlenberg (1676–1747)',
		date_override='1730',
	),
	CuratedBatch30Item(
		seq=47,
		stem='Swedish Royal Land Survey - Charta ofwer Malaren (Hydrographic map of Lake Malaren and Stockholm), Stockholm Landtmaterij Contoir 1739 map (Polona ZZK 415)',
		description_en=(
			'Monumental 18th-century official Swedish hydrographic survey map "Charta öfwer Mälaren : med Kongl. '
			'Maij.ts nådigste privilegio = Lacus Maelaren, cum Adjacentibus" published by the Swedish Land Survey '
			'Office (Landtmäterij Contoir) in Stockholm in 1739 (287-megapixel archival scan).'
		),
		categories=('Old maps of Sweden', 'Mälaren'),
		use_artwork_template=False,
		author_override='Kungliga Lantmäterikontoret (Stockholm)',
		date_override='1739',
		allow_anonymous_override=True,
	),
	CuratedBatch30Item(
		seq=51,
		stem='Isidore-Laurent Deroy - Gothic Scaliger Tombs in Verona (Grobowce rodziny Scaglieri w Weronie), ca. 1844-1845 lithograph (Polona G.14233-II)',
		description_en=(
			'Nineteenth-century architectural lithograph by French artist Isidore-Laurent Deroy (1797–1886) depicting '
			'the ornate 14th-century Gothic funerary monuments of the Scaliger Tombs (Arche scaligere) outside Santa '
			'Maria Antica in Verona, 1844–1845.'
		),
		categories=('Verona in art', 'Isidore Laurent Deroy'),
		author_override='Isidore-Laurent Deroy (1797–1886)',
		date_override='1844–1845',
	),
	CuratedBatch30Item(
		seq=53,
		stem='Johann Christoph Sysang - Portrait of Swiss philologist and literary theorist Johann Jakob Breitinger of Zurich, pre-1750 engraving (Polona G.30578-WAF.190)',
		description_en=(
			'Eighteenth-century copperplate portrait engraving by Leipzig engraver Johann Christoph Sysang '
			'(1703–1757) depicting Swiss Enlightenment philologist, Greek professor, and literary critic Johann '
			'Jakob Breitinger (1701–1776) of Zurich, published no later than 1750 (Wilanów Album collection).'
		),
		categories=('Johann Christoph Sysang',),
		author_override='Johann Christoph Sysang (1703–1757)',
		date_override='before 1750',
	),
	CuratedBatch30Item(
		seq=54,
		stem='Alexandre Lacauchie - Traditional folk costumes of the Canton of Zurich (Costumes du Canton de Zurich - Marraine), ca. 1835 lithograph (Polona G.30862-WAF.217)',
		description_en=(
			'Nineteenth-century French ethnographic costume lithograph by Alexandre Lacauchie (1814–1886) titled '
			'"Costumes du Canton de Zurich (Marraine)", depicting a man and woman in traditional Swiss rural attire, '
			'circa 1835 (Wilanów Album collection).'
		),
		categories=('Traditional clothing of Switzerland',),
		author_override='Alexandre Lacauchie (1814–1886)',
		date_override='circa 1835',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 30 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 30 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 30 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH30_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH30_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH30_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH30_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 30,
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
			f'UPLOADED [{order:02d}/{len(BATCH30_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 30,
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
		print(f'BATCH 30 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
