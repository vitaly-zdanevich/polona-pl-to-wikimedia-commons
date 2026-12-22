'''Download full-resolution IIIF scans and upload Polona.pl Batch 29 (27 Old Master engravings, etchings, drawings, and historic Atlantic/North American cartography: Jacques Callot 1629-1631 x3, Canaletto/Rooker 1750 Thames & 1773 Venice, Claude Lorrain via Volpato/Caracciolo, Lucas Cranach, William Hogarth 1753 Analysis of Beauty Plate I & 1763 satire, Hans Holbein Edward VI & Erasmus, 1693 Ioannes Loots hand-colored West Indische Paskaert nautical chart, Gilles Rousselet 1677 after Poussin x2, Michal Plonski 1802 after Rembrandt, Gaspard Duchange 1710 after Rubens Marie de Medici cycle, 1756 Homann Heirs North America / Quebec / Louisbourg / Halifax map, Giandomenico Tiepolo 1753-1757 etchings x2, Giambattista Tiepolo original pre-1770 wash drawing, and Antoine Watteau via Caylus and Charles Chaplin) to Wikimedia Commons.

Saves deterministic upload receipts to `batch29_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch29_oldmasters_world/meta.json')
FULL_DIR = Path('downloads/batch29_full')
RECEIPTS_PATH = Path('batch29_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Callot, Jacques (1592-1635)': 1635,
	'Rooker, Edward (ca 1712-1774)': 1774,
	'Canaletto (1697-1768)': 1768,
	'Volpato, Giovanni (1733-1803) Rytownik': 1803,
	'Caracciolo, Ludovico (1761-1842) Rytownik': 1842,
	'Nargeot, Jean-Denis (1795-ok. 1865). Rytownik': 1865,
	'Cranach, Lucas (1472-1553)': 1553,
	'Rossmässler, Friedrich (1775-1858) Rytownik': 1858,
	'Hogarth, William (1697-1764). Rytownik': 1764,
	'Basan, Pierre-François (1723-1797) Rytownik': 1797,
	'Flipart, Jean-Jacques (1719-1782). Rytownik': 1782,
	'Joubert, Ferdinand Jean (1810-1884?). Rytownik': 1884,
	'Rousselet, Gilles (1610-1686). Rytownik': 1686,
	'Płoński, Michał (1778-1812). Rytownik': 1812,
	'Duchange, Gaspard (1662-1757). Rytownik': 1757,
	'Tiepolo, Giandomenico (1727-1804). Rytownik': 1804,
	'Tiepolo, Giandomenico (1727-1804) Rytownik': 1804,
	'Tiepolo, Giambattista (1696-1770). Rysunki': 1770,
	'Caylus, Anne Claude Philippe de Pestels de Lévis de Tubières-Grimoard (1692-1765). Rytownik': 1765,
	'Chaplin, Charles (1825-1891). Rytownik': 1891,
}


@dataclass(frozen=True)
class CuratedBatch29Item:
	'''Curated upload specification for one Polona Batch 29 Old Master print, drawing, or map.'''

	seq: int  # 1-based seq in downloads/batch29_oldmasters_world/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = True
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH29_ITEMS: tuple[CuratedBatch29Item, ...] = (
	CuratedBatch29Item(
		seq=1,
		stem='Jacques Callot - The Assumption of the Virgin (L Assomption), ca. 1622-1629 etching (Polona G.2391-Sz.)',
		description_en=(
			'Seventeenth-century Baroque religious etching by French master printmaker Jacques Callot (1592–1635) '
			'depicting the Assumption of the Virgin surrounded by angels above the apostles gathered at the empty '
			'tomb, 1622–1629.'
		),
		categories=('Jacques Callot', '17th-century engravings'),
		author_override='Jacques Callot (1592–1635)',
		date_override='1622–1629',
	),
	CuratedBatch29Item(
		seq=2,
		stem='Jacques Callot - Christ the Savior (Le Sauveur) from Les Grands Apotres, Paris Israel Henriet 1631 etching (Polona G.2470-Sz.)',
		description_en=(
			'Original 1631 etching of Christ the Savior ("Le Sauveur") from the celebrated series "Les Grands '
			'Apôtres" by Jacques Callot (1592–1635), published in Paris by Israël Henriet.'
		),
		categories=('Jacques Callot', '17th-century engravings'),
		author_override='Jacques Callot (1592–1635)',
		date_override='1631',
	),
	CuratedBatch29Item(
		seq=3,
		stem='Jacques Callot - Saint Bartholomew (Saint Barthelemy) from Les Grands Apotres, Paris Israel Henriet 1631 etching (Polona G.2480-Sz.)',
		description_en=(
			'Original 1631 etching of Saint Bartholomew ("Saint Barthélemy") from "Les Grands Apôtres" by Jacques '
			'Callot (1592–1635), published in Paris by Israël Henriet.'
		),
		categories=('Jacques Callot', '17th-century engravings'),
		author_override='Jacques Callot (1592–1635)',
		date_override='1631',
	),
	CuratedBatch29Item(
		seq=4,
		stem='Edward Rooker after Canaletto - A View from Somerset Gardens to London Bridge, London Robert Sayer 1 August 1750 engraving (Polona G.14564-Sz.)',
		description_en=(
			'Large 18th-century topographical copperplate engraving by Edward Rooker (c. 1712–1774) after Canaletto '
			'(1697–1768), published in London by Robert Sayer on 1 August 1750, showing the sweeping bend of the '
			'River Thames from Somerset Gardens past St Paul\'s Cathedral toward London Bridge.'
		),
		categories=('Canaletto', 'Edward Rooker', 'London in art', 'River Thames in art', '18th-century engravings'),
		author_override='Edward Rooker (c. 1712–1774) after Canaletto (1697–1768)',
		date_override='1 August 1750',
	),
	CuratedBatch29Item(
		seq=6,
		stem='Canaletto and Antonio Visentini - Urbis Venetiarum prospectus celebriores (38 Venice views title page), Venice Ludovico Furlanetto 1773 (Polona A.856-G.XVIII-IV-60)',
		description_en=(
			'Two-color red-and-black letterpress title page of "Urbis Venetiarum prospectus celebriores ex Antonii '
			'Canal tabulis XXXVIII aere expressi ab Antonio Visentini", published in Venice by Ludovico Furlanetto, 1773.'
		),
		categories=('Canaletto',),
		use_artwork_template=False,
		author_override='Canaletto (1697–1768) and Antonio Visentini (1688–1782)',
		date_override='1773',
	),
	CuratedBatch29Item(
		seq=7,
		stem='Giovanni Volpato after Claude Lorrain - Landscape with the Temple of Apollo at Delphi (Heic claro surgit delphorum marmore templum), pre-1800 engraving (Polona G.54325-WAF.1661)',
		description_en=(
			'Monumental 18th-century classical landscape engraving by Venetian master Giovanni Volpato (1733–1803) '
			'after Claude Lorrain\'s "Landscape with the Sacrifice to Apollo at Delphi", published before 1800 '
			'(Wilanów Album collection).'
		),
		categories=('Giovanni Volpato', 'Claude Lorrain', '18th-century engravings'),
		author_override='Giovanni Volpato (1733–1803) after Claude Lorrain (1600–1682)',
		date_override='before 1800',
	),
	CuratedBatch29Item(
		seq=8,
		stem='Ludovico Caracciolo after Claude Lorrain - Erminia and the Shepherds (Erminia alla Capanna), 1826 etching (Polona G.25984-I)',
		description_en=(
			'Nineteenth-century pastoral landscape print by Italian engraver Ludovico Caracciolo (1761–1842) titled '
			'"Erminia alla Capanna", reproducing Claude Lorrain\'s scene from Torquato Tasso\'s "Gerusalemme Liberata", 1826.'
		),
		categories=('Claude Lorrain',),
		author_override='Ludovico Caracciolo (1761–1842) after Claude Lorrain (1600–1682)',
		date_override='1826',
	),
	CuratedBatch29Item(
		seq=9,
		stem='Jean-Denis Nargeot - Full-length seated portrait of painter Claude Lorrain at his easel, pre-1841 engraving (Polona G.7208-I)',
		description_en=(
			'Nineteenth-century portrait engraving by French engraver Jean-Denis Nargeot (1795–c. 1865) showing Baroque '
			'landscape painter Claude Lorrain seated with palette and brush before an easel, published no later than 1841.'
		),
		categories=('Claude Lorrain',),
		author_override='Jean-Denis Nargeot (1795–c. 1865)',
		date_override='before 1841',
	),
	CuratedBatch29Item(
		seq=10,
		stem='Lucas Cranach Stammbuch - Reformation portraits and autographs folio, Berlin G. Decker 1814 title page (Polona A.3777-G.XIX-IV-136)',
		description_en=(
			'Title page of "Lucas Cranach\'s Stammbuch" reproducing Reformation-era miniature portraits by Lucas '
			'Cranach the Elder (1472–1553), autographs of the four Wittenberg Reformers, and Emperor Charles V\'s '
			'safe-conduct summons of Martin Luther to the Diet of Worms, published in Berlin by G. Decker, 1814.'
		),
		categories=('Lucas Cranach (I)', 'Martin Luther'),
		use_artwork_template=False,
		author_override='Lucas Cranach the Elder (1472–1553), edited 1814',
		date_override='1814',
	),
	CuratedBatch29Item(
		seq=11,
		stem='Friedrich Rossmassler after Lucas Cranach - Portrait of Martin Luther, 1817 engraving (Polona G.64471)',
		description_en=(
			'Reformation tercentenary octagonal engraved portrait of Martin Luther by Friedrich Rossmässler '
			'(1775–1858) after Lucas Cranach the Elder, published in 1817.'
		),
		categories=('Martin Luther', 'Lucas Cranach (I)'),
		author_override='Friedrich Rossmässler (1775–1858) after Lucas Cranach the Elder',
		date_override='1817',
	),
	CuratedBatch29Item(
		seq=17,
		stem='William Hogarth - The Analysis of Beauty, Plate I (Statuary yard and Line of Beauty diagrams), London 1753 engraving (Polona G.44996-AFG.V-8)',
		description_en=(
			'First-edition 1753 copperplate engraving by English artist and satirist William Hogarth (1697–1764) for '
			'his aesthetic treatise "The Analysis of Beauty", Plate I, showing a sculpture yard surrounded by '
			'comparative anatomical, architectural, and serpentine "Line of Beauty" diagrams.'
		),
		categories=('William Hogarth', '18th-century engravings'),
		author_override='William Hogarth (1697–1764)',
		date_override='1753',
	),
	CuratedBatch29Item(
		seq=18,
		stem='Tit for Tat or William Hogarth Esqr principal pannel painter to his Majesty, London J. Pridden 1763 satirical double print (Polona G.44970-AFG.V-8)',
		description_en=(
			'Eighteenth-century British satirical copperplate broadside published in London by John Pridden in Fleet '
			'Street in 1763 pairing a counter-caricature of William Hogarth ("Tit for Tat") with Hogarth\'s notorious '
			'portrait of radical politician John Wilkes.'
		),
		categories=('William Hogarth', '18th-century engravings'),
		author_override='Published by John Pridden (London)',
		date_override='1763',
		allow_anonymous_override=True,
	),
	CuratedBatch29Item(
		seq=19,
		stem='Pierre-Francois Basan after Hans Holbein the Younger - Portrait of King Edward VI of England, pre-1777 engraving (Polona G.30670-WAF.203)',
		description_en=(
			'Eighteenth-century French portrait engraving by Pierre-François Basan (1723–1797) after Hans Holbein the '
			'Younger depicting Tudor monarch King Edward VI of England (1537–1553), published no later than 1777 '
			'(Wilanów Album collection).'
		),
		categories=('Pierre-François Basan', 'Edward VI of England', 'Hans Holbein d. J.', '18th-century engravings'),
		author_override='Pierre-François Basan (1723–1797) after Hans Holbein the Younger',
		date_override='before 1777',
	),
	CuratedBatch29Item(
		seq=20,
		stem='Jean-Jacques Flipart after Hans Holbein the Younger - Portrait of Desiderius Erasmus of Rotterdam, pre-1782 engraving (Polona G.13012-I)',
		description_en=(
			'Eighteenth-century French copperplate portrait engraving by Jean-Jacques Flipart (1719–1782) after Hans '
			'Holbein the Younger depicting Renaissance humanist scholar Desiderius Erasmus of Rotterdam (1467–1536), '
			'published before 1782.'
		),
		categories=('Jean-Jacques Flipart', 'Desiderius Erasmus', 'Hans Holbein d. J.', '18th-century engravings'),
		author_override='Jean-Jacques Flipart (1719–1782) after Hans Holbein the Younger',
		date_override='before 1782',
	),
	CuratedBatch29Item(
		seq=21,
		stem='Ferdinand Jean Joubert - Portrait of painter Hans Holbein the Younger, 1832 engraving (Polona G.30052-WAF.126)',
		description_en=(
			'Nineteenth-century vignette engraved portrait of Renaissance painter Hans Holbein the Younger by '
			'Ferdinand Jean Joubert (1810–1884), 1832 (Wilanów Album collection).'
		),
		categories=('Hans Holbein d. J.',),
		author_override='Ferdinand Jean Joubert (1810–1884)',
		date_override='1832',
	),
	CuratedBatch29Item(
		seq=22,
		stem='Ioannes Loots - West Indische Paskaert (Hand-colored Dutch Mercator nautical chart of the Atlantic Ocean, Americas and West Africa), Amsterdam ca. 1693 map (Polona ZZK 11 015)',
		description_en=(
			'Rare 17th-century hand-colored Dutch Mercator-projection nautical portolan chart "West Indische Paskaert" '
			'published in Amsterdam by Ioannes Loots (c. 1693), charting all Atlantic coastlines of the Americas, West '
			'Africa, Western Europe, and the Pacific coasts of Peru and Chile under the Dutch West India Company charter.'
		),
		categories=('Old maps of the Atlantic Ocean', 'Old maps of the Americas'),
		use_artwork_template=False,
		author_override='Ioannes Loots (Amsterdam)',
		date_override='circa 1693',
		allow_anonymous_override=True,
	),
	CuratedBatch29Item(
		seq=24,
		stem='Gilles Rousselet after Nicolas Poussin - The Finding of Moses (Moise tire des eaux du Nil par la fille de Pharaon), 1677 engraving (Polona G.42336-AFG.V-6)',
		description_en=(
			'Monumental 17th-century French classical copperplate engraving by Gilles Rousselet (1610–1686) reproducing '
			'Nicolas Poussin\'s "The Finding of Moses" ("Moïse tiré des eaux du Nil par la fille de Pharaon"), 1677.'
		),
		categories=('Gilles Rousselet', 'Nicolas Poussin', '17th-century engravings'),
		author_override='Gilles Rousselet (1610–1686) after Nicolas Poussin (1594–1665)',
		date_override='1677',
	),
	CuratedBatch29Item(
		seq=25,
		stem='Gilles Rousselet after Nicolas Poussin - Eliezer and Rebecca at the Well (Rebecca vient puiser de l eau a la fontaine), 1677 engraving (Polona G.42335-AFG.V-6)',
		description_en=(
			'Monumental 17th-century French classical copperplate engraving by Gilles Rousselet (1610–1686) reproducing '
			'Nicolas Poussin\'s "Eliezer and Rebecca at the Well" ("Rebecca vient puiser de l\'eau à la fontaine"), 1677.'
		),
		categories=('Gilles Rousselet', 'Nicolas Poussin', '17th-century engravings'),
		author_override='Gilles Rousselet (1610–1686) after Nicolas Poussin (1594–1665)',
		date_override='1677',
	),
	CuratedBatch29Item(
		seq=27,
		stem='Michal Plonski - Oval self-portrait style etching of Rembrandt van Rijn, 1802 etching (Polona G.26414-I)',
		description_en=(
			'Early 19th-century Rembrandt-style portrait etching of Dutch master Rembrandt van Rijn (1606–1669) by '
			'Polish printmaker Michał Płoński (1778–1812), created during his residence in Amsterdam, 1802.'
		),
		categories=('Michał Płoński', 'Rembrandt'),
		author_override='Michał Płoński (1778–1812)',
		date_override='1802',
	),
	CuratedBatch29Item(
		seq=29,
		stem='Ecole Flamande - Twin character head etchings after Rembrandt van Rijn, pre-1845 print (Polona WAF.292)',
		description_en=(
			'Pair of mounted Rembrandt-school tronie character head etchings titled "École Flamande : Rembrandt. '
			'1e Cahier", published before 1845 (Wilanów Album collection).'
		),
		categories=('Rembrandt',),
		author_override='Unknown engraver after Rembrandt van Rijn',
		date_override='before 1845',
		allow_anonymous_override=True,
	),
	CuratedBatch29Item(
		seq=30,
		stem='Gaspard Duchange after Peter Paul Rubens - The Birth of Marie de Medici (La Naissance de la Reine), Paris 1710 engraving (Polona G.23245-III)',
		description_en=(
			'Large Baroque copperplate engraving by French master Gaspard Duchange (1662–1757) after Peter Paul '
			'Rubens\'s "Marie de\' Medici Cycle" ("La Naissance de la Reine"), published in Paris in 1710.'
		),
		categories=('Gaspard Duchange', 'Peter Paul Rubens', '18th-century engravings'),
		author_override='Gaspard Duchange (1662–1757) after Peter Paul Rubens (1577–1640)',
		date_override='1710',
	),
	CuratedBatch29Item(
		seq=32,
		stem='Homann Heirs - Vorstellung einiger Gegenden und Plaetze in Nord-America (Seven Years War maps of Quebec, Louisbourg and Halifax), Nuremberg 1756 hand-colored map (Polona ZZK 2 223)',
		description_en=(
			'Eighteenth-century hand-colored multi-inset Seven Years\' War map "Vorstellung einiger Gegenden und '
			'Plaetze in Nord-America unter Franzoesisch und Englische Jurisdiction gehoerig" published by Homann Heirs '
			'in Nuremberg in 1756, featuring detailed harbor plans of Quebec, Louisbourg, and Halifax.'
		),
		categories=('Old maps of North America', 'Old maps of Canada'),
		use_artwork_template=False,
		author_override='Homann Heirs (Nuremberg)',
		date_override='1756',
		allow_anonymous_override=True,
	),
	CuratedBatch29Item(
		seq=33,
		stem='Giandomenico Tiepolo - Soldiers and hound from the Marriage of Frederick Barbarossa fresco cycle in Wurzburg Residence, ca. 1751-1753 etching (Polona G.56881-II)',
		description_en=(
			'Original 18th-century etching by Venetian master Giovanni Domenico Tiepolo (1727–1804) depicting figures '
			'and a hound from the Tiepolo workshop\'s celebrated Würzburg Residence fresco cycle "The Marriage of '
			'Emperor Frederick Barbarossa", etched 1751–1753.'
		),
		categories=('Giovanni Domenico Tiepolo', '18th-century engravings'),
		author_override='Giovanni Domenico Tiepolo (1727–1804)',
		date_override='1751–1753',
	),
	CuratedBatch29Item(
		seq=34,
		stem='Giandomenico Tiepolo - Profile head of a bearded old man in conical hat (Raccolta di Teste), ca. 1757-1758 etching (Polona G.46170-I)',
		description_en=(
			'Original 18th-century character-head etching ("Raccolta di Teste") by Giovanni Domenico Tiepolo '
			'(1727–1804) depicting the expressive profile of a bearded elderly man in a tall cap, 1757–1758.'
		),
		categories=('Giovanni Domenico Tiepolo', '18th-century engravings'),
		author_override='Giovanni Domenico Tiepolo (1727–1804)',
		date_override='1757–1758',
	),
	CuratedBatch29Item(
		seq=35,
		stem='Giambattista Tiepolo - Standing old man in Oriental robe and tall hat (Starzec w orientalnym stroju), pre-1770 pen and brown wash drawing (Polona R.1271-I)',
		description_en=(
			'Original pen-and-brown-wash figure study by Venetian Rococo master Giovanni Battista Tiepolo (1696–1770) '
			'depicting a standing bearded elder wearing a long Oriental cloak and conical headgear, drawn before 1770.'
		),
		categories=('Giovanni Battista Tiepolo',),
		author_override='Giovanni Battista Tiepolo (1696–1770)',
		date_override='before 1770',
	),
	CuratedBatch29Item(
		seq=36,
		stem='Anne Claude de Caylus after Antoine Watteau - Seated actor Alcantor, pre-1765 etching (Polona G.31045-WAF.240)',
		description_en=(
			'Eighteenth-century Rococo etching by antiquarian and engraver Anne Claude de Caylus (1692–1765) after a '
			'drawing by Antoine Watteau (1684–1721), depicting the theatrical character Alcantor, published before '
			'1765 (Wilanów Album collection).'
		),
		categories=('Anne Claude de Caylus', 'Antoine Watteau', '18th-century engravings'),
		author_override='Anne Claude de Caylus (1692–1765) after Antoine Watteau (1684–1721)',
		date_override='before 1765',
	),
	CuratedBatch29Item(
		seq=38,
		stem='Charles Joshua Chaplin after Antoine Watteau - The Embarkation for Cythera (L embarquement pour l Ile de Cythere), 1849 etching (Polona G.7844-III)',
		description_en=(
			'Large 19th-century reproductive etching by Charles Joshua Chaplin (1825–1891) interpreting Antoine '
			'Watteau\'s Rococo masterpiece "The Embarkation for Cythera" ("L\'Embarquement pour l\'Île de Cythère"), 1849.'
		),
		categories=('Charles Joshua Chaplin', 'Antoine Watteau'),
		author_override='Charles Joshua Chaplin (1825–1891) after Antoine Watteau (1684–1721)',
		date_override='1849',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 29 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 29 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 29 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH29_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH29_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH29_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH29_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 29,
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
			f'UPLOADED [{order:02d}/{len(BATCH29_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 29,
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
		print(f'BATCH 29 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
