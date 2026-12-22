'''Download full-resolution IIIF scans and upload Polona.pl Batch 44 (27 museum-grade 1472-1850 incunabula, Renaissance legal/alchemical treatises, monumental 101-217 MP European regional maps, and Italian/Levant master prints: including 1472 Cologne St. Bonaventure Itinerarium mentis in Deum, 1472 Venice 97 MP Pliny the Elder Historia naturalis incunabulum, ca. 1476 Cologne Johannes Kannemann Passio Iesu Christi, ca. 1489 Basel Pope Pius II Historia Bohemica, ca. 1489-1491 Strasbourg Statuta provincialia Gnesnensia, 1570 Krakow Jan Herburt Statuta y przywileie koronne, 1597 Venice Seweryn Lubomlczyk, 1609 Cologne Gaspar Ens Deliciae Galliae, 1627 Stettin Caspar Janthesius, 1660 Strasbourg Theatrum Chemicum Vol. 5, ca. 1670 Amsterdam Nicolaes Visscher Theatrum principum, 1596 Venice Poloniae Regnum, 1633-1680 Merian Saxony, 1712 197 MP Daniel Sinapius Duchy of Oels, 1715 193 MP Homann Sicily/Sardinia/Malta, ca. 1760 217 MP Franciszek Florian Czaki Spis/Zips, 1787-1808 British Prussia maps including 216 MP John Roberts 1794, 1780-1800 Schenk Drachenberg/Zmigrod, pre-1607 Antonio Tempesta Gerusalemme liberata drawing, 1681 Nicolas Perelle Escurial, pre-1683 Gerard Jollain Jerusalem, pre-1738 Milan Ca Granda architectural sheet, pre-1800 artillery mortar cutaway, pre-1800 86 MP Georg Balthasar Probst hand-colored Piazza San Marco Venice, and ca. 1850 Jerusalem panorama) to Wikimedia Commons.

Saves deterministic upload receipts to `batch44_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch44_maps_history_prints/meta.json')
FULL_DIR = Path('downloads/batch44_full')
RECEIPTS_PATH = Path('batch44_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bonawentura (św. ; 1221-1274)': 1274,
	'Kannemann, Johannes (1400-1469) Autor': 1469,
	'Pius II (papież ; 1405-1464) Autor': 1464,
	'Herburt, Jan (post 1524-1577)': 1577,
	'Lubomlczyk, Seweryn (1532-1612)': 1612,
	'Ens, Gaspar (1570-1650) Autor': 1650,
	'Janthesius, Caspar (?-1644)': 1644,
	'Homann, Johann Baptist (1664-1724). Autor Wydawca': 1724,
	'Czaki, Franciszek Florian (?-1772)': 1772,
	'Tempesta, Antonio (1555-1630)': 1630,
	'Perelle, Nicolas (1631-1695)': 1695,
	'Jollain, Gérard (16..-1683). Rytownik': 1683,
}


@dataclass(frozen=True)
class CuratedBatch44Item:
	'''Curated upload specification for one Polona Batch 44 incunabulum, map, or master print.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH44_ITEMS: tuple[CuratedBatch44Item, ...] = (
	CuratedBatch44Item(
		seq=1,
		stem='Saint Bonaventure - Itinerarium mentis in Deum and Breviloquium (Cologne Arnold Ther Hoernen 1472 rubricated incunabulum opening leaf, Polona BJ St. Dr. Inc. 152)',
		description_en=(
			'Rubricated opening folio of Saint Bonaventure\'s (1221–1274) theological classics "Itinerarium mentis '
			'in Deum" and "Breviloquium", printed in Cologne by Arnold Ther Hoernen, ca. 1472; Jagiellonian Library, '
			'Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Bonaventura', 'Biblioteka Jagiellońska'),
		author_override='Saint Bonaventure (1221–1274); printer Arnold Ther Hoernen',
		date_override='1472',
	),
	CuratedBatch44Item(
		seq=2,
		stem='Pliny the Elder - Historia naturalis (Venice 1472 incunabulum edited by Giovanni Andrea Bussi with blue penwork initial, Polona BJ St. Dr. Inc. 815)',
		description_en=(
			'Monumental 1472 Venetian Roman-type incunabulum opening leaf with hand-drawn blue penwork initial of '
			'Pliny the Elder\'s (AD 23–79) "Historia naturalis" (edited by Giovanni Andrea Bussi), Venice, 1472; '
			'preserved in the Jagiellonian Library, Kraków.'
		),
		categories=('Incunabula', '15th-century books', 'Plinius Maior', 'Naturalis Historia', 'Biblioteka Jagiellońska'),
		author_override='Pliny the Elder (AD 23–79); editor Giovanni Andrea Bussi (1417–1475)',
		date_override='1472',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=3,
		stem='Johannes Kannemann - Passio Iesu Christi and Collectura (Cologne Johann Koelhoff the Elder ca. 1476 rubricated incunabulum opening leaf, Polona SD Inc.F.1237 adl.)',
		description_en=(
			'Rubricated Gothic-type opening leaf of Franciscan theologian Johannes Kannemann\'s (1400–1469) "Passio '
			'Iesu Christi necnon alius tractatus de Christi passione, sive Collectura", printed in Cologne by Johann '
			'Koelhoff the Elder, ca. 1476.'
		),
		categories=('Incunabula', '15th-century books'),
		author_override='Johannes Kannemann (1400–1469); printer Johann Koelhoff the Elder',
		date_override='ca. 1476',
	),
	CuratedBatch44Item(
		seq=4,
		stem='Pope Pius II (Aeneas Silvius Piccolomini) - Historia Bohemica (Basel Michael Furter ca. 1489 incunabulum title page, Polona SD Inc.Qu.374 adl.)',
		description_en=(
			'Incunabulum title page of Renaissance humanist Pope Pius II\'s (Aeneas Silvius Piccolomini, '
			'1405–1464) chronicle "Historia Bohemica" (History of Bohemia), printed in Basel by Michael Furter, '
			'ca. 1489.'
		),
		categories=('Incunabula', '15th-century books', 'Pius II', 'History of Bohemia'),
		author_override='Pope Pius II / Aeneas Silvius Piccolomini (1405–1464)',
		date_override='ca. 1489',
	),
	CuratedBatch44Item(
		seq=5,
		stem='Statuta provincialia Gnesnensia (Strasbourg Johann Pruss ca. 1489-1491 incunabulum title page with early Polish manuscript annotations, Polona SD Inc.Qu.365)',
		description_en=(
			'Title page with 16th-century manuscript provenance inscriptions of "Statuta provincialia Gnesnensia" '
			'(Provincial Statutes of the Archdiocese of Gniezno), printed in Strasbourg by Johann Prüss, ca. '
			'1489–1491.'
		),
		categories=('Incunabula', '15th-century books', 'Statutes'),
		date_override='ca. 1489–1491',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=8,
		stem='Jan Herburt - Statuta y przywileie koronne (Krakow Mikolaj Szarffenberger 1570 two-color Renaissance woodcut title spread, Polona SD.XVI.F.123 adl.)',
		description_en=(
			'Red-and-black Polish Renaissance woodcut title spread with the Crown Eagle and heraldic border from '
			'Polish jurist and historian Jan Herburt\'s (ca. 1524–1577) "Statuta y przywileie koronne z łacińskiego '
			'ięzyka na polskie przełożone", printed in Kraków by Mikołaj Szarffenberger, 1570.'
		),
		categories=('16th-century books', 'Jan Herburt', 'Statutes'),
		author_override='Jan Herburt (ca. 1524–1577)',
		date_override='1570',
	),
	CuratedBatch44Item(
		seq=11,
		stem='Seweryn Lubomlczyk - Theatrum seu potius Officina Concionatorum (Venice Pietro Dusinelli 1597 theological treatise title page, Polona Czartoryski 799 III Cim)',
		description_en=(
			'Title page of Polish Dominican theologian Seweryn Lubomlczyk\'s (1532–1612) "Theatrum seu potius '
			'Officina Concionatorum", printed in Venice by Pietro Dusinelli (Societas Minima), 1597; preserved in '
			'the Princes Czartoryski Library, Kraków.'
		),
		categories=('16th-century books', 'Czartoryski Library in Kraków'),
		author_override='Seweryn Lubomlczyk (1532–1612)',
		date_override='1597',
	),
	CuratedBatch44Item(
		seq=12,
		stem='Gaspar Ens - Deliciae Galliae sive itinerarium per universam Galliam (Cologne Wilhelm Lutzenkirchen 1609 travel guide title page, Polona SD XVII.2.1079 adl.)',
		description_en=(
			'Title page of German polymath Gaspar Ens\'s (1570–1650) early European guidebook "Deliciae Galliae '
			'sive itinerarium per universam Galliam", outlining routes from Paris to towns across France, printed in '
			'Cologne by Wilhelm Lutzenkirchen, 1609.'
		),
		categories=('17th-century books',),
		author_override='Gaspar Ens (1570–1650)',
		date_override='1609',
	),
	CuratedBatch44Item(
		seq=13,
		stem='Caspar Janthesius - Itinerarium (Stettin Nikolaus Bartholdi 1627 Pomeranian ornamental title page, Polona XVII.3.31824 adl.)',
		description_en=(
			'Ornamental typographic border title page of Pomeranian jurist Caspar Janthesius\'s (d. 1644) '
			'"Itinerarium", printed in Stettin (Szczecin) by Nikolaus Bartholdi, 1627.'
		),
		categories=('17th-century books',),
		author_override='Caspar Janthesius (d. 1644)',
		date_override='1627',
	),
	CuratedBatch44Item(
		seq=14,
		stem='Theatrum Chemicum Vol. 5 (Strasbourg Heirs of Eberhard Zetzner 1660 Renaissance alchemy encyclopedia title page, Polona SD XVII.3.12044 V)',
		description_en=(
			'Title page with emblematic woodcut printer\'s device from Volume 5 of the monumental Renaissance '
			'alchemical compendium "Theatrum chemicum praecipuos selectorum auctorum tractatus de chemiae et '
			'lapidis philosophici antiquitate", published in Strasbourg by the Heirs of Eberhard Zetzner, 1660.'
		),
		categories=('Theatrum Chemicum', 'Books about alchemy', '17th-century books'),
		date_override='1660',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=15,
		stem='Nicolaes Visscher - Theatrum illustrissimorum principum hujus temporis (Tooneel der vermaardste princen deses tydts), Amsterdam ca. 1670 title page (Polona A.678-G.XVII-IV-13)',
		description_en=(
			'Bilingual Latin–Dutch title page of "Theatrum illustrissimorum principum hujus temporis of Tooneel '
			'der vermaardste princen deses tydts" (Part 1), published in Amsterdam by Nicolaes Visscher, ca. 1670.'
		),
		categories=('17th-century books',),
		author_override='Nicolaes Visscher (Amsterdam, publisher)',
		date_override='ca. 1670',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=16,
		stem='Poloniae Regnum (1596 Venice Galignani hand-colored Renaissance miniature map of the Kingdom of Poland and Lithuania, Polona ZZK 30 201)',
		description_en=(
			'Hand-colored Renaissance Venetian copperplate map "Poloniae Regnum" depicting the Kingdom of Poland, '
			'Lithuania, Prussia, and Livonia, published in Venice by the Heirs of Simone Galignani, 1596.'
		),
		categories=('Old maps of Poland',),
		date_override='1596',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=17,
		stem='Matthaus Merian - Saxonia Superior cum Lusatia et Misnia (17th-century Frankfurt map of Upper Saxony, Lusatia and Meissen), 1633-1680 map (Polona ZZK 9 172)',
		description_en=(
			'17th-century German copperplate map "Saxonia Superior, cum Lusatia et Misnia" depicting Electoral '
			'Saxony, Meissen, and Lusatia, published in Frankfurt am Main by the Merian workshop, 1633–1680.'
		),
		categories=('Old maps of Saxony',),
		author_override='Matthäus Merian workshop (Frankfurt am Main)',
		date_override='1633–1680',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=18,
		stem='Daniel Sinapius - Ducatus in Silesia Inferiore Olsnensis Novissima Delineatio (1712 map of the Duchy of Oels with panoramic view of Olesnica), Breslau 1712 map (Polona ZZK 8 201)',
		description_en=(
			'Baroque Silesian map "Ducatus in Silesia Inferiore Olsnensis Novissima Delineatio" depicting the Duchy '
			'of Oels (Oleśnica) with a lower panoramic skyline vignette of Oleśnica, compiled by Daniel Sinapius and '
			'published in Breslau (Wrocław) by Christian Winckler, 1712.'
		),
		categories=('Old maps of Silesia',),
		author_override='Daniel Sinapius (fl. 1712)',
		date_override='1712',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=19,
		stem='Johann Baptist Homann - Regnorum Siciliae et Sardiniae nec non Melitae seu Maltae Insulae Nova Tabula (Hand-colored 1715 map of Sicily, Sardinia and Malta), Nuremberg 1715 map (Polona ZZK 2 148)',
		description_en=(
			'Hand-colored Baroque map "Regnorum Siciliae et Sardiniae nec non Melitae seu Maltae Insulae cum '
			'adiectis Italiae et Africae Litoribus Nova Tabula" depicting Sicily, Sardinia, Malta, and Valletta '
			'harbor inset, published in Nuremberg by Johann Baptist Homann (1664–1724), 1715.'
		),
		categories=('Old maps of Sicily', 'Old maps of Sardinia', 'Old maps of Malta', 'Maps by Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1715',
	),
	CuratedBatch44Item(
		seq=20,
		stem='Franciszek Florian Czaki - Tabula particularis praefecturae Scepusiensis (Large-scale ca. 1760 map of the Polish Starostwo of Spis and Zips in the Tatra foothills), ca. 1760 map (Polona ZZK 1 562)',
		description_en=(
			'Large-scale 18th-century copperplate map "Tabula particularis praefecturae Scepusiensis : seu illius '
			'partis Scepusii, quae Polonorum juris est... Spisz seu Starostwo Spiskie, Germanis vero Zips dicitur" '
			'compiled by Royal Cartographer Franciszek Florian Czaki (d. 1772) and dedicated to Heinrich von Brühl, '
			'ca. 1760.'
		),
		categories=('Spiš', 'Old maps of Slovakia', 'Old maps of Poland'),
		author_override='Franciszek Florian Czaki (d. 1772)',
		date_override='ca. 1760',
	),
	CuratedBatch44Item(
		seq=22,
		stem='Prussia and Polish Prussia (1787 British engraved map of East and West Prussia along the Baltic coast, Polona ZZK 22 799)',
		description_en=(
			'Late 18th-century British engraved map "Prussia and Polish Prussia" showing Danzig (Gdańsk), '
			'Königsberg, Elbing, Thorn (Toruń), and the Vistula and Pregel rivers, Great Britain, 1787.'
		),
		categories=('Old maps of Prussia', 'Old maps of Poland'),
		date_override='1787',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=23,
		stem='John Roberts - The Kingdom of Prussia and its newly incorporated province of Western Prussia with the territory of Dantzick, London Laurie and Whittle 1794 hand-colored map (Polona ZZK 25 054)',
		description_en=(
			'Large-format hand-colored British map "The Kingdom of Prussia : and its newly incorporated province of '
			'Polish Prussia now named Western Prussia with the territory of Dantzick" by John Roberts (fl. 1776–1794), '
			'published in London by Laurie & Whittle, 1794.'
		),
		categories=('Old maps of Prussia', 'Old maps of Poland'),
		author_override='John Roberts (fl. 1776–1794), published by Laurie & Whittle',
		date_override='1794',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=24,
		stem='Pieter Schenk Workshop - Delineationem Liberae in Silesia Dynastiae Drachenberg (Hand-colored 18th-century map of the Free Barony of Trachenberg / Zmigrod in Silesia), Amsterdam 1780-1800 map (Polona ZZK 7 943)',
		description_en=(
			'Hand-colored 18th-century Dutch regional map "Delineationem Liberae in Silesia Dynastiae Drachenberg" '
			'depicting the Free Barony of Trachenberg (Żmigród) in Lower Silesia, published in Amsterdam by Ex '
			'Officina Petri Schenkii, 1780–1800.'
		),
		categories=('Old maps of Silesia',),
		author_override='Ex Officina Petri Schenkii (Amsterdam)',
		date_override='1780–1800',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=26,
		stem='Robert Wilkinson - Prussia (1808 London hand-colored Napoleonic-era map of the Kingdom of Prussia, Polona ZZK 22 800)',
		description_en=(
			'Hand-colored early 19th-century British map "Prussia" showing East and West Prussia, Pomerania, '
			'Brandenburg, and Silesia, published in London by Robert Wilkinson, 1808.'
		),
		categories=('Old maps of Prussia',),
		author_override='Robert Wilkinson (London, publisher)',
		date_override='1808',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=27,
		stem='Antonio Tempesta - Illustration to Torquato Tasso Gerusalemme liberata Canto I, pre-1607 Italian wash drawing (Polona R.222)',
		description_en=(
			'Early Baroque Italian pen-and-wash drawing illustrating Canto I ("Argomento del canto primo della '
			'Gierusaleme liberata") of Torquato Tasso\'s epic poem "Jerusalem Delivered", by Florentine artist '
			'Antonio Tempesta (1555–1630), before 1607.'
		),
		categories=('Antonio Tempesta', 'Gerusalemme liberata'),
		use_artwork_template=True,
		author_override='Antonio Tempesta (1555–1630)',
		date_override='before 1607',
	),
	CuratedBatch44Item(
		seq=30,
		stem='Nicolas Perelle - View of El Escorial Royal Monastery and Sierra de Guadarrama in Spain, Paris Nicolas Langlois ca. 1681 etching (Polona A.613-G.XVII-II-11 adl. 18)',
		description_en=(
			'17th-century French landscape etching depicting the Royal Site of San Lorenzo de El Escorial set '
			'against the Sierra de Guadarrama mountains, etched by Nicolas Pérelle (1631–1695) and published in '
			'Paris by Nicolas Langlois, ca. 1681.'
		),
		categories=('El Escorial in art', 'Nicolas Pérelle'),
		use_artwork_template=True,
		author_override='Nicolas Pérelle (1631–1695)',
		date_override='ca. 1681',
	),
	CuratedBatch44Item(
		seq=31,
		stem='Gerard Jollain - Christ weeping over Jerusalem (Zal nad Jerozolima), pre-1683 French Baroque engraving (Polona G.22442-I)',
		description_en=(
			'17th-century French Baroque biblical engraving depicting Christ weeping over the walled city of '
			'Jerusalem ("Flevit super illam"), engraved by Gérard Jollain (d. 1683), not later than 1683.'
		),
		categories=('Jerusalem in art',),
		use_artwork_template=True,
		author_override='Gérard Jollain (d. 1683)',
		date_override='1683 (or earlier)',
	),
	CuratedBatch44Item(
		seq=33,
		stem='Milan architectural landmarks sheet - Ospedale Maggiore (Ca Granda), Columns of San Lorenzo, Palazzo Marino and San Fedele, pre-1738 Italian engravings (Polona G.32108-WAF.351)',
		description_en=(
			'Four-plate early 18th-century Milanese architectural engraving sheet depicting the facade of Ospedale '
			'Maggiore (Ca\' Granda), the Roman Columns of San Lorenzo, Palazzo Marino and San Fedele, and Santa '
			'Maria presso San Celso in Milan, not later than 1738.'
		),
		categories=('Ca\' Granda (Milan)',),
		use_artwork_template=True,
		date_override='1738 (or earlier)',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=35,
		stem='18th-century military engineering drawing - Cross-section of a siege artillery mortar on its carriage with octagonal platform plan, pre-1800 drawing (Polona R.4569-WAF.43)',
		description_en=(
			'18th-century technical military ink drawing showing a cross-section of a heavy siege mortar firing a '
			'fused bomb shell above an octagonal timber emplacement plan, before 1800.'
		),
		categories=('Artillery',),
		use_artwork_template=True,
		date_override='before 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=36,
		stem='Georg Balthasar Probst - Forum minus Divi Marci (Hand-colored 18th-century Augsburg vue d optique of the Piazzetta San Marco and Doge Palace in Venice), pre-1800 engraving (Polona G.9092-II)',
		description_en=(
			'Hand-colored 18th-century Augsburg optical-perspective print ("vue d\'optique") with quadrilingual '
			'Latin–French–Italian–German captions showing the Piazzetta di San Marco, Doge\'s Palace, and Biblioteca '
			'Marciana in Venice, published by Georg Balthasar Probst, before 1800.'
		),
		categories=('Piazza San Marco (Venice) in art',),
		use_artwork_template=True,
		author_override='Georg Balthasar Probst (1732–1801, publisher)',
		date_override='before 1800',
		allow_anonymous_override=True,
	),
	CuratedBatch44Item(
		seq=38,
		stem='P. Wurster - Panoramic view of Jerusalem from the Mount of Olives (Ierusalim), Stuttgart A. Schuler ca. 1850 lithograph (Polona T.VIII-1063)',
		description_en=(
			'Mid-19th-century tinted panoramic lithograph of the Old City of Jerusalem captioned in Cyrillic '
			'("Іерусалимъ"), engraved by P. Wurster and printed in Stuttgart by A. Schuler, ca. 1850; preserved in '
			'the Hieronim Łopaciński Public Library, Lublin.'
		),
		categories=('Jerusalem in art',),
		use_artwork_template=True,
		author_override='P. Wurster (19th-century engraver)',
		date_override='ca. 1850',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 44 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 44 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 44 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH44_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH44_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH44_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH44_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 44,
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
			f'UPLOADED [{order:02d}/{len(BATCH44_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 44,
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
		print(f'BATCH 44 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
