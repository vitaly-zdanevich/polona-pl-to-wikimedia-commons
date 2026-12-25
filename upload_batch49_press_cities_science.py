'''Create/link Wikidata-backed Commons category for Lech (1878-1879 Poznań periodical, Q11753441) and upload Polona.pl Batch 49 (26 museum-grade 1479-1878 incunabula, Renaissance science/astronomy/geography treatises, historic Polish 19th-century periodicals, and monumental 55-207 MP European architectural views: including 1479 Treviso Pliny the Elder Historia naturalis incunabulum, 1513 Kraków Jan Haller Michael of Breslau Introductorium Astronomiae, 1553 Kraków Adam Schröter Salinarum Vieliciensium on Wieliczka Salt Mine, 1543 Freiburg Heinrich Glarean De Geographia, 1554 Gilles Corrozet Icones mortis, 1590 Strasbourg Nicolaus Reusner Icones, 1620 Cologne Virgil Opera Omnia, 1687 Dillingen Ferdinand Verbiest Astronomia Europaea at Emperor Kangxi's Beijing court, 1696 Samuel Grosser Geographia, 1721 Sandomierz Gabriel Rzączyński Historia Naturalis Curiosa Regni Poloniae, six historic 1839-1878 Polish periodical front pages [Przyjaciel Ludu 1839 & 1843, Kurjer Warszawski 1871 x2, Lech 1878 No. 1 & No. 30], plus 125 MP Corvinus Naples, 124 MP 1733 Place royale de Berlin, 55 MP Setletzky Vienna gates, 73 MP 1753 Bartolomeo Rastrelli architectural site plan of the Fourth Winter Palace in Saint Petersburg, 1793 Daniel Chodowiecki St. Petersburg, 78 MP Johann Friedrich Jügel Konzerthaus Berlin, 207 MP 19th-c. Warsaw & Praga topographic plan, ca. 1850 Moscow Kremlin & Ivan the Great Bell Tower, and 70 MP 1850 Maksymilian Fajans portrait of Aleksander Przezdziecki) to Wikimedia Commons.

Saves deterministic upload receipts to `batch49_receipts.json` and skips any item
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
import wikidata_ops


Image.MAX_IMAGE_PIXELS = None
META_PATH = Path('downloads/batch49_press_cities_science/meta.json')
FULL_DIR = Path('downloads/batch49_full')
RECEIPTS_PATH = Path('batch49_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Pliniusz Starszy (23-79) Autor': 79,
	'Michael Wratislaviensis (ok. 1460-1534)': 1534,
	'Schrotter, Adam [1525-1572]': 1572,
	'Glarean, Heinrich (1488-1563)': 1563,
	'Corrozet, Gilles (1510-1568)': 1568,
	'Reusner, Nicolaus (1545-1602)': 1602,
	'Verbiest, Ferdinand (1623-1688)': 1688,
	'Grosser, Samuel (1664-1736) Autor': 1736,
	'Rzączyński, Gabriel (1664-1737)': 1737,
	'Corvinus, Johann August (1683-1738). Rytownik': 1738,
	'Setlezky, Balthazar Sigmund (1695-1774). Rytownik': 1774,
	'Rastrelli, Bartolomeo Francesco (ca 1700-1771). Rysunki': 1771,
	'Chodowiecki, Daniel (1726-1801). Rytownik': 1801,
	'Jügel, Johann Friedrich (1772-1833). Rytownik': 1833,
	'Fajans, Maksymilian (1827-1890). Rytownik': 1890,
}

LECH_CATEGORY = 'Lech (Poznań periodical)'
LECH_QID = 'Q11753441'


@dataclass(frozen=True)
class CuratedBatch49Item:
	'''Curated upload specification for one Polona Batch 49 book, periodical, or architectural view.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH49_ITEMS: tuple[CuratedBatch49Item, ...] = (
	CuratedBatch49Item(
		seq=1,
		stem='Pliny the Elder - Historia naturalis edited by Filippo Beroaldo (Treviso Michael Manzolus 1479 Roman-type incunabulum opening leaf, Polona SD Inc.F.1483)',
		description_en=(
			'Opening leaf of the 1479 Treviso Roman-type incunabulum edition of Pliny the Elder\'s (AD 23–79) '
			'"Historia naturalis", edited by Bolognese humanist Filippo Beroaldo (1453–1505) and printed by '
			'Michael Manzolus in Treviso, 1479.'
		),
		categories=('Incunabula', '15th-century books', 'Plinius Maior', 'Naturalis Historia'),
		author_override='Pliny the Elder (AD 23–79); editor Filippo Beroaldo (1453–1505)',
		date_override='1479',
	),
	CuratedBatch49Item(
		seq=2,
		stem='Michael of Breslau (Michal Falkener) - Introductorium Astronomiae Cracoviense Elucidans Almanach (Krakow Jan Haller 1513 title page with Polish-Lithuanian woodcut arms, Polona BJ St. Dr. Cim. 4022)',
		description_en=(
			'Title page featuring woodcut coats of arms of Poland, Lithuania, and the City of Kraków of Kraków '
			'University astronomer Michael of Breslau\'s (Michał Falkener / Michael Wratislaviensis, ca. '
			'1460–1534) "Introductorium Astronomiae Cracoviense Elucidans Almanach", printed in Kraków by Jan '
			'Haller, 1513; Jagiellonian Library, Kraków.'
		),
		categories=('16th-century books', 'Books about astronomy', 'Biblioteka Jagiellońska'),
		author_override='Michael of Breslau / Michał Falkener (ca. 1460–1534)',
		date_override='1513',
	),
	CuratedBatch49Item(
		seq=3,
		stem='Adam Schroter - Salinarum Vieliciensium Iucunda Ac Vera Descriptio (Krakow Lazarz Andrysowic 1553 Renaissance poem on the Wieliczka Salt Mine title page, Polona BJ St. Dr. Cim. 5001)',
		description_en=(
			'Title page of Silesian humanist Adam Schröter\'s (1525–1572) landmark Neo-Latin elegiac poem '
			'describing the Wieliczka Salt Mine ("Salinarum Vieliciensium Iucunda Ac Vera Descriptio"), printed '
			'in Kraków by Łazarz Andrysowic, 1553; Jagiellonian Library, Kraków.'
		),
		categories=('16th-century books', 'Wieliczka salt mine', 'Biblioteka Jagiellońska'),
		author_override='Adam Schröter (1525–1572)',
		date_override='1553',
	),
	CuratedBatch49Item(
		seq=4,
		stem='Heinrich Glarean - De Geographia Liber unus (Freiburg im Breisgau 1543 Renaissance geography textbook title page, Polona BK II 432)',
		description_en=(
			'Title page of Swiss Renaissance humanist and music theorist Heinrich Glarean\'s (1488–1563) popular '
			'geographical treatise "Henrici Glareani Helvetii, Poetae Laureati, De Geographia Liber unus", '
			'printed in Freiburg im Breisgau by Stephanus Melechus Gravius, 1543.'
		),
		categories=('16th-century books', 'Books about geography'),
		author_override='Heinrich Glarean (1488–1563)',
		date_override='1543',
	),
	CuratedBatch49Item(
		seq=5,
		stem='Gilles Corrozet - Icones mortis (Lyon Michel Dubois 1554 Dance of Death Latin edition title page, Polona SD XVI.O.4265)',
		description_en=(
			'Title page of the 1554 Latin edition of the famous Renaissance Dance of Death emblem book "Icones '
			'mortis" (originally composed by Gilles Corrozet, 1510–1568, after Hans Holbein the Younger, with '
			'Latin verses by Georg Aemilius), bearing false Basel imprint (printed in Lyon by Michel Dubois), '
			'1554.'
		),
		categories=('16th-century books', 'Gilles Corrozet'),
		author_override='Gilles Corrozet (1510–1568)',
		date_override='1554',
	),
	CuratedBatch49Item(
		seq=7,
		stem='Nicolaus Reusner - Icones sive Imagines virorum literis illustrium (Strasbourg Bernhard Jobin 1590 Renaissance architectural title page, Polona SD XVI.O.760)',
		description_en=(
			'Ornamental architectural woodcut title page of Silesian humanist Nicolaus Reusner\'s (1545–1602) '
			'celebrated woodcut portrait gallery of Renaissance scholars "Icones sive Imagines virorum literis '
			'illustrium", published in Strasbourg by Bernhard Jobin, 1590.'
		),
		categories=('16th-century books',),
		author_override='Nicolaus Reusner (1545–1602)',
		date_override='1590',
	),
	CuratedBatch49Item(
		seq=9,
		stem='Virgil - Publii Virgilii Maronis Opera Omnia (Cologne Peter Cholinus 1620 Baroque title page with woodcut device, Polona BJ Bien. A. IX. 6)',
		description_en=(
			'Title page with woodcut device of the 1620 Cologne scholarly edition of Virgil\'s (70–19 BC) "Opera '
			'Omnia", printed by Peter Cholinus, 1620; Jagiellonian Library, Kraków.'
		),
		categories=('17th-century books', 'Virgil', 'Biblioteka Jagiellońska'),
		author_override='Virgil (70–19 BC)',
		date_override='1620',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=10,
		stem='Ferdinand Verbiest - Astronomia Europaea sub Imperatore Tartaro Sinico Cam Hy (Dillingen 1687 first edition title page, Polona SD XVII.3.3205 adl.)',
		description_en=(
			'First edition title page of Flemish Jesuit astronomer Ferdinand Verbiest\'s (1623–1688) landmark '
			'account of Western astronomy and scientific instruments at the Beijing Imperial Observatory under '
			'the Kangxi Emperor, "Astronomia Europaea sub Imperatore Tartaro Sinico Cam Hy appellato ex umbra in '
			'lucem revocata", Dillingen: Johann Caspar Bencard, 1687.'
		),
		categories=('17th-century books', 'Ferdinand Verbiest', 'Books about astronomy'),
		author_override='Ferdinand Verbiest (1623–1688)',
		date_override='1687',
	),
	CuratedBatch49Item(
		seq=11,
		stem='Samuel Grosser - Otium Ulysseum Geographia Quadripartita (Frankfurt and Leipzig 1696 two-color Baroque title page, Polona SD XVII.4.3339)',
		description_en=(
			'Red-and-black Baroque title page of Silesian historian and Görlitz Gymnasium rector Samuel Grosser\'s '
			'(1664–1736) geographical manual "Otium Ulysseum studiosae juventutis, h. e. Geographia '
			'quadripartita", Frankfurt and Leipzig: Christoph Wohlfart, 1696.'
		),
		categories=('17th-century books', 'Books about geography'),
		author_override='Samuel Grosser (1664–1736)',
		date_override='1696',
	),
	CuratedBatch49Item(
		seq=12,
		stem='Gabriel Rzaczynski - Historia Naturalis Curiosa Regni Poloniae Magni Ducatus Litvaniae (Sandomierz Jesuit Press 1721 first edition title page, Polona SD XVIII.2.2908)',
		description_en=(
			'First edition title page of Jesuit naturalist Gabriel Rzączyński\'s (1664–1737) foundational natural '
			'history encyclopedia of Poland, Lithuania, and neighboring lands, "Historia Naturalis Curiosa Regni '
			'Poloniae, Magni Ducatus Litvaniae, Annexarumque Provinciarum", printed in Sandomierz at the Jesuit '
			'College Press, 1721.'
		),
		categories=('18th-century books',),
		author_override='Gabriel Rzączyński (1664–1737)',
		date_override='1721',
	),
	CuratedBatch49Item(
		seq=13,
		stem='Przyjaciel Ludu (Leszno 9 March 1839 Year 5 No. 36 illustrated Polish weekly front page, Polona 443 III czasop.)',
		description_en=(
			'Front page of the pioneering Polish illustrated cultural weekly "Przyjaciel Ludu" (Leszno: Ernest '
			'Günther), Year 5, No. 36, 9 March 1839, featuring a wood-engraved portrait.'
		),
		categories=('Przyjaciel Ludu', 'Newspapers of Poland'),
		date_override='1839-03-09',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=14,
		stem='Przyjaciel Ludu (Leszno 9 December 1843 Year 10 No. 24 illustrated Polish weekly front page, Polona 443 III czasop.)',
		description_en=(
			'Front page of the Polish illustrated cultural weekly "Przyjaciel Ludu" (Leszno: Ernest Günther), '
			'Year 10, No. 24, 9 December 1843, featuring an architectural monument wood engraving.'
		),
		categories=('Przyjaciel Ludu', 'Newspapers of Poland'),
		date_override='1843-12-09',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=17,
		stem='Kurjer Warszawski (Warsaw 24 October 1871 Year 51 No. 235 daily newspaper front page, Polona 508 III czasop.)',
		description_en=(
			'Front page of the leading 19th-century Warsaw daily newspaper "Kurjer Warszawski", Year 51, No. 235, '
			'Tuesday, 24 October 1871.'
		),
		categories=('Kurjer Warszawski', 'Newspapers of Warsaw', 'Newspapers of Poland'),
		date_override='1871-10-24',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=18,
		stem='Kurjer Warszawski (Warsaw 23 October 1871 Year 51 No. 234 daily newspaper front page, Polona 508 III czasop.)',
		description_en=(
			'Front page of the leading 19th-century Warsaw daily newspaper "Kurjer Warszawski", Year 51, No. 234, '
			'Monday, 23 October 1871.'
		),
		categories=('Kurjer Warszawski', 'Newspapers of Warsaw', 'Newspapers of Poland'),
		date_override='1871-10-23',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=21,
		stem='Lech Tygodnik Ilustrowany (Poznan Jozef Chociszewski 5 January 1878 Year 1 No. 1 inaugural issue front page, Polona 883 III czasop.)',
		description_en=(
			'Inaugural issue front page (Year 1, No. 1, 5 January 1878) of the Poznań illustrated cultural weekly '
			'"Lech. Tygodnik Ilustrowany", founded and edited by Józef Chociszewski, featuring a heraldic crowned '
			'eagle masthead.'
		),
		categories=(LECH_CATEGORY, 'Magazines of Poland', 'Newspapers in Polish'),
		date_override='1878-01-05',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=22,
		stem='Lech Tygodnik Ilustrowany (Poznan Jozef Chociszewski 27 July 1878 Year 1 No. 30 front page, Polona 883 III czasop.)',
		description_en=(
			'Front page of Year 1, No. 30 (27 July 1878) of the Poznań illustrated cultural weekly "Lech. Tygodnik '
			'Ilustrowany", edited by Józef Chociszewski.'
		),
		categories=(LECH_CATEGORY, 'Magazines of Poland', 'Newspapers in Polish'),
		date_override='1878-07-27',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=24,
		stem='Johann August Corvinus - Surrender of Naples (ca. 1715 125 MP Baroque copperplate allegory engraving, Polona G.32228-WAF.365)',
		description_en=(
			'Monumental 125 MP Baroque copperplate engraving depicting the Surrender of Naples ("Poddanie się '
			'Neapolu") framed by rich allegorical figures by Augsburg engraver Johann August Corvinus '
			'(1683–1738), ca. 1715.'
		),
		categories=('Johann August Corvinus', 'Naples in art'),
		use_artwork_template=True,
		author_override='Johann August Corvinus (1683–1738)',
		date_override='ca. 1715',
	),
	CuratedBatch49Item(
		seq=26,
		stem='Place royale de Berlin - Aerial view of the Berlin Palace and Schlossplatz (Augsburg Johann Georg Merz 1733 124 MP baroque panoramic engraving, Polona ZZK 12 157)',
		description_en=(
			'Monumental 124 MP 1733 Augsburg copperplate bird\'s-eye perspective of the Berlin Royal Palace '
			'("Berliner Schloss"), Schlossplatz, and Spree canals ("Place royale de Berlin"), published by Johann '
			'Georg Merz, 1733.'
		),
		categories=('Berlin Palace', 'Berlin in art', 'Views of Berlin'),
		use_artwork_template=True,
		date_override='1733',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=27,
		stem='Balthasar Sigmund Setletzky - Ornamental baroque wrought-iron palace gates (Augsburg Heirs of Jeremias Wolff 1736 55 MP architectural engraving, Polona G.31890-WAF.336)',
		description_en=(
			'Detailed 55 MP 1736 Augsburg architectural engraving of monumental baroque wrought-iron gates '
			'("Grilles de fer, situées aux 2 côtés du grand bâtiment") by Balthasar Sigmund Setletzky '
			'(1695–1774), published by the Heirs of Jeremias Wolff.'
		),
		categories=('Balthasar Sigmund Setletzky',),
		use_artwork_template=True,
		author_override='Balthasar Sigmund Setletzky (1695–1774)',
		date_override='1736',
	),
	CuratedBatch49Item(
		seq=28,
		stem='Francesco Bartolomeo Rastrelli - Architectural site plan of the Fourth Winter Palace in Saint Petersburg (1753 73 MP baroque architectural drawing, Polona R.5453-WAF.110)',
		description_en=(
			'Monumental 73 MP 1753 baroque architectural site plan of the Fourth Winter Palace and Palace Square '
			'in Saint Petersburg by Imperial Russian court architect Francesco Bartolomeo Rastrelli (ca. '
			'1700–1771); National Library of Poland (R.5453/WAF.110).'
		),
		categories=('Francesco Bartolomeo Rastrelli', 'Winter Palace', 'Saint Petersburg in art'),
		use_artwork_template=True,
		author_override='Francesco Bartolomeo Rastrelli (ca. 1700–1771)',
		date_override='1753',
	),
	CuratedBatch49Item(
		seq=30,
		stem='Daniel Chodowiecki - Festival scene in Saint Petersburg for Heinrich Friedrich von Storch Gemalde von St. Petersburg (1793 copperplate engraving, Polona G.13515-II)',
		description_en=(
			'1793 copperplate engraving depicting a popular festive gathering with wooden swings in 18th-century '
			'Saint Petersburg by Daniel Chodowiecki (1726–1801) for Heinrich Friedrich von Storch\'s "Gemälde '
			'von St. Petersburg".'
		),
		categories=('Daniel Chodowiecki', 'Saint Petersburg in art'),
		use_artwork_template=True,
		author_override='Daniel Chodowiecki (1726–1801)',
		date_override='1793',
	),
	CuratedBatch49Item(
		seq=31,
		stem='Johann Friedrich Jugel - Das neue Schauspielhaus in Berlin (Pre-1833 78 MP sepia aquatint of Schinkel Konzerthaus on Gendarmenmarkt, Polona G.35540-WAF.844)',
		description_en=(
			'Monumental 78 MP sepia aquatint engraving of Karl Friedrich Schinkel\'s neoclassical Royal Playhouse '
			'on Gendarmenmarkt ("Das neue Schauspielhaus in Berlin", today Konzerthaus Berlin) by Berlin engraver '
			'Johann Friedrich Jügel (1772–1833), before 1833.'
		),
		categories=('Konzerthaus Berlin', 'Berlin in art', 'Views of Berlin'),
		use_artwork_template=True,
		author_override='Johann Friedrich Jügel (1772–1833)',
		date_override='before 1833',
	),
	CuratedBatch49Item(
		seq=34,
		stem='Hand-colored 19th-century topographic map of Warsaw Praga and Kepa Saska (1801-1850 207 MP map, Polona G.873-Sz.)',
		description_en=(
			'Ultra-high-resolution 207 MP hand-colored early 19th-century engraved topographic plan of Warsaw, '
			'Praga, Kępa Saska, and the Vistula riverfront fortifications, 1801–1850.'
		),
		categories=('Old maps of Warsaw',),
		date_override='1801–1850',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=35,
		stem='Vue de Moscou prise de l Esplanade du Kremlin (1825-1850 19th-century panoramic print of Moscow from the Kremlin walls, Polona G.34561)',
		description_en=(
			'Mid-19th-century French panoramic print of Moscow viewed along the towers and crenelated ramparts '
			'of the Kremlin ("Vue de Moscou prise de l\'Esplanade du Kremlin"), 1825–1850.'
		),
		categories=('Moscow Kremlin in art',),
		use_artwork_template=True,
		date_override='1825–1850',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=36,
		stem='La Tour d Ivan Velikoi a Moscou (ca. 1850 19th-century lithograph of Cathedral Square and Ivan the Great Bell Tower in Moscow Kremlin, Polona G.4917-I)',
		description_en=(
			'Mid-19th-century lithographic view of Cathedral Square and the Ivan the Great Bell Tower in the '
			'Moscow Kremlin ("La Tour d\'Ivan Velikoi à Moscou"), ca. 1850.'
		),
		categories=('Moscow Kremlin in art', 'Ivan the Great Bell Tower in art'),
		use_artwork_template=True,
		date_override='ca. 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch49Item(
		seq=37,
		stem='Maksymilian Fajans - Portrait of Polish historian Aleksander Przezdziecki (Paris Lemercier 1850 70 MP lithograph, Polona G.409-Sz.)',
		description_en=(
			'High-resolution 70 MP 1850 lithographic portrait of Polish medievalist historian and publisher '
			'Aleksander Przezdziecki (1814–1871) by Maksymilian Fajans (1827–1890), printed in Paris by '
			'Lemercier.'
		),
		categories=('Maksymilian Fajans', 'Aleksander Przezdziecki'),
		use_artwork_template=True,
		author_override='Maksymilian Fajans (1827–1890)',
		date_override='1850',
	),
)


def ensure_lech_category() -> None:
	'''Create Commons Category:Lech (Poznań periodical) and link it to Wikidata Q11753441.'''
	import pywikibot
	commons = pywikibot.Site('commons', 'commons')
	commons.login()
	cat_page = pywikibot.Page(commons, f'Category:{LECH_CATEGORY}')
	if not cat_page.exists():
		cat_page.text = (
			'{{Wikidata Infobox}}\n\n'
			'[[Category:Magazines of Poland]]\n'
			'[[Category:Newspapers in Polish]]\n'
		)
		cat_page.save(
			summary=f'Create Wikidata-linked Commons category for Lech (Poznań 1878-1879 periodical, {LECH_QID})',
			minor=False,
		)
		print(f'CREATED Category:{LECH_CATEGORY}', flush=True)
	res = wikidata_ops.link_commons_category_to_wikidata(
		qid=LECH_QID,
		category_name=LECH_CATEGORY,
		summary=f'Link Commons category Category:{LECH_CATEGORY} (P373 + commonswiki sitelink)',
	)
	print(f'LINKED Category:{LECH_CATEGORY} <-> {LECH_QID} ({res})', flush=True)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 49 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 49 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Create/link Lech periodical category, download full-res Polona Batch 49 scans, and upload to Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	if not dry_run:
		ensure_lech_category()

	for order, item in enumerate(BATCH49_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH49_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH49_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH49_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 49,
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
			f'UPLOADED [{order:02d}/{len(BATCH49_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		if item.seq == 21:
			wikidata_ops.add_image_to_wikidata_item(
				qid=LECH_QID,
				commons_filename=uploaded['title'],
				source_url=rec.page_url(item.page_index),
				summary='Add P18 inaugural issue front page (5 January 1878) of Lech (Poznań weekly) from Polona.pl',
			)
			print(f'LINKED P18 {LECH_QID} <- {uploaded["title"]}', flush=True)
		receipts.append({
			'batch': 49,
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
		print(f'BATCH 49 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
