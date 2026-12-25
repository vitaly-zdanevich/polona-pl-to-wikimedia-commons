'''Download full-resolution IIIF scans and upload Polona.pl Batch 75 (25 verified 1492-1875 incunabula, Renaissance Central/Eastern Europe classics, 68-252 MP antique European maps, and verso-verified 19th-century photographs: including ca. 1492 Cologne Dialogus inter clericum et militem & 1499 Venice Pliny Historia naturalis incunabula, 1564 Kraków Adam Schröter Wieliczka Salt Mine poem, 1571 Basel Herberstein Rerum Moscoviticarum, 1578 Kraków Alessandro Guagnini Sarmatiae Europeae descriptio, 1642 Kraków Schedel, 1769 Jérôme Lalande Voyage en Italie, 1552 Sebastian Münster Pomerania, 1645 182 MP Joan Blaeu Wales, 1684-1701 191 MP Danckerts Artois, ca. 1720 205 MP Müller/Homann Moravia Olomouc, 1734 201 MP Homann Heirs Saxony & 183 MP Sardinia, 1737 Vienna Poland-Lithuania, ca. 1750 Seutter Silesia, 1793 252 MP Probst Poland-Lithuania, 1796 194 MP Walch Bavaria, 1827 Roman Britain, 1862 Karol Beyer & 1860s Łazienki Warsaw, ca. 1865 verso-verified Giorgio Sommer Naples & Carlo Ponti Venice, ca. 1870 41 MP W. & D. Downey portrait of Benoît-Constant Coquelin, and ca. 1875 76 MP hand-tinted Paolo Salviati St. Mark's Baptistery Venice) to Wikimedia Commons.

Saves deterministic upload receipts to `batch75_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch75_discovery/meta.json')
FULL_DIR = Path('downloads/batch75_full')
RECEIPTS_PATH = Path('batch75_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Pliniusz Starszy (23-79) Autor': 79,
	'Herberstein, Siegmund von (1486-1566)': 1566,
	'Gwagnin, Aleksander (1534-1614)': 1614,
	'La Lande, Jérôme de (1732-1807)': 1807,
	'Müller, Johann Christoph (1673-1721)': 1721,
	'Seutter, Matthäus (1678-1756)': 1756,
	'Probst, Johann Michael (1757-1809). Autor Wydawca': 1809,
	'Beyer, Karol (1818-1877)': 1877,
	'Sommer, Giorgio (1834-1914)': 1914,
	'Ponti, Carlo (1820-1893)': 1893,
	'Salviati, Paolo (1818-1894)': 1894,
}


@dataclass(frozen=True)
class CuratedBatch75Item:
	'''Curated upload specification for one Polona Batch 75 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH75_ITEMS: tuple[CuratedBatch75Item, ...] = (
	CuratedBatch75Item(
		seq=2,
		stem='Dialogus inter clericum et militem super dignitate papali et regia (Cologne Heinrich Quentell ca. 1492 incunabulum title page, Polona SD Inc.Qu.361)',
		description_en=(
			'ca. 1492 Cologne Gothic incunabulum title page (printed by Heinrich Quentell) of the medieval '
			'political treatise "Dialogus inter clericum et militem super dignitate papali et regia" alongside '
			'"Compendium de vita Antichristi"; National Library of Poland.'
		),
		categories=('1492 books', 'Incunabula'),
		author_override='Anonymous (medieval political dialogue, ca. 1300)',
		date_override='ca. 1492',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=3,
		stem='Pliny the Elder - Historia naturalis edited by Hermolaus Barbarus (Venice Joannes Alvisius 18 May 1499 incunabulum title page, Polona SD Inc.F.1223 adl.)',
		description_en=(
			'1499 Venetian Renaissance incunabulum title page (printed by Joannes Alvisius on 18 May 1499) of '
			'Pliny the Elder\'s (23–79 CE) "Historia naturalis" with the Castigationes of Ermolao Barbaro; National '
			'Library of Poland.'
		),
		categories=('Plinius Maior', 'Naturalis Historia', '1499 books', 'Incunabula'),
		author_override='Pliny the Elder (23–79 CE); edited by Ermolao Barbaro (1454–1493)',
		date_override='18 May 1499',
	),
	CuratedBatch75Item(
		seq=5,
		stem='Adam Schroter - Regni Poloniae Salinarum Vieliciensium Descriptio Carmine Elegiaco Wieliczka Salt Mine (Krakow Maciej Wirzbieta 1564 first edition title page, Polona BJ St. Dr. Cim. 4632)',
		description_en=(
			'1564 Kraków Renaissance first-edition title page (printed by Maciej Wirzbięta) of Silesian humanist '
			'Adam Schröter\'s (ca. 1525–ca. 1572) famous Neo-Latin elegiac poem describing the Wieliczka Salt Mine, '
			'"Regni Poloniae Salinarum Vieliciensium Descriptio Carmine Elegiaco"; Jagiellonian Library, Kraków.'
		),
		categories=('Wieliczka salt mine', '1564 books', 'Biblioteka Jagiellońska'),
		author_override='Adam Schröter (ca. 1525–ca. 1572)',
		date_override='1564',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=7,
		stem='Sigismund von Herberstein - Rerum Moscoviticarum commentarii (Basel Officina Oporiniana March 1571 title page, Polona SD XVI.F.134 adl.)',
		description_en=(
			'1571 Basel Renaissance title page (printed by Officina Oporiniana in March 1571) of Habsburg diplomat '
			'Sigismund von Herberstein\'s (1486–1566) landmark ethnographic and geographical work on Muscovy and '
			'Eastern Europe, "Rerum Moscoviticarum commentarii"; National Library of Poland.'
		),
		categories=('Sigismund von Herberstein', '1571 books'),
		author_override='Sigismund von Herberstein (1486–1566)',
		date_override='March 1571',
	),
	CuratedBatch75Item(
		seq=8,
		stem='Alessandro Guagnini - Sarmatiae Europeae descriptio Poland Lithuania Belarus Samogitia and Ruthenia (Krakow Maciej Wirzbieta 1578 first edition woodcut title page, Polona SD XVI.F.196)',
		description_en=(
			'1578 Kraków Renaissance architectural woodcut first-edition title page (printed by Maciej Wirzbięta) of '
			'Italian-Polish chronicler Alessandro Guagnini\'s (Aleksander Gwagnin, 1534–1614) illustrated chronicle '
			'"Sarmatiae Europeae descriptio", covering Poland, Lithuania, Belarus, Samogitia, and Ruthenia; National '
			'Library of Poland.'
		),
		categories=('Alessandro Guagnini', '1578 books'),
		author_override='Alessandro Guagnini (1534–1614)',
		date_override='1578',
	),
	CuratedBatch75Item(
		seq=9,
		stem='Observationes Circa Cerimonias Missae liturgical manual (Krakow Krzysztof Schedel 1642 title page, Polona BJ Cam. e. I. 10)',
		description_en=(
			'1642 Kraków Baroque title page (printed by Krzysztof Schedel) of the Roman Rite liturgical handbook '
			'"Observationes Circa Cerimonias Missae"; Jagiellonian Library, Kraków.'
		),
		categories=('1642 books', 'Biblioteka Jagiellońska'),
		author_override='Bartolomeo Gavanti (1569–1638); translated by Andrzej Hączowski',
		date_override='1642',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=11,
		stem='Jerome Lalande - Voyage d un Francois en Italie fait dans les annees 1765 et 1766 Vol. 6 (Venice and Paris Desaint 1769 first edition title page, Polona SD W.1.6200 VI)',
		description_en=(
			'1769 first-edition title page (Venice / Paris: Desaint) of Vol. 6 of French astronomer Jérôme '
			'Lalande\'s (1732–1807) famous Grand Tour travelogue "Voyage d\'un François en Italie, fait dans les '
			'années 1765 & 1766"; National Library of Poland.'
		),
		categories=('Jérôme Lalande', '1769 books'),
		author_override='Jérôme Lalande (1732–1807)',
		date_override='1769',
	),
	CuratedBatch75Item(
		seq=13,
		stem='Sebastian Munster - Tabula Pomeraniae secundum omnes principatus with ducal coats of arms (Basel Henricus Petri 1552 68 MP Renaissance woodcut map, Polona ZZK 14 751)',
		description_en=(
			'1552 Basel 68 MP Renaissance woodcut map of Pomerania ("Tabula Pomeraniae secundum omnes principatus & '
			'insigniores civitates") from Sebastian Münster\'s (1488–1552) "Cosmographia", published by Henricus '
			'Petri, topped by a frieze of Pomeranian heraldic shields; National Library of Poland.'
		),
		categories=('Sebastian Münster', 'Old maps of Pomerania'),
		author_override='Sebastian Münster (1488–1552)',
		date_override='1552',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=14,
		stem='Joan Blaeu - Montgomeria comitatus et comitatus Mervinia Montgomeryshire and Merionethshire Wales (Amsterdam 1645 182 MP hand-colored Baroque map, Polona ZZK 27 646)',
		description_en=(
			'Monumental 182 MP 1645 Amsterdam hand-colored copperplate county map of Montgomeryshire and '
			'Merionethshire in Wales ("Montgomeria comitatus et comitatus Mervinia") from Joan Blaeu\'s (1596–1673) '
			'"Theatrum Orbis Terrarum"; National Library of Poland.'
		),
		categories=('Joan Blaeu', 'Old maps of Wales'),
		author_override='Joan Blaeu (1596–1673)',
		date_override='1645',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=15,
		stem='Justus Danckerts - Novissima Artesiae Comitatus tabula County of Artois (Amsterdam 1684-1701 191 MP hand-colored Baroque map, Polona ZZK 7 229)',
		description_en=(
			'Monumental 191 MP 1684–1701 Amsterdam hand-colored copperplate map of the County of Artois in northern '
			'France ("Novissima Artesiae Comitatus tabula") published by Justus Danckerts (1635–1701); National '
			'Library of Poland.'
		),
		categories=('Justus Danckerts', 'Artois', 'Old maps of France'),
		author_override='Justus Danckerts (1635–1701)',
		date_override='1684–1701',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=16,
		stem='Johann Christoph Muller and Johann Baptist Homann - Marchionatus Moraviae Circulus Olomucensis (Nuremberg ca. 1720 205 MP hand-colored Baroque map, Polona ZZK 44 244 A)',
		description_en=(
			'Monumental 205 MP ca. 1720 Nuremberg hand-colored copperplate map of the Olomouc Circle of Moravia '
			'("Marchionatûs Moraviae Circulus Olomucensis") surveyed by Austrian military cartographer Johann '
			'Christoph Müller (1673–1721) and published by Johann Baptist Homann; National Library of Poland.'
		),
		categories=('Johann Christoph Müller', 'Johann Baptist Homann', 'Old maps of Moravia'),
		author_override='Johann Christoph Müller (1673–1721); Johann Baptist Homann (1664–1724)',
		date_override='ca. 1720',
	),
	CuratedBatch75Item(
		seq=18,
		stem='Homann Heirs - Circuli Superioris Saxoniae Pars Meridionalis Electorate of Saxony (Nuremberg 1734 201 MP hand-colored Baroque map, Polona ZZK 1 625)',
		description_en=(
			'Monumental 201 MP 1734 Nuremberg hand-colored copperplate map of southern Upper Saxony ("Circuli Supe. '
			'Saxoniae Pars Meridionalis sive Ducatus, Electoratus et Principatus Ducum Saxoniae") published by '
			'Homann Heirs (Homannsche Erben); National Library of Poland.'
		),
		categories=('Maps by Homannsche Erben', 'Old maps of Saxony'),
		author_override='Homann Heirs (Nuremberg, 1734)',
		date_override='1734',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=19,
		stem='Homann Heirs after Vincenzo Coronelli - Sardiniae Regnum et Insula (Nuremberg 1734 183 MP hand-colored Baroque map of Sardinia, Polona ZZK 9 386)',
		description_en=(
			'Monumental 183 MP 1734 Nuremberg hand-colored copperplate map of the Kingdom and Island of Sardinia '
			'("Sardiniae Regnum et Insula") engraved by Homann Heirs after Venetian cosmographer Vincenzo '
			'Coronelli (1650–1718); National Library of Poland.'
		),
		categories=('Maps by Homannsche Erben', 'Old maps of Sardinia'),
		author_override='Homann Heirs (Nuremberg, 1734); after Vincenzo Coronelli (1650–1718)',
		date_override='1734',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=20,
		stem='Leopold Hodl - Regnum Poloniae et Magnus Ducatus Lithuaniae (Vienna Gregor Kurtzbock 1737 27 MP Baroque map, Polona ZZK 54 263 A)',
		description_en=(
			'1737 Vienna engraved Baroque map of the Polish-Lithuanian Commonwealth ("Regnum Poloniae et Magnus '
			'Ducatus Lithuaniae") published by Leopold Hödl and engraved by Gregor Kurtzböck; National Library of '
			'Poland.'
		),
		categories=('Old maps of Poland', 'Old maps of Lithuania'),
		author_override='Leopold Hödl; Gregor Kurtzböck (Vienna, 1737)',
		date_override='1737',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=21,
		stem='Matthaus Seutter - Silesiae Ducatus tam Superior quam Inferior with Wroclaw panorama (Augsburg ca. 1750 38 MP copperplate map, Polona ZZK 14 760)',
		description_en=(
			'ca. 1750 Augsburg 38 MP engraved map of Upper and Lower Silesia ("Silesiae Ducatus: tam Super. quam '
			'Inferior. juxta suos XVII minor Principatus") by Matthäus Seutter (1678–1756), featuring a top-right '
			'panoramic view of Wrocław (Breslau); National Library of Poland.'
		),
		categories=('Maps by Matthäus Seutter', 'Old maps of Silesia'),
		author_override='Matthäus Seutter (1678–1756)',
		date_override='ca. 1750',
	),
	CuratedBatch75Item(
		seq=22,
		stem='Johann Michael Probst - Mappa geographica Regnum Poloniae et Magnum Ducatum Lithuaniae 1793 (Augsburg 1793 252 MP hand-colored Second Partition map, Polona ZZK 39 221)',
		description_en=(
			'Monumental 252 MP 1793 Augsburg hand-colored copperplate map of the Polish-Lithuanian Commonwealth '
			'("Mappa geographica ex novissimis observationibus repraesentans Regnum Poloniae et Magnum Ducatum '
			'Lithuaniae") published by Johann Michael Probst (1757–1809) in the year of the Second Partition; '
			'National Library of Poland.'
		),
		categories=('Old maps of Poland', 'Old maps of Lithuania'),
		author_override='Johann Michael Probst (1757–1809)',
		date_override='1793',
	),
	CuratedBatch75Item(
		seq=23,
		stem='Johannes Walch - Bavariae Circulus der ganze Bayrische Kreis (Augsburg 1796 194 MP hand-colored map of Bavaria, Polona ZZK 3 600)',
		description_en=(
			'Monumental 194 MP 1796 Augsburg hand-colored copperplate map of the Bavarian Circle ("Bavariae Circulus '
			'= der ganze Bayrische Kreis") published by Johannes Walch (1757–1815); National Library of Poland.'
		),
		categories=('Old maps of Bavaria',),
		author_override='Johannes Walch (1757–1815)',
		date_override='1796',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=24,
		stem='Britannia insula ancient Roman Britain engraved historical map (London Longman 1827 25 MP map, Polona ZZK 3 502)',
		description_en=(
			'1827 London copperplate classical geography map of Roman Britain ("Britannia insula") published by '
			'Longman, Rees, Orme, Brown & Green; National Library of Poland.'
		),
		categories=('Old maps of Great Britain',),
		author_override='Longman, Rees, Orme, Brown & Green (London, 1827)',
		date_override='1827',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=26,
		stem='Karol Beyer - Lazienki Park and military encampment tents in Warsaw (Warsaw 1862 albumen photograph, Polona F.115632-IV)',
		description_en=(
			'1862 historical albumen photograph of Warsaw (Łazienki area with white military encampment tents in the '
			'foreground on the eve of the January Uprising) by pioneering Polish photographer Karol Beyer '
			'(1818–1877); National Library of Poland.'
		),
		categories=('Karol Beyer', 'Łazienki Park in Warsaw', 'Warsaw in the 1860s'),
		author_override='Karol Beyer (1818–1877)',
		date_override='1862',
	),
	CuratedBatch75Item(
		seq=28,
		stem='Giorgio Sommer - Santa Lucia and Hotel de Rome in Naples No. 2252 (Naples ca. 1865 albumen photograph, Polona F.80727-W)',
		description_en=(
			'ca. 1865 albumen photograph "No. 2252. S. Lucia e Hôtel de Rome (Napoli)" depicting the Santa Lucia '
			'waterfront and harbor of Naples with Vesuvius in the distance, by German-Italian photographer Giorgio '
			'Sommer (1834–1914), verified by his Naples studio stamp on the verso; National Library of Poland.'
		),
		categories=('Giorgio Sommer', 'Naples in the 1860s'),
		author_override='Giorgio Sommer (1834–1914)',
		date_override='ca. 1865',
	),
	CuratedBatch75Item(
		seq=29,
		stem='Carlo Ponti - Palazzo Ducale verso la Riva Venice Doge Palace waterfront (Venice ca. 1865 albumen photograph, Polona F.80744-W)',
		description_en=(
			'ca. 1865 albumen photograph of the Doge\'s Palace viewed along the Riva degli Schiavoni waterfront in '
			'Venice ("Palazzo Ducale verso la Riva") by Carlo Ponti (ca. 1820–1893), verified by his green Venetian '
			'studio stamp on the verso; National Library of Poland.'
		),
		categories=('Carlo Ponti', "Doge's Palace (Venice)", 'Venice in the 1860s'),
		author_override='Carlo Ponti (ca. 1820–1893)',
		date_override='ca. 1865',
	),
	CuratedBatch75Item(
		seq=30,
		stem='Giorgio Sommer - Santa Lucia viewed from Hotel de Rome in Naples No. 2214 (Naples ca. 1865 albumen photograph, Polona F.80728-W)',
		description_en=(
			'ca. 1865 elevated albumen photograph "No. 2214. S. Lucia dal Hôtel de Rome (Napoli)" showing the '
			'fishing harbor and hillside tenements of Santa Lucia in Naples, by Giorgio Sommer (1834–1914), verified '
			'by his Naples studio stamp on the verso; National Library of Poland.'
		),
		categories=('Giorgio Sommer', 'Naples in the 1860s'),
		author_override='Giorgio Sommer (1834–1914)',
		date_override='ca. 1865',
	),
	CuratedBatch75Item(
		seq=31,
		stem='W. and D. Downey - Studio cabinet portrait of French actor Benoit-Constant Coquelin (London ca. 1870 41 MP albumen photograph, Polona F.45054-G)',
		description_en=(
			'41 MP ca. 1870 London studio cabinet portrait of celebrated French Comédie-Française actor '
			'Benoît-Constant Coquelin (1841–1909, creator of the title role in Rostand\'s "Cyrano de Bergerac"), '
			'photographed by royal photographers W. & D. Downey (Ebury Street, London, studio emblem verified on '
			'verso); National Library of Poland.'
		),
		categories=('W. & D. Downey', 'Benoît-Constant Coquelin'),
		author_override='W. & D. Downey (William Downey, 1829–1915; Daniel Downey, 1831–1881)',
		date_override='ca. 1870',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=32,
		stem='Lazienki Royal Palace Palace on the Isle across the lake in Warsaw (Warsaw 1860-1870 albumen photograph, Polona F.4875)',
		description_en=(
			'1860–1870 vintage albumen photograph of the Palace on the Isle (Pałac na Wyspie) reflected in the pond '
			'at Łazienki Park in Warsaw; National Library of Poland.'
		),
		categories=('Łazienki Park in Warsaw', 'Warsaw in the 1860s'),
		author_override='Anonymous (1860–1870 Warsaw photographer)',
		date_override='1860–1870',
		allow_anonymous_override=True,
	),
	CuratedBatch75Item(
		seq=33,
		stem='Paolo Salviati - Battistero di San Marco Baptistery interior of St. Mark Basilica Venice (Venice ca. 1875 76 MP hand-tinted albumen photograph, Polona F.12883-IV A)',
		description_en=(
			'Monumental 76 MP ca. 1875 hand-tinted albumen architectural photograph of the mosaic-vaulted Baptistery '
			'interior of St. Mark\'s Basilica in Venice ("Batisterio S. Marco") by Venetian photographer Paolo '
			'Salviati (1818–1894); National Library of Poland.'
		),
		categories=('Paolo Salviati', 'San Marco (Venice)', 'Venice in the 1870s'),
		author_override='Paolo Salviati (1818–1894)',
		date_override='ca. 1875',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 75 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 75 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 75 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH75_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH75_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH75_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH75_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 75,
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
			f'UPLOADED [{order:02d}/{len(BATCH75_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 75,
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
		print(f'BATCH 75 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
