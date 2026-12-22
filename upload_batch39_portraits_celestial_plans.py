'''Download full-resolution IIIF scans and upload Polona.pl Batch 39 (28 museum-grade 1647-1863 maritime/celestial/city maps and engraved portraits of world scientists, writers, and explorers: including 1647 241 MP Anton Francesco Lucini after Sir Robert Dudley Mare Baltico, 1687 349 MP Giovanni Giacomo de Rossi double-hemisphere world map, 1690 Vincenzo Coronelli 205 MP Lituania and 200 MP Eastern Poland, 1755 214 MP Nicolas de La Mare Paris, 1760 235 MP Matthaus Seutter Seven Pilgrim Churches of Rome, 1797 Giovanni Maria Cassini Lower Silesia, 1742 Gutenberg portrait, 1780-1790 Berger/Chodowiecki Don Quixote and Columbus etchings, 1804 Birth of Shakespeare, 1832 Leibniz, 1833 Llanta Auteurs celebres, 1834 Byron Newstead Abbey, 1838 lifetime Juliusz Slowacki, 1843 Hosemann Goethe Reineke Fuchs, 1845 Dante and Petrarch double portrait, 1849 Engleheart Carl Linnaeus, and 1863 Eugene Le Roux Don Quixote) to Wikimedia Commons.

Saves deterministic upload receipts to `batch39_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch39_portraits_celestial_plans/meta.json')
FULL_DIR = Path('downloads/batch39_full')
RECEIPTS_PATH = Path('batch39_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'La Mare, Nicolas de (1639-1723). Autor': 1723,
	'Coronelli, Vincenzo (1650-1718). Autor': 1718,
	'Coronelli, Vincenzo (1650-1718)': 1718,
	'Seutter, Matthäus (1678-1756)': 1756,
	'Cassini, Giovanni Maria (1745-1824). Autor': 1824,
	'Berger, Daniel (1744-1824). Rytownik': 1824,
	'Chodowiecki, Daniel (1726-1801). Rytownik': 1801,
	'Bonato, Pietro (1765-1820). Rytownik': 1820,
	'Piwarski, Jan Feliks (1794-1859)': 1859,
	'Zschoch, Christian Gottfried (1775-1833\u200f). Rytownik': 1833,
	'Llanta, Jacques François Gaudérique (1807-1864)': 1864,
	'Monthelier, Alexandre Jules (1804-1885)': 1885,
	'Hosemann, Theodor (1807-1875). Rytownik': 1875,
	'Engleheart, Timothy Stansfeld (1803-1879). Rytownik': 1879,
	'Le Roux, Eugène (1807-1863). Rytownik': 1863,
}


@dataclass(frozen=True)
class CuratedBatch39Item:
	'''Curated upload specification for one Polona Batch 39 map or historic engraved portrait.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH39_ITEMS: tuple[CuratedBatch39Item, ...] = (
	CuratedBatch39Item(
		seq=2,
		stem='Anton Francesco Lucini after Sir Robert Dudley - Carta particolare dell mare Baltico (Dell Arcano del Mare Baltic Sea Mercator nautical chart), Florence 1647 map (Polona ZZK 18 595)',
		description_en=(
			'Early Mercator-projection sea chart of the Baltic Sea ("Carta particolare dell mare Baltico che '
			'comincia con il Capo di Eleeholm in Suezia e finisce con Padus in Liflandia", Europa Carta XXXX) '
			'engraved by Anton Francesco Lucini (1610–after 1661) for Sir Robert Dudley\'s "Dell\'Arcano del Mare", '
			'printed in Florence by Francesco Onofri, 1647.'
		),
		categories=('Dell\'Arcano del Mare', 'Old maps of the Baltic Sea'),
		author_override='Anton Francesco Lucini (1610–after 1661) after Sir Robert Dudley (1574–1649)',
		date_override='1647',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=3,
		stem='Reiner and Josua Ottens - Mare Balticum (Hand-colored 18th-century Dutch nautical chart of the Baltic Sea), Amsterdam ca. 1745 map (Polona ZZK 49 686 A)',
		description_en=(
			'Hand-colored 18th-century Dutch maritime chart "Mare Balticum" with compass roses, rhumb lines, and '
			'an allegorical trade cartouche, published in Amsterdam by Reiner and Josua Ottens, ca. 1745.'
		),
		categories=('Old maps of the Baltic Sea',),
		author_override='Reiner & Josua Ottens (Amsterdam, publishers)',
		date_override='ca. 1745',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=4,
		stem='Nicolas de La Mare - Le Theatre de la ville de Paris (Historical urban growth plan of Paris), Amsterdam and Leipzig 1755 map (Polona ZZK 0.3 206)',
		description_en=(
			'Large-scale 18th-century urban plan of Paris from Nicolas de La Mare\'s (1639–1723) "Le Théâtre de la '
			'ville de Paris dans ses differens ages et son agrandissement", published in Amsterdam and Leipzig by '
			'Arkstee & Merkus, 1755.'
		),
		categories=('Old maps of Paris',),
		author_override='Nicolas de La Mare (1639–1723)',
		date_override='1755',
	),
	CuratedBatch39Item(
		seq=6,
		stem='Antonio Zatta - Germania Antiqua (Hand-colored Venetian historical map of Ancient Germania and the Danube), Venice 1785 map (Polona ZZK 22 706)',
		description_en=(
			'Hand-colored 1785 Venetian classical map "Germania Antiqua : in IV magnos populos in minores et '
			'minimos distincta" depicting ancient Germanic tribes from the Rhine and Danube to the Adriatic Sea, '
			'published by Antonio Zatta e Figli in Venice, 1785.'
		),
		categories=('Old maps of Germany', 'Antonio Zatta'),
		author_override='Antonio Zatta (1722–1804, publisher)',
		date_override='1785',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=7,
		stem='Giovanni Giacomo de Rossi - Mappa Mondo o vero Carta Generale del Globo Terrestre (Mercurio Geografico double-hemisphere world map), Rome 1687 map (Polona ZZK 0.862)',
		description_en=(
			'Large-format 17th-century Italian double-hemisphere world map "Mappa Mondo o vero Carta Generale del '
			'Globo Terrestre" opening Volume 1 of "Mercurio Geografico", published in Rome by Giovanni Giacomo de '
			'Rossi (1627–1691), 1687.'
		),
		categories=('Old maps of the world',),
		author_override='Giovanni Giacomo de Rossi (1627–1691, publisher)',
		date_override='1687',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=8,
		stem='Vincenzo Coronelli - Polonia parte orientale (Venetian 17th-century map of Eastern Poland, Belarus and Ukraine), Venice 1690 map (Polona ZZK 18 602-B)',
		description_en=(
			'Large-scale 1690 Venetian copperplate map "Polonia parte orientale" dedicated to Venetian Procurator '
			'Federico Cornaro, drawn by Cosmographer of the Republic of Venice Vincenzo Coronelli (1650–1718).'
		),
		categories=('Old maps of Poland', 'Vincenzo Coronelli'),
		author_override='Vincenzo Coronelli (1650–1718)',
		date_override='1690',
	),
	CuratedBatch39Item(
		seq=9,
		stem='Vincenzo Coronelli - Lituania (Venetian 17th-century map of the Grand Duchy of Lithuania), Venice 1690 map (Polona ZZK 18 600)',
		description_en=(
			'Large-scale 1690 Venetian copperplate map "Lituania" covering the Grand Duchy of Lithuania with Baroque '
			'heraldic cartouches and equestrian scenes, drawn by Vincenzo Coronelli (1650–1718), Venice, 1690.'
		),
		categories=('Old maps of Lithuania', 'Vincenzo Coronelli'),
		author_override='Vincenzo Coronelli (1650–1718)',
		date_override='1690',
	),
	CuratedBatch39Item(
		seq=11,
		stem='Matthaus Seutter - Le sette chiese di Roma (Hand-colored 18th-century pilgrimage map of the Seven Pilgrim Churches of Rome), Augsburg ca. 1740-1760 map (Polona ZZK 2 103)',
		description_en=(
			'Hand-colored bilingual Italian-German pilgrimage map "Le sette chiese di Roma con le loro principali '
			'reliquie, stationi et indulgenze / Die Sieben Kirchen von Rom" illustrating Rome\'s Seven Pilgrim '
			'Basilicas and linking roads, by Matthäus Seutter (1678–1756), Augsburg, 1740–1760.'
		),
		categories=('Seven Pilgrim Churches of Rome', 'Old maps of Rome', 'Matthäus Seutter'),
		author_override='Matthäus Seutter (1678–1756)',
		date_override='1740–1760',
	),
	CuratedBatch39Item(
		seq=12,
		stem='Giovanni Maria Cassini - La Silesia Inferiore (Italian 18th-century map of Lower Silesia and its duchies), Rome Calcografia Camerale 1797 map (Polona ZZK 23 209)',
		description_en=(
			'Hand-colored 1797 Italian map "La Silesia Inferiore : divisa ne\' suoi principati e delineata sulle '
			'ultime osservazioni" by cartographer Giovanni Maria Cassini (1745–1824), published in Rome by the '
			'Calcografia Camerale.'
		),
		categories=('Old maps of Silesia', 'Giovanni Maria Cassini'),
		author_override='Giovanni Maria Cassini (1745–1824)',
		date_override='1797',
	),
	CuratedBatch39Item(
		seq=14,
		stem='Architectural portrait of Johannes Gutenberg in an engraved Baroque frame (Portret Johannesa Gutenberga), pre-1742 engraving (Polona G.30246-WAF.150)',
		description_en=(
			'18th-century architectural portrait engraving of printing press inventor Johannes Gutenberg (c. 1400–1468) '
			'set in a classical monument frame with hand-tinted border mount, not after 1742.'
		),
		categories=('Portraits of Johannes Gutenberg',),
		use_artwork_template=True,
		author_override='Anonymous engraver (not after 1742)',
		date_override='not after 1742',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=15,
		stem='Daniel Berger after Daniel Chodowiecki - Don Quixote before the Giant (Don Kichot przed olbrzymem), 1780 engraving (Polona G.64928-I)',
		description_en=(
			'1780 Enlightenment book illustration engraving depicting Don Quixote confronting a giant from Miguel de '
			'Cervantes\'s "Don Quixote", engraved by Berlin master Daniel Berger (1744–1824).'
		),
		categories=('Don Quixote', 'Daniel Berger'),
		use_artwork_template=True,
		author_override='Daniel Berger (1744–1824)',
		date_override='1780',
	),
	CuratedBatch39Item(
		seq=16,
		stem='Daniel Berger after Daniel Chodowiecki - Don Quixote meeting Dulcinea (Spotkanie z Dulcynea), 1781 engraving (Polona G.64931-I)',
		description_en=(
			'1781 Enlightenment book illustration engraving depicting Don Quixote and Sancho Panza encountering '
			'Dulcinea from Miguel de Cervantes\'s "Don Quixote", engraved by Daniel Berger (1744–1824).'
		),
		categories=('Don Quixote', 'Daniel Berger'),
		use_artwork_template=True,
		author_override='Daniel Berger (1744–1824)',
		date_override='1781',
	),
	CuratedBatch39Item(
		seq=17,
		stem='Daniel Chodowiecki - Christopher Columbus in Chains aboard Ship (Kolumbus gefesselt = Colombe enchaine), 1790 etching (Polona G.989-Sz.)',
		description_en=(
			'1790 Enlightenment historical etching "Kolumbus gefesselt = Colombe enchaîné" depicting Christopher '
			'Columbus seated in shackles aboard ship on his return to Spain, by Daniel Chodowiecki (1726–1801).'
		),
		categories=('Christopher Columbus in art', 'Daniel Chodowiecki'),
		use_artwork_template=True,
		author_override='Daniel Chodowiecki (1726–1801)',
		date_override='1790',
	),
	CuratedBatch39Item(
		seq=18,
		stem='Daniel Chodowiecki - Christopher Columbus offering his Services to the King of Portugal (Kolumbus tragt dem Konige von Portugal seine Dienste an), 1790 etching (Polona G.988-Sz.)',
		description_en=(
			'1790 Enlightenment historical etching "Kolumbus trägt dem Könige von Portugal seine Dienste an" depicting '
			'Christopher Columbus presenting his westward navigation proposal to King John II of Portugal, by '
			'Daniel Chodowiecki (1726–1801).'
		),
		categories=('Christopher Columbus in art', 'Daniel Chodowiecki'),
		use_artwork_template=True,
		author_override='Daniel Chodowiecki (1726–1801)',
		date_override='1790',
	),
	CuratedBatch39Item(
		seq=19,
		stem='Samuel Phillips - Birth of Shakespeare (Allegorical stipple engraving), London R. Ackermann 1 January 1804 engraving (Polona G.32468-WAF.411)',
		description_en=(
			'Large Regency allegorical stipple engraving "Birth of Shakespeare" published in London by Rudolph '
			'Ackermann on 1 January 1804, engraved by Samuel Phillips (active 1797–1808).'
		),
		categories=('William Shakespeare in art',),
		use_artwork_template=True,
		author_override='Samuel Phillips (active 1797–1808)',
		date_override='1804-01-01',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=21,
		stem='Pietro Bonato - Werther contemplating Charlotte wedding ring (Goethe Sorrows of Young Werther), pre-1820 stipple engraving (Polona G.8345-III)',
		description_en=(
			'Neoclassical circular stipple engraving "Werter contemplating on Charlotte\'s wedding ring" illustrating '
			'Johann Wolfgang von Goethe\'s "The Sorrows of Young Werther", engraved by Italian master Pietro Bonato '
			'(1764–1813/1820).'
		),
		categories=('Die Leiden des jungen Werthers', 'Pietro Bonato'),
		use_artwork_template=True,
		author_override='Pietro Bonato (1764–1820)',
		date_override='not after 1820',
	),
	CuratedBatch39Item(
		seq=22,
		stem='Jan Feliks Piwarski - Portrait of Vilnius University professor Euzebiusz Slowacki, ca. 1820 lithograph (Polona G.63881)',
		description_en=(
			'Early 19th-century lithographed portrait of Polish literary theorist, Vilnius University professor, '
			'and father of poet Juliusz Słowacki, Euzebiusz Słowacki (1772–1814), drawn by Jan Feliks Piwarski '
			'(1794–1859), ca. 1820.'
		),
		categories=('Euzebiusz Słowacki', 'Jan Feliks Piwarski'),
		use_artwork_template=True,
		author_override='Jan Feliks Piwarski (1794–1859)',
		date_override='ca. 1820',
	),
	CuratedBatch39Item(
		seq=24,
		stem='Christian Gottfried Zschoch - Stipple portrait of Christopher Columbus (Chph. Columbus), ca. 1820-1829 engraving (Polona G.64490)',
		description_en=(
			'Early 19th-century German stipple portrait engraving of explorer Christopher Columbus ("Chph. Columbus") '
			'by Christian Gottfried Zschoch (1775–1833), 1820–1829.'
		),
		categories=('Portraits of Christopher Columbus',),
		use_artwork_template=True,
		author_override='Christian Gottfried Zschoch (1775–1833)',
		date_override='1820–1829',
	),
	CuratedBatch39Item(
		seq=25,
		stem='Adele Ethiou - Portrait of Lord Byron in a decorative engraved frame, pre-1830 engraving (Polona G.6250-I)',
		description_en=(
			'Romantic-era French steel portrait engraving of English poet George Gordon, Lord Byron (1788–1824) '
			'with facsimile signature beneath, engraved by Adèle Ethiou (active 1820–1830), not after 1830.'
		),
		categories=('Portraits of Lord Byron',),
		use_artwork_template=True,
		author_override='Adèle Ethiou (active 1820–1830)',
		date_override='not after 1830',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=26,
		stem='Karl Traugott Riedel - Stipple portrait of philosopher and mathematician Gottfried Wilhelm Leibniz (G. W. Fr. v. Leibnitz), Zwickau Gebr. Schumann pre-1832 engraving (Polona G.6785-I)',
		description_en=(
			'Early 19th-century German stipple portrait of polymath, philosopher, and calculus co-inventor Gottfried '
			'Wilhelm Leibniz (1646–1716) by Karl Traugott Riedel (1769–after 1832), published in Zwickau by '
			'Gebrüder Schumann before 1832.'
		),
		categories=('Portraits of Gottfried Wilhelm Leibniz',),
		use_artwork_template=True,
		author_override='Karl Traugott Riedel (1769–after 1832)',
		date_override='before 1832',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=28,
		stem='Jacques-Francois Llanta - Auteurs celebres (Group portrait gallery of ten famous European authors), Paris Lemercier 1833 lithograph (Polona G.36455-WAF.964)',
		description_en=(
			'1833 Parisian lithograph "Auteurs célèbres" featuring a ten-author portrait gallery of celebrated '
			'European literary figures, drawn by Jacques-François Llanta (1807–1864) and printed by Lemercier in Paris.'
		),
		categories=('Jacques-François Llanta', 'Portraits of writers'),
		use_artwork_template=True,
		author_override='Jacques-François Llanta (1807–1864)',
		date_override='1833',
	),
	CuratedBatch39Item(
		seq=30,
		stem='Alexandre-Jules Monthelier - Demeure de Lord Byron (Romantic view of Newstead Abbey), Paris and London 1833-1834 lithograph (Polona G.34308)',
		description_en=(
			'Romantic lithograph "Demeure de Lord Byron" depicting Newstead Abbey, ancestral home of Lord Byron in '
			'Nottinghamshire, by French artist Alexandre-Jules Monthelier (1804–1885), published in Paris and London, '
			'1833–1834.'
		),
		categories=('Newstead Abbey',),
		use_artwork_template=True,
		author_override='Alexandre-Jules Monthelier (1804–1885)',
		date_override='1833–1834',
	),
	CuratedBatch39Item(
		seq=31,
		stem='James Hopwood - Lifetime portrait of Polish Romantic poet Juliusz Slowacki with printed biographical verse, 1838 steel engraving (Polona G.6858)',
		description_en=(
			'Lifetime 1838 steel-engraved portrait of Polish Romantic poet Juliusz Słowacki (1809–1849) accompanied '
			'by engraved biographical note, by British-Parisian engraver James Hopwood (1795–after 1855).'
		),
		categories=('Portraits of Juliusz Słowacki',),
		use_artwork_template=True,
		author_override='James Hopwood (1795–after 1855)',
		date_override='1838',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=32,
		stem='Theodor Hosemann - Illustrated title page for Johann Wolfgang von Goethe Reineke Fuchs, 1843 lithograph (Polona G.25440-II)',
		description_en=(
			'1843 satirical illustrated title page for Johann Wolfgang von Goethe\'s verse epic "Reineke Fuchs" '
			'(Reynard the Fox) featuring animal court vignettes, by German illustrator Theodor Hosemann (1807–1875).'
		),
		categories=('Reynard cycle', 'Theodor Hosemann', 'Johann Wolfgang von Goethe'),
		use_artwork_template=True,
		author_override='Theodor Hosemann (1807–1875)',
		date_override='1843',
	),
	CuratedBatch39Item(
		seq=33,
		stem='Gallerie Italienne - Double engraved portrait of Francesco Petrarca and Dante Alighieri, pre-1845 engraving (Polona WAF.163)',
		description_en=(
			'Double portrait sheet from "Gallerie Italienne : Poètes et Savants depuis 1304 jusque à 1714" pairing '
			'laurel-crowned profile portraits of Francesco Petrarca (Petrarch) and Dante Alighieri, before 1845.'
		),
		categories=('Portraits of Dante Alighieri', 'Portraits of Francesco Petrarca'),
		use_artwork_template=True,
		author_override='Anonymous engraver (before 1845)',
		date_override='before 1845',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=37,
		stem='Timothy Stansfeld Engleheart - Engraved portrait of Swedish naturalist Carl Linnaeus wearing the Order of the Polar Star, 1849 engraving (Polona G.7123-I)',
		description_en=(
			'1849 finely executed portrait engraving of Swedish botanist and father of modern taxonomy Carl Linnaeus '
			'(1707–1778) holding a twinflower (Linnaea borealis) sprig and wearing the Order of the Polar Star, '
			'engraved by English printmaker Timothy Stansfeld Engleheart (1803–1879).'
		),
		categories=('Carl von Linné', 'Timothy Stansfeld Engleheart'),
		use_artwork_template=True,
		author_override='Timothy Stansfeld Engleheart (1803–1879)',
		date_override='1849',
	),
	CuratedBatch39Item(
		seq=42,
		stem='W. Dumler - Seated lithograph portrait of Polish poet Adam Mickiewicz with facsimile signature, Warsaw Gebethner and Wolff 1861 lithograph (Polona G.6890-II)',
		description_en=(
			'1861 Warsaw lithographed portrait of Polish national poet Adam Mickiewicz (1798–1855) with facsimile '
			'autograph beneath, by W. Dümler, published by Gebethner & Wolff in Warsaw.'
		),
		categories=('Portraits of Adam Mickiewicz',),
		use_artwork_template=True,
		author_override='W. Dümler (active 1861)',
		date_override='1861',
		allow_anonymous_override=True,
	),
	CuratedBatch39Item(
		seq=43,
		stem='Eugene Le Roux - La premiere sortie de Don Quichotte (Don Quixote riding out across the plains of La Mancha), Paris L Artiste pre-1863 etching (Polona G.49014-II)',
		description_en=(
			'Atmospheric Romantic etching "La première sortie de Don Quichotte" depicting Don Quixote setting out '
			'alone at dawn across La Mancha, published in the Parisian art journal L\'Artiste, engraved by Eugène '
			'Le Roux (1807–1863), not after 1863.'
		),
		categories=('Don Quixote', 'Eugène Le Roux'),
		use_artwork_template=True,
		author_override='Eugène Le Roux (1807–1863)',
		date_override='not after 1863',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load previously recorded Batch 39 upload receipts if present.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically persist Batch 39 upload receipts to disk.'''
	tmp = RECEIPTS_PATH.with_suffix('.tmp')
	tmp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	tmp.replace(RECEIPTS_PATH)


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 39 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH39_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH39_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH39_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH39_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 39,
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
			f'UPLOADED [{order:02d}/{len(BATCH39_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 39,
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
		print(f'BATCH 39 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
