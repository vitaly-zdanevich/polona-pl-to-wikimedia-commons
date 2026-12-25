'''Download full-resolution IIIF scans and upload Polona.pl Batch 63 (26 museum-grade 1401-1893 medieval gold-illuminated manuscripts, historic 1599-1841 maps of Central Europe up to 198 MP, and landmark Classical & Romantic first/early music editions: including 1599 Venice Ruscelli Polonia et Hungaria, 1664 Ulm Gabriel Bucelin Polonia et pars Silesiae, 1752 London Kingdom of Prussia, 1767 Edinburgh Poland Lithuania and Prussia, 1780-1800 Amsterdam 198 MP Pieter Schenk Silesia Dynastia Drachenberg, 1807 Bungay Brightly & Kennersly Partitions of Poland map, 1841 London Thomas Kelly Austria, 1401-1420 66 MP Bertrandus de Turre Sermones BJ Rkp. 1239 IV, 1439 39 MP gold-and-lapis illuminated Graduale de tempore Rps 3035 V with King David initial, 15th-c. rubricated Breviarium Rps 8080 II, 1791 Frankfurt & Leipzig 4th edition Leopold Mozart Gründliche Violinschule, 1805 Offenbach Johann André lifetime edition Ludwig van Beethoven Grand Trio Op. 11, 1841 Leipzig Thalberg Rossini La Donna del Lago fantasy, 1856 Leipzig Reclam Mozart Die Zauberflöte vocal score, ca. 1860 Mainz Schott Alexandre Goria Verdi Il Corsaro fantasy, ca. 1870 Paris Heugel Georges Bizet piano transcription of Haydn Les Saisons, 1879 Warsaw Julius Schulhoff Rossini Barcarolle Op. 59, 1874-79 Leipzig Breitkopf Franz Liszt transcription of Mendelssohn Auf Flügeln des Gesanges, ca. 1880 Warsaw Józef Nowakowski Moniuszko Halka fantasy Op. 51, ca. 1880 Wrocław Gustav Lange Schumann Fantasiestücke Op. 124, ca. 1880 Wrocław Zygmunt Noskowski Moniuszko Soldatenlied, ca. 1880 Warsaw Joseph Rummel Verdi La Traviata, ca. 1890 Litolff Beethoven Symphony No. 7 Op. 92, 1890 Moscow P. Jurgenson premiere-year first edition Pyotr Tchaikovsky The Queen of Spades / Пиковая дама, ca. 1890 Leipzig Breitkopf Clara Schumann edition of Robert Schumann Werke Serie V Trios, and 1893 Moscow P. Jurgenson Tchaikovsky None but the Lonely Heart Op. 6 No. 6) to Wikimedia Commons.

Saves deterministic upload receipts to `batch63_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch63_discovery/meta.json')
FULL_DIR = Path('downloads/batch63_full')
RECEIPTS_PATH = Path('batch63_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Bucelin, Gabriel (1599-1681). Autor': 1681,
	'Bertrandus de Turre (1265?-1332)': 1332,
	'Mozart, Johann Georg Leopold (1719-1787)': 1787,
	'Beethoven, Ludwig van (1770-1827)': 1827,
	'Thalberg, Sigismond (1812-1871)': 1871,
	'Mozart, Wolfgang Amadeus (1756-1791)': 1791,
	'Goria, Alexandre Édouard (1823-1860) Kompozytor': 1860,
	'Haydn, Joseph (1732-1809). Kompozytor': 1809,
	'Schulhoff, Julius (1825-1898)': 1898,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Nowakowski, Józef (1800-1865)': 1865,
	'Lange, Gustav (1830-1889). Kompozytor': 1889,
	'Noskowski, Zygmunt (1846-1909)': 1909,
	'Rummel, Joseph (1818-1880)': 1880,
	'Czajkowski, Piotr (1840-1893)': 1893,
	'Schumann, Robert (1810-1856). Kompozytor': 1856,
}


@dataclass(frozen=True)
class CuratedBatch63Item:
	'''Curated upload specification for one Polona Batch 63 scan.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH63_ITEMS: tuple[CuratedBatch63Item, ...] = (
	CuratedBatch63Item(
		seq=1,
		stem='Girolamo Ruscelli - Polonia et Hungaria nova tavola (Venice Heirs of Melchior Sessa 1599 47 MP Renaissance map, Polona ZZK 1 024)',
		description_en=(
			'Renaissance 47 MP copperplate map "Polonia et Hungaria nova tavola" from Girolamo Ruscelli\'s Italian '
			'edition of Ptolemy\'s Geographia, printed in Venice by the Heirs of Melchior Sessa in 1599; National '
			'Library of Poland.'
		),
		categories=('Old maps of Poland', 'Old maps of Hungary', '1599 maps'),
		author_override='Girolamo Ruscelli (ca. 1518–1566); Heirs of Melchior Sessa',
		date_override='1599',
		allow_anonymous_override=True,
	),
	CuratedBatch63Item(
		seq=4,
		stem='Gabriel Bucelin - Polonia et pars Silesiae miniature copperplate map (Ulm Johann Gorlin 1664, Polona ZZK 54 257 A)',
		description_en=(
			'1664 Ulm miniature copperplate map "Polonia et pars Silesiae" by Benedictine historian and cartographer '
			'Gabriel Bucelin (1599–1681), printed by Johann Görlin; National Library of Poland.'
		),
		categories=('Gabriel Bucelin', 'Old maps of Poland', 'Old maps of Silesia', '1664 maps'),
		author_override='Gabriel Bucelin (1599–1681)',
		date_override='1664',
	),
	CuratedBatch63Item(
		seq=6,
		stem='A new and accurate map of the Kingdom of Prussia and Polish Prussia after Robert de Vaugondy (London 1752 53 MP map, Polona ZZK 16 172)',
		description_en=(
			'Large-format 53 MP 1752 London copperplate map "A new & accurate map of the Kingdom Prussia and Polish '
			'Prussia: from the Sieur Robert\'s atlas", engraved with decorative Rococo cartouche; National Library '
			'of Poland.'
		),
		categories=('Old maps of Prussia', 'Old maps of Poland', '1752 maps'),
		author_override='Anonymous (London 1752, after Gilles Robert de Vaugondy)',
		date_override='1752',
		allow_anonymous_override=True,
	),
	CuratedBatch63Item(
		seq=7,
		stem='Poland Lithuania and Prussia engraved map (Edinburgh Sands Murray and Cochran 1767 29 MP map, Polona ZZK 23 572)',
		description_en=(
			'1767 Scottish copperplate map "Poland, Lithuania and Prussia", printed in Edinburgh by Sands, Murray and '
			'Cochran for J. Meuros; National Library of Poland.'
		),
		categories=('Old maps of Poland', 'Old maps of Lithuania', 'Old maps of Prussia', '1767 maps'),
		author_override='Sands, Murray and Cochran (Edinburgh)',
		date_override='1767',
		allow_anonymous_override=True,
	),
	CuratedBatch63Item(
		seq=9,
		stem='Pieter Schenk - Delineationem Liberae in Silesia Dynastiae Drachenberg (Amsterdam ca. 1780-1800 198 MP hand-colored map of Silesia, Polona ZZK 34 151)',
		description_en=(
			'Monumental 198 MP hand-colored copperplate map "Delineationem Liberae in Silesia Dynastiae Drachenberg" '
			'(Żmigród / Trachenberg Lordship in Lower Silesia), published in Amsterdam by Ex Officina Petri Schenkii '
			'between 1780 and 1800; National Library of Poland.'
		),
		categories=('Pieter Schenk', 'Old maps of Silesia', '18th-century maps of Silesia'),
		author_override='Ex Officina Petri Schenkii (Amsterdam)',
		date_override='1780–1800',
		allow_anonymous_override=True,
	),
	CuratedBatch63Item(
		seq=10,
		stem='Brightly and Kinnersley - Poland shewing the claims of Russia Prussia and Austria (Bungay 1807 63 MP hand-colored partition map, Polona ZZK 22 774)',
		description_en=(
			'Large-format 63 MP hand-colored British map "Poland shewing the claims of Russia, Prussia and Austria '
			'from the best authorities", published in Bungay by Brightly & Kinnersley in 1807; National Library of '
			'Poland.'
		),
		categories=('Old maps of Poland', '1807 maps'),
		author_override='Brightly & Kinnersley (Bungay, England)',
		date_override='1807',
		allow_anonymous_override=True,
	),
	CuratedBatch63Item(
		seq=11,
		stem='Thomas Kelly - Austria hand-colored steel-engraved map (London 1841 34 MP map, Polona ZZK 22 869)',
		description_en=(
			'Large-format 34 MP 1841 London hand-colored engraved map "Austria" showing the Austrian Empire including '
			'Bohemia, Moravia, Galicia, Hungary, and northern Italy, published by Thomas Kelly; National Library of '
			'Poland.'
		),
		categories=('Old maps of Austria', '1841 maps'),
		author_override='Thomas Kelly (publisher, London)',
		date_override='1841',
		allow_anonymous_override=True,
	),
	CuratedBatch63Item(
		seq=12,
		stem='Bertrandus de Turre Bertrand de La Tour - Sermones medieval manuscript leaf (ca. 1401-1420 66 MP rubricated folio, Polona BJ Rkp. 1239 IV)',
		description_en=(
			'Large-format 66 MP early 15th-century Gothic two-column Latin manuscript leaf from Cardinal Bertrandus '
			'de Turre\'s (Bertrand de La Tour, ca. 1265–1332) "Sermones" with red penwork marginal flourish, written '
			'ca. 1401–1420; Jagiellonian Library, Kraków.'
		),
		categories=('15th-century manuscripts', 'Biblioteka Jagiellońska'),
		author_override='Bertrandus de Turre (Bertrand de La Tour, ca. 1265–1332)',
		date_override='1401–1420',
	),
	CuratedBatch63Item(
		seq=13,
		stem='Graduale de tempore 1439 illuminated parchment leaf with King David historiated initial A (Poland 1439 39 MP manuscript, Polona Rps 3035 V)',
		description_en=(
			'Monumental 39 MP gold-and-lapis illuminated liturgical parchment folio from a 1439 Polish "Graduale de '
			'tempore", featuring a richly gilded historiated initial "A" ("Ad te levavi animam meam") depicting King '
			'David praying to God, full acanthus floral border illumination, and four-line Gregorian chant notation; '
			'National Library of Poland.'
		),
		categories=('15th-century illuminated manuscripts', '15th-century manuscripts', 'Graduals'),
		use_artwork_template=True,
		author_override='Anonymous (15th-century Polish illuminator)',
		date_override='1439',
		allow_anonymous_override=True,
	),
	CuratedBatch63Item(
		seq=15,
		stem='Breviarium 15th-century Latin liturgical manuscript leaf with red penwork initial D (15th century, Polona Rps 8080 II)',
		description_en=(
			'15th-century two-column Gothic Latin parchment leaf from a liturgical "Breviarium", richly rubricated '
			'in red ink with a large decorative red penwork initial "D"; National Library of Poland.'
		),
		categories=('15th-century manuscripts', 'Breviaries'),
		author_override='Anonymous (15th-century scribe)',
		date_override='15th century',
		allow_anonymous_override=True,
	),
	CuratedBatch63Item(
		seq=18,
		stem='Leopold Mozart - Grundliche Violinschule fourth edition title page (Frankfurt and Leipzig 1791, Polona Mus.I.174)',
		description_en=(
			'Title page of the fourth edition ("Vierte Auflage") of Leopold Mozart\'s (1719–1787) foundational violin '
			'pedagogy treatise "Gründliche Violinschule, mit vier Kupfertafeln und einer Tabelle", published in '
			'Frankfurt and Leipzig in 1791; National Library of Poland.'
		),
		categories=('Leopold Mozart', '1791 books'),
		author_override='Leopold Mozart (1719–1787)',
		date_override='1791',
	),
	CuratedBatch63Item(
		seq=19,
		stem='Ludwig van Beethoven - Grand Trio pour le Piano-Forte Clarinette ou Violon et Violoncelle Oeuvre 11 (Offenbach Johann Andre 1805 lifetime edition, Polona Mus.II.23.653 Cim.)',
		description_en=(
			'Engraved title page of the 1805 Offenbach lifetime edition (published by Johann André) of Ludwig van '
			'Beethoven\'s (1770–1827) "Grand Trio pour le Piano-Forte, Clarinette ou Violon et Violoncelle, Oeuvre '
			'11" (Piano Trio in B-flat major, "Gassenhauer"); National Library of Poland.'
		),
		categories=('Ludwig van Beethoven', 'Sheet music'),
		author_override='Ludwig van Beethoven (1770–1827)',
		date_override='1805',
	),
	CuratedBatch63Item(
		seq=20,
		stem='Sigismond Thalberg - Fantaisie pour le piano sur La Donna del Lago de Rossini (Leipzig Breitkopf and Hartel 1841 first page, Polona Mus.III.153.827)',
		description_en=(
			'Engraved opening musical page of virtuoso pianist Sigismond Thalberg\'s (1812–1871) "Fantaisie pour le '
			'piano sur des motifs de La Donna del Lago de Rossini", published in Leipzig by Breitkopf & Härtel in '
			'1841; National Library of Poland.'
		),
		categories=('Sheet music',),
		author_override='Sigismond Thalberg (1812–1871)',
		date_override='1841',
	),
	CuratedBatch63Item(
		seq=22,
		stem='Wolfgang Amadeus Mozart - Die Zauberflote Opern-Bibliothek vocal score (Leipzig Philipp Reclam jun. 1856 title page, Polona Mus.II.24.978)',
		description_en=(
			'Title page of the 1856 Leipzig vocal score ("Opern-Bibliothek, Sechster Band") of Wolfgang Amadeus '
			'Mozart\'s (1756–1791) opera "Die Zauberflöte" (The Magic Flute), published by Philipp Reclam jun.; '
			'National Library of Poland.'
		),
		categories=('Wolfgang Amadeus Mozart', 'Die Zauberflöte', 'Sheet music'),
		author_override='Wolfgang Amadeus Mozart (1756–1791)',
		date_override='1856',
	),
	CuratedBatch63Item(
		seq=23,
		stem='Alexandre Edouard Goria - Grande Fantaisie de Concert sur Il Corsaro de Verdi Op. 48 (Mainz B. Schott ca. 1860 title page, Polona Mus.III.97.020)',
		description_en=(
			'Lithographed title page of French pianist-composer Alexandre Édouard Goria\'s (1823–1860) "Grande '
			'Fantaisie de Concert sur la Cavatine de l\'opéra de Verdi Il Corsaro" for piano, Op. 48, published in '
			'Mainz by B. Schott\'s Söhne around 1860; National Library of Poland.'
		),
		categories=('Giuseppe Verdi', 'Sheet music'),
		author_override='Alexandre Édouard Goria (1823–1860); after Giuseppe Verdi',
		date_override='ca. 1860',
	),
	CuratedBatch63Item(
		seq=24,
		stem='Georges Bizet after Joseph Haydn - Le Pianiste Chanteur Les Saisons Sur la verte colline (Paris Heugel ca. 1870 title page, Polona Mus.III.96.124)',
		description_en=(
			'Title page from the Paris Heugel collection "Le Pianiste Chanteur — Les Maîtres Allemands" transcribed '
			'for solo piano by Georges Bizet (1838–1875), featuring Joseph Haydn\'s (1732–1809) aria "Sur la verte '
			'colline" from "The Seasons", ca. 1870; National Library of Poland.'
		),
		categories=('Georges Bizet', 'Joseph Haydn', 'Sheet music'),
		author_override='Joseph Haydn (1732–1809); arranged by Georges Bizet (1838–1875)',
		date_override='ca. 1870',
	),
	CuratedBatch63Item(
		seq=25,
		stem='Julius Schulhoff - Barcarolle d apres Rossini Op. 59 (Warsaw Echo Muzyczne 1879 score page, Polona Mus.III.162.139 Cim.)',
		description_en=(
			'1879 Warsaw lithographed piano score page of Bohemian pianist-composer Julius Schulhoff\'s (1825–1898) '
			'"Barcarolle d\'après Rossini", Op. 59, published by Echo Muzyczne (censorship date 18 April 1879); '
			'National Library of Poland.'
		),
		categories=('Julius Schulhoff', 'Sheet music'),
		author_override='Julius Schulhoff (1825–1898)',
		date_override='1879',
	),
	CuratedBatch63Item(
		seq=26,
		stem='Felix Mendelssohn and Franz Liszt - Auf Flugeln des Gesanges S. 547 No. 1 (Leipzig Breitkopf and Hartel 1874-1879 title page, Polona Mus.III.86.313)',
		description_en=(
			'Title page of Franz Liszt\'s (1811–1886) solo piano transcription of Felix Mendelssohn\'s (1809–1847) '
			'"Auf Flügeln des Gesanges" (On Wings of Song, Op. 34 No. 2 / Liszt S. 547), published in Leipzig by '
			'Breitkopf & Härtel in 1874–1879; National Library of Poland.'
		),
		categories=('Franz Liszt', 'Felix Mendelssohn', 'Sheet music'),
		author_override='Felix Mendelssohn (1809–1847); transcribed by Franz Liszt (1811–1886)',
		date_override='1874–1879',
	),
	CuratedBatch63Item(
		seq=27,
		stem='Jozef Nowakowski - Fantaisie sur l opera Halka de Stanislaw Moniuszko Op. 51 (Warsaw Gebethner and Wolff ca. 1880 title page, Polona Mus.III.111.098 Cim.)',
		description_en=(
			'Ornamental title page of Polish pianist-composer Józef Nowakowski\'s (1800–1865) "Fantaisie sur '
			'l\'opéra Halka de St. Moniuszko" for piano, Op. 51, published in Warsaw by Gebethner & Wolff around '
			'1880; National Library of Poland.'
		),
		categories=('Stanisław Moniuszko', 'Halka', 'Sheet music'),
		author_override='Józef Nowakowski (1800–1865); after Stanisław Moniuszko (1819–1872)',
		date_override='ca. 1880',
	),
	CuratedBatch63Item(
		seq=28,
		stem='Gustav Lange - Fantasiestucke nach Liedern von Robert Schumann Op. 124 No. 2 Wanderlied (Wroclaw Julius Hainauer ca. 1880 chromolithograph cover, Polona Mus.III.94.203)',
		description_en=(
			'Tinted gold-and-cream chromolithograph cover of German composer Gustav Lange\'s (1830–1889) '
			'"Fantasiestücke nach Liedern von Robert Schumann", Op. 124 No. 2 ("Wanderlied"), published in Breslau '
			'(Wrocław) by Julius Hainauer around 1880; National Library of Poland.'
		),
		categories=('Gustav Lange', 'Robert Schumann', 'Sheet music'),
		author_override='Gustav Lange (1830–1889); after Robert Schumann (1810–1856)',
		date_override='ca. 1880',
	),
	CuratedBatch63Item(
		seq=29,
		stem='Stanislaw Moniuszko and Zygmunt Noskowski - Soldatenlied Piosenka zolnierza (Wroclaw Julius Hainauer ca. 1880 red-printed cover, Polona Mus.III.80.144)',
		description_en=(
			'Decorative red-printed title page of Stanisław Moniuszko\'s (1819–1872) "Soldatenlied (Piosenka '
			'żołnierza)", arranged for orchestra or piano by Zygmunt Noskowski (1846–1909) and published in Breslau '
			'(Wrocław) by Julius Hainauer around 1880; National Library of Poland.'
		),
		categories=('Stanisław Moniuszko', 'Zygmunt Noskowski', 'Sheet music'),
		author_override='Stanisław Moniuszko (1819–1872); arranged by Zygmunt Noskowski (1846–1909)',
		date_override='ca. 1880',
	),
	CuratedBatch63Item(
		seq=30,
		stem='Joseph Rummel after Giuseppe Verdi - La Traviata Maly Wirtuoz piano arrangement (Warsaw J. Muller ca. 1880 illustrated cover, Polona Mus.III.153.505)',
		description_en=(
			'Illustrated Warsaw title page ("Mały Wirtuoz") of pianist-composer Joseph Rummel\'s (1818–1880) piano '
			'arrangement of Giuseppe Verdi\'s opera "La traviata", published by J. Müller around 1880; National '
			'Library of Poland.'
		),
		categories=('Giuseppe Verdi', 'La traviata', 'Sheet music'),
		author_override='Joseph Rummel (1818–1880); after Giuseppe Verdi',
		date_override='ca. 1880',
	),
	CuratedBatch63Item(
		seq=31,
		stem='Ludwig van Beethoven - Symphonie No. 7 A-dur Op. 92 Collection Litolff orchestral score (Braunschweig Henry Litolff ca. 1890 illustrated cover, Polona Mus.III.143.282)',
		description_en=(
			'Illustrated Collection Litolff title page of the full orchestral score ("Partition d\'Orchestre") of '
			'Ludwig van Beethoven\'s (1770–1827) Symphony No. 7 in A major, Op. 92, published in Braunschweig by '
			'Henry Litolff\'s Verlag around 1890; National Library of Poland.'
		),
		categories=('Ludwig van Beethoven', 'Sheet music'),
		author_override='Ludwig van Beethoven (1770–1827)',
		date_override='ca. 1890',
	),
	CuratedBatch63Item(
		seq=32,
		stem='Pyotr Ilyich Tchaikovsky - La Dame de Pique Pikovaya Dama The Queen of Spades (Moscow P. Jurgenson 1890 first edition vocal score cover, Polona Mus.III.101.932)',
		description_en=(
			'Premiere-year 1890 Moscow first-edition bilingual French-Russian cover of Pyotr Ilyich Tchaikovsky\'s '
			'(1840–1893) opera "The Queen of Spades" ("La Dame de Pique / Пиковая дама"), published by P. Jurgenson '
			'in 1890; National Library of Poland.'
		),
		categories=('Pyotr Ilyich Tchaikovsky', 'Sheet music'),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893)',
		date_override='1890',
	),
	CuratedBatch63Item(
		seq=34,
		stem='Robert Schumann and Clara Schumann - Robert Schumanns Werke Serie V Trios (Leipzig Breitkopf and Hartel ca. 1890 title page, Polona Mus.III.82.712-5-2 Cim.)',
		description_en=(
			'Title page of Serie V, Band 2 (Piano Trios) of the authoritative Breitkopf & Härtel complete edition '
			'"Robert Schumann\'s Werke", edited by Clara Schumann (1819–1896), published in Leipzig around 1890; '
			'National Library of Poland.'
		),
		categories=('Robert Schumann', 'Clara Schumann', 'Sheet music'),
		author_override='Robert Schumann (1810–1856); edited by Clara Schumann (1819–1896)',
		date_override='ca. 1890',
	),
	CuratedBatch63Item(
		seq=35,
		stem='Pyotr Ilyich Tchaikovsky - None but the Lonely Heart Kto wie co tesknic znaczy Op. 6 No. 6 (Moscow P. Jurgenson 1893 Polish edition cover, Polona Mus.III.70.027)',
		description_en=(
			'1893 Polish-language edition cover ("Ulubione Śpiewy z towarzyszeniem fortepianu") issued by P. Jurgenson '
			'in Moscow (censorship date 11 December 1893) for Pyotr Ilyich Tchaikovsky\'s (1840–1893) romance "None '
			'but the Lonely Heart" ("Kto wie, co tęsknić znaczy..."), Op. 6 No. 6; National Library of Poland.'
		),
		categories=('Pyotr Ilyich Tchaikovsky', 'Sheet music'),
		author_override='Pyotr Ilyich Tchaikovsky (1840–1893)',
		date_override='1893',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 63 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 63 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 63 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH63_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH63_ITEMS)}] OK #{item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH63_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH63_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 63,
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
			f'UPLOADED [{order:02d}/{len(BATCH63_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 63,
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
		print(f'BATCH 63 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
