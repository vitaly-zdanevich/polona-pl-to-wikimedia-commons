'''Download full-resolution IIIF scans and upload Polona.pl Batch 38 (29 historic European city views, scholar portraits, Teofil Kwiatkowski Marseille watercolors, and monumental 1641-1821 cartography: including 1641 Gerardus Mercator Transylvania, 1660 Tournai star-fortress plan, three 381-387 MP 1692 Sanson/Jaillot maps of Flanders, Germany, and Namur, 1712 309 MP War of the Spanish Succession Bavaria/Austria/Tirol map, 1731 Homann Lower Danube, 1733 219 MP Homann Heirs South India and Ceylon, 1782 276 MP Jean de Beaurain Battle of Entzheim plan, 1821 368 MP Napoleonic Wars map, plus 1739 Basel, 1750 Florence, 1840-1850 Marseille, 1850-1855 Torun, 1855-1871 Strasbourg, and Madrid engravings) to Wikimedia Commons.

Saves deterministic upload receipts to `batch38_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch38_cities_ports_atlases/meta.json')
FULL_DIR = Path('downloads/batch38_full')
RECEIPTS_PATH = Path('batch38_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bernigeroth, Johann Martin (1713-1767). Rytownik': 1767,
	'Sysang, Johann Christoph (1703-1757). Rytownik': 1757,
	'Kwiatkowski, Teofil (1809-1891)': 1891,
	'Audibran, François Adolphe (1810-1865). Rytownik': 1865,
	'Willmann, Edouard (1820-1877\u200f) Rytownik': 1877,
	'Kurz, Georg Michael (1815-1883) Rytownik': 1883,
	'Girardet, Paul (1821-1893). Rytownik': 1893,
	'Willmore, James Tibbetts (1800-1863) Rytownik': 1863,
	'Hoffmeister, Christian (1818-1871) Rytownik': 1871,
	'Mercator, Gerard (1512-1594)': 1594,
	'Sanson, Guillaume (1633-1703)': 1703,
	'Sanson, Nicolas (1600-1667)': 1667,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Beaurain, Jean (1696-1771). Autor Wydawca': 1771,
}


@dataclass(frozen=True)
class CuratedBatch38Item:
	'''Curated upload specification for one Polona Batch 38 city view, portrait, watercolor, or historic map.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH38_ITEMS: tuple[CuratedBatch38Item, ...] = (
	CuratedBatch38Item(
		seq=1,
		stem='Panoramic view of Basel on the Rhine (Basel), Amsterdam Henri du Sauzet ca. 1739 copperplate engraving (Polona ZZK 3 270)',
		description_en=(
			'18th-century panoramic copperplate view of Basel along the Rhine with Basel Minster spires, fortifications, '
			'and rural foreground figures, published in Amsterdam by Henri du Sauzet, 1618–1739.'
		),
		categories=('Basel in art',),
		author_override='Henri du Sauzet (Amsterdam, publisher)',
		date_override='before 1739',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=2,
		stem='Johann Martin Bernigeroth - Portrait of Italian scholar and Abbot Giovanni Crisostomo Trombelli of Bologna, pre-1748 engraving (Polona G.30373-WAF.165)',
		description_en=(
			'18th-century engraved oval portrait of Italian philologist and Bologna Abbot General Giovanni Crisostomo '
			'Trombelli (1697–1784) ("Io. Chrysost. Trombelli, abbas bononiensis") by Leipzig engraver Johann Martin '
			'Bernigeroth (1713–1767), not after 1748.'
		),
		categories=('Giovanni Crisostomo Trombelli', 'Johann Martin Bernigeroth'),
		use_artwork_template=True,
		author_override='Johann Martin Bernigeroth (1713–1767)',
		date_override='not after 1748',
	),
	CuratedBatch38Item(
		seq=3,
		stem='Panoramic view of Florence with Palazzo Vecchio and Ponte Santa Trinita across the Arno, ca. 1750 copperplate engraving (Polona G.11692-I)',
		description_en=(
			'18th-century panoramic copperplate engraving of Florence across the Arno River showing Ponte Santa '
			'Trinita and the tower of Palazzo Vecchio on the skyline, ca. 1750.'
		),
		categories=('Florence in art',),
		use_artwork_template=True,
		author_override='Anonymous engraver (ca. 1750)',
		date_override='ca. 1750',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=4,
		stem='Johann Christoph Sysang - Portrait of Italian lexicographer and Padua professor Jacopo Facciolati, pre-1750 engraving (Polona G.30375-WAF.165)',
		description_en=(
			'18th-century engraved portrait of Italian Latin lexicographer and University of Padua professor Jacopo '
			'Facciolati (1682–1769) ("Jacob Facciolati, professor der schönen Wissenschafften zu Padua") by Leipzig '
			'engraver Johann Christoph Sysang (1703–1757), not after 1750.'
		),
		categories=('Jacopo Facciolati', 'Johann Christoph Sysang'),
		use_artwork_template=True,
		author_override='Johann Christoph Sysang (1703–1757)',
		date_override='not after 1750',
	),
	CuratedBatch38Item(
		seq=5,
		stem='Alexandre Lacauchie - Traditional folk costumes of the Canton of Basel (Costumes du Canton de Bale), 1834 lithograph (Polona G.30857-WAF.217)',
		description_en=(
			'1834 ethnographic lithograph depicting traditional Swiss regional dress of the Canton of Basel '
			'("Costumes du Canton de Bâle"), drawn on stone by French artist Alexandre Lacauchie.'
		),
		categories=('Traditional clothing of Switzerland', 'Alexandre Lacauchie', 'Basel in art'),
		use_artwork_template=True,
		author_override='Alexandre Lacauchie (active 1830–1860)',
		date_override='1834',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=6,
		stem='Teofil Kwiatkowski - Figure beside a well in Marseille (Postac przy studni motyw z Marsylii), ca. 1840 watercolor study (Polona R.21488-III)',
		description_en=(
			'Original ca. 1840 graphite and watercolor figure study of a woman leaning beside a stone well in '
			'Marseille ("Postać przy studni - motyw z Marsylii") by Polish Romantic painter Teofil Kwiatkowski (1809–1891).'
		),
		categories=('Teofil Kwiatkowski', 'Marseille in art'),
		use_artwork_template=True,
		author_override='Teofil Kwiatkowski (1809–1891)',
		date_override='ca. 1840',
	),
	CuratedBatch38Item(
		seq=7,
		stem='Teofil Kwiatkowski - Harbor sketches of steamship and sailing vessels in the Port of Marseille (Szkice z portu w Marsylii), ca. 1840 watercolor drawing (Polona R.21598-III)',
		description_en=(
			'Original ca. 1840 watercolor and pencil maritime sketch depicting a smoking steamship dock and rigged '
			'sailing ships in the Port of Marseille ("Szkice z portu w Marsylii") by Teofil Kwiatkowski (1809–1891).'
		),
		categories=('Teofil Kwiatkowski', 'Marseille in art'),
		use_artwork_template=True,
		author_override='Teofil Kwiatkowski (1809–1891)',
		date_override='ca. 1840',
	),
	CuratedBatch38Item(
		seq=8,
		stem='Ignazio Buonajuti - Portrait of Renaissance ruler Giovanni II Bentivoglio of Bologna, pre-1842 engraving (Polona G.30678-WAF.203)',
		description_en=(
			'Early 19th-century portrait engraving of Renaissance Lord of Bologna Giovanni II Bentivoglio (1443–1508) '
			'by Italian engraver Ignazio Buonajuti, not after 1842.'
		),
		categories=('Giovanni II Bentivoglio',),
		use_artwork_template=True,
		author_override='Ignazio Buonajuti (active first half of 19th century)',
		date_override='not after 1842',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=11,
		stem='View of Padua churches and hills (Widok Padwy), 1847 Italian etching (Polona G.50465-II)',
		description_en=(
			'Mid-19th-century architectural vignette etching depicting historic bell towers and buildings in Padua, '
			'Italy ("Widok Padwy"), 1847.'
		),
		categories=('Padua in art',),
		use_artwork_template=True,
		author_override='Anonymous engraver (1847)',
		date_override='1847',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=13,
		stem='View of Torun (Thorn) across the Vistula River, ca. 1850 lithograph (Polona Teka 1-18)',
		description_en=(
			'Mid-19th-century lithograph depicting the historic skyline and Vistula riverfront of Toruń ("Thorn"), '
			'ca. 1850.'
		),
		categories=('Toruń in art',),
		author_override='Anonymous lithographer (ca. 1850)',
		date_override='ca. 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=14,
		stem='Hotel des Trois Rois on Place aux Fleurs in Basel (Hotel des Trois Rois, Place aux Fleurs a Basle), Basel Hasler and Cie pre-1850 lithograph (Polona G.11985-I)',
		description_en=(
			'Pre-1850 architectural lithograph depicting the historic Hotel des Trois Rois facing Place aux Fleurs '
			'in Basel with carriages and pedestrians, published by Lith. de Hasler & Cie, Basel.'
		),
		categories=('Basel in art',),
		author_override='Hasler & Cie (Basel, lithographer)',
		date_override='before 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=15,
		stem='Francois Adolphe Audibran - Napoleon before Madrid in December 1808 (Napoleon devant Madrid), ca. 1850 engraving (Polona G.49063-II)',
		description_en=(
			'19th-century historical steel engraving depicting Emperor Napoleon Bonaparte receiving the Spanish '
			'delegation during the capitulation of Madrid in December 1808 ("Napoléon devant Madrid"), engraved by '
			'François Adolphe Audibran (1810–1865), ca. 1850.'
		),
		categories=('Napoleon I of France in art', 'Peninsular War', 'Madrid in art'),
		use_artwork_template=True,
		author_override='François Adolphe Audibran (1810–1865)',
		date_override='ca. 1850',
	),
	CuratedBatch38Item(
		seq=17,
		stem='Teofil Kwiatkowski - Sailors working on the docks of Marseille (Marynarze przy pracy szkice z Marsylii), ca. 1850 watercolor figure sketches (Polona R.21510-III)',
		description_en=(
			'Original ca. 1850 watercolor and pencil sketch sheet depicting Mediterranean sailors and dockworkers '
			'in Phrygian caps working in Marseille ("Marynarze przy pracy - szkice z Marsylii") by Teofil Kwiatkowski '
			'(1809–1891).'
		),
		categories=('Teofil Kwiatkowski', 'Marseille in art'),
		use_artwork_template=True,
		author_override='Teofil Kwiatkowski (1809–1891)',
		date_override='ca. 1850',
	),
	CuratedBatch38Item(
		seq=18,
		stem='Edouard Willmann - St. Thomas Bridge and Strasbourg Cathedral spire (Die St. Thomas Brucke zu Strasburg), Darmstadt G. G. Lange 1855 steel engraving (Polona T.VIII-688)',
		description_en=(
			'1855 architectural steel engraving "Die St. Thomas Brücke zu Strasburg" overlooking the Ill River, '
			'Pont Saint-Thomas, and Strasbourg Cathedral spire, engraved by Édouard Willmann (1820–1877) and '
			'published by G. G. Lange in Darmstadt.'
		),
		categories=('Strasbourg in art',),
		use_artwork_template=True,
		author_override='Édouard Willmann (1820–1877)',
		date_override='1855',
	),
	CuratedBatch38Item(
		seq=19,
		stem='Conrad Anton Mann - Panorama of Torun (Thorn) and the timber bridge across the Vistula, Marienwerder C. G. Kanter 1855 lithograph (Polona Teka 1-39)',
		description_en=(
			'1855 panoramic lithograph of Toruń ("Thorn") showing the medieval city walls, Gothic church towers, '
			'and Vistula River bridge, by Conrad Anton Mann, printed by C. G. Kanter in Kwidzyn (Marienwerder).'
		),
		categories=('Toruń in art',),
		author_override='Conrad Anton Mann (active mid-19th century)',
		date_override='1855',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=20,
		stem='Georg Michael Kurz - Strasbourg Municipal Theatre on Place Broglie (Das Theater zu Strasburg), Darmstadt G. G. Lange 1855 steel engraving (Polona T.VIII-687)',
		description_en=(
			'1855 architectural steel engraving "Das Theater zu Strasburg" depicting the Neoclassical Strasbourg '
			'Municipal Theatre (now Opéra national du Rhin) on Place Broglie, engraved by Georg Michael Kurz '
			'(1815–1883) and published by G. G. Lange in Darmstadt.'
		),
		categories=('Opéra national du Rhin', 'Strasbourg in art', 'Georg Michael Kurz'),
		use_artwork_template=True,
		author_override='Georg Michael Kurz (1815–1883)',
		date_override='1855',
	),
	CuratedBatch38Item(
		seq=23,
		stem='Paul Girardet - Insurrection in Madrid on 2 May 1808 (Insurrection a Madrid 2 Mai 1808), ca. 1846-1862 steel engraving (Polona G.7478-I)',
		description_en=(
			'19th-century historical steel engraving depicting street fighting during the Dos de Mayo Uprising '
			'in Madrid ("Insurrection à Madrid, 2 Mai 1808"), engraved by Paul Girardet (1821–1893), 1846–1862.'
		),
		categories=('Dos de Mayo Uprising', 'Peninsular War', 'Paul Girardet'),
		use_artwork_template=True,
		author_override='Paul Girardet (1821–1893)',
		date_override='1846–1862',
	),
	CuratedBatch38Item(
		seq=24,
		stem='James Tibbits Willmore - King Charles I and Edward Hyde, Earl of Clarendon, at Oxford (Oxford Charles 1er et Hyde), pre-1863 steel engraving (Polona T.XI-801)',
		description_en=(
			'Victorian historical steel engraving "Oxford. Charles 1er. et Hyde. (Clarendon)" depicting King Charles I '
			'of England conferring with statesman Edward Hyde at Oxford during the English Civil War, engraved by '
			'James Tibbits Willmore (1800–1863), before 1863.'
		),
		categories=('Charles I of England in art', 'James Tibbits Willmore'),
		use_artwork_template=True,
		author_override='James Tibbits Willmore (1800–1863)',
		date_override='not after 1863',
	),
	CuratedBatch38Item(
		seq=26,
		stem='Christian Hoffmeister - Baroque mausoleum of Marshal Maurice de Saxe in St. Thomas Church, Strasbourg, pre-1871 steel engraving (Polona T.VIII-642)',
		description_en=(
			'19th-century steel engraving "Denkmal des Marschalls von Sachsen in der St. Thomas Kirche in Strasburg" '
			'depicting Jean-Baptiste Pigalle\'s monumental Baroque tomb of Marshal Maurice de Saxe in St. Thomas '
			'Church, Strasbourg, engraved by Christian Hoffmeister (1818–1871), not after 1871.'
		),
		categories=('Maurice de Saxe', 'Strasbourg in art', 'Christian Hoffmeister'),
		use_artwork_template=True,
		author_override='Christian Hoffmeister (1818–1871)',
		date_override='not after 1871',
	),
	CuratedBatch38Item(
		seq=28,
		stem='Gerardus Mercator and Henricus Hondius - Transylvania Sibenburgen (17th-century map of Transylvania), Amsterdam 1641 map (Polona ZZK 9 162)',
		description_en=(
			'17th-century copperplate map "Transylvania = Sibenburgen" by Gerardus Mercator (1512–1594), published '
			'in Amsterdam by Henricus Hondius, 1641.'
		),
		categories=('Old maps of Transylvania', 'Gerardus Mercator'),
		author_override='Gerardus Mercator (1512–1594); Henricus Hondius',
		date_override='1641',
	),
	CuratedBatch38Item(
		seq=29,
		stem='Fortified star-bastion city plan of Tournai (Tournay v. Doornick), Amsterdam ca. 1635-1660 copperplate plan (Polona ZZK 16 774)',
		description_en=(
			'17th-century Dutch copperplate urban plan of Tournai ("Tovrnay, v. Doornick") showing the Scheldt River, '
			'cathedral, street grid, and bastion fortifications with numbered legend, Amsterdam, 1635–1660.'
		),
		categories=('Old maps of Tournai',),
		author_override='Anonymous Dutch cartographer (1635–1660)',
		date_override='1635–1660',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=30,
		stem='Guillaume Sanson and Alexis-Hubert Jaillot - Le Comte de Flandre (Large-format 1692 map of Flanders, Bruges and Pays de Waes), Paris 1692 map (Polona ZZK 7 932)',
		description_en=(
			'Monumental 1692 French royal map "Le comté de Flandre divisé en ses chastellenies, et baillages, &c. : '
			'le Franc de Bruges et le Pays de Waes" by Guillaume Sanson (1633–1703), published in Paris by '
			'Alexis-Hubert Jaillot.'
		),
		categories=('Old maps of Flanders', 'Guillaume Sanson'),
		author_override='Guillaume Sanson (1633–1703); Alexis-Hubert Jaillot',
		date_override='1692',
	),
	CuratedBatch38Item(
		seq=32,
		stem='Nicolas Sanson and Alexis-Hubert Jaillot - L Empire d Allemagne (Large-format 1692 hand-colored map of the Holy Roman Empire), Paris 1692 map (Polona ZZK 8 090)',
		description_en=(
			'Monumental 1692 French copperplate map of the Holy Roman Empire "L\'empire d\'Allemagne, distingué '
			'suivant l\'étendüe de tous les Estats, principautés et souverainetés" by Nicolas Sanson (1600–1667), '
			'published in Paris by Alexis-Hubert Jaillot.'
		),
		categories=('Old maps of Germany', 'Nicolas Sanson'),
		author_override='Nicolas Sanson (1600–1667); Alexis-Hubert Jaillot',
		date_override='1692',
	),
	CuratedBatch38Item(
		seq=33,
		stem='Guillaume Sanson and Alexis-Hubert Jaillot - Comte de Namur (Large-format 1692 military map of the County of Namur), Paris 1692 map (Polona ZZK 7 929)',
		description_en=(
			'Monumental 1692 French military map "Comté de Namur : dressé sur les memoires les plus nouveaux : '
			'presenté a Sa Majesté pour le service de ses troupes" by Guillaume Sanson (1633–1703), published in '
			'Paris by Alexis-Hubert Jaillot.'
		),
		categories=('Old maps of Namur (province)', 'Guillaume Sanson'),
		author_override='Guillaume Sanson (1633–1703); Alexis-Hubert Jaillot',
		date_override='1692',
	),
	CuratedBatch38Item(
		seq=34,
		stem='Pierre Mortier - Theatre de la guerre en Austriche, Baviere, Souabe et le Tirol (War of the Spanish Succession campaign map), Amsterdam pre-1712 map (Polona ZZK 21 958)',
		description_en=(
			'Large-scale War of the Spanish Succession theatre map "Theatre de la guerre en Austriche, Baviere, '
			'Souabe, le Tirol et le pays aux environs" published in Amsterdam by Pierre Mortier (1661–1711), '
			'before 1712.'
		),
		categories=('Old maps of Bavaria', 'Old maps of Austria'),
		author_override='Pierre Mortier (1661–1711, publisher)',
		date_override='before 1712',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=37,
		stem='Johann Baptist Homann - Danubii fluminis pars infima (Hand-colored map of the Lower Danube, Wallachia, Moldavia, Transylvania, Bulgaria and Black Sea), Nuremberg 1731 map (Polona ZZK 9 314)',
		description_en=(
			'Hand-colored 18th-century map of the Lower Danube from Belgrade to the Black Sea and Constantinople '
			'"Danubii fluminis pars infima : in qua Transylvania, Walachia, Moldavia, Bulgaria, Servia, Romania '
			'et Bessarabia" by Johann Baptist Homann (1664–1724), Nuremberg, 1731.'
		),
		categories=('Old maps of the Danube', 'Old maps of Transylvania', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1731',
	),
	CuratedBatch38Item(
		seq=38,
		stem='Homann Heirs - Peninsula Indiae citra Gangem (Hand-colored 1733 map of Southern India, Malabar and Coromandel Coasts, and Ceylon), Nuremberg 1733 map (Polona ZZK 9 555)',
		description_en=(
			'Hand-colored 1733 map of Peninsular India and Sri Lanka "Peninsula Indiae citra Gangem, hoc est Orae '
			'celeberrimae Malabar & Coromandel Cum adjacente Insula non minus celebratissima Ceylon", published by '
			'Homann Heirs in Nuremberg, 1733.'
		),
		categories=('Old maps of India', 'Old maps of Sri Lanka'),
		author_override='Homann Heirs (Nuremberg)',
		date_override='1733',
		allow_anonymous_override=True,
	),
	CuratedBatch38Item(
		seq=43,
		stem='Jean de Beaurain - Bataille d Entzheim pres de Strasbourg (1674 Battle of Entzheim tactical military map), Paris 1782 engraving (Polona ZZK 143)',
		description_en=(
			'Large-scale tactical military battle plan "Bataille d\'Entzheim près de Strasbourg : gagnée le 4 '
			'd\'Octobre 1674 par l\'armée Française aux ordres du Maréchal de Turenne" by Royal Geographer Chevalier '
			'Jean de Beaurain (1696–1771), Paris, 1782.'
		),
		categories=('Battle of Entzheim', 'Jean de Beaurain', 'Old maps of Strasbourg'),
		author_override='Jean de Beaurain (1696–1771)',
		date_override='1782',
	),
	CuratedBatch38Item(
		seq=44,
		stem='C. L. F. Panckoucke - Carte generale des victoires et conquetes des Francais de 1792 a 1815 (Pan-European Napoleonic campaigns map), Paris 1815-1821 map (Polona ZZK 8 680)',
		description_en=(
			'Large-format French Revolutionary and Napoleonic Wars campaign map "Carte générale des victoires et '
			'conquetes des français de 1792–1815" spanning Europe, Egypt, and Syria, published in Paris by Charles '
			'Louis Fleury Panckoucke, 1815–1821.'
		),
		categories=('Maps of the Napoleonic Wars',),
		author_override='Charles Louis Fleury Panckoucke (1780–1844, publisher)',
		date_override='1815–1821',
		allow_anonymous_override=True,
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load previously recorded Batch 38 upload receipts if present.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically persist Batch 38 upload receipts to disk.'''
	tmp = RECEIPTS_PATH.with_suffix('.tmp')
	tmp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	tmp.replace(RECEIPTS_PATH)


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 38 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH38_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH38_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH38_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH38_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 38,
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
			f'UPLOADED [{order:02d}/{len(BATCH38_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 38,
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
		print(f'BATCH 38 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
