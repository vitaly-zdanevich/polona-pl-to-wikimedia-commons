'''Download full-resolution IIIF scans and upload Polona.pl Batch 33 (30 scientific treatises, historic Africa/Brazil/Mediterranean island maps, Baroque heraldry, and 19th-century Verdi/Liszt/Wagner/Grieg/Brahms music scores: including 1598 Tycho Brahe Astronomiae Instauratae Mechanica, 1650 & 1676 Kazimierz Siemienowicz Artis Magnae Artilleriae, 1652 Johannes Hevelius solar eclipse letter, 1679 Athanasius Kircher Tariffa Kircheriana, 1667 Joan Blaeu Brasilia, 1777 443 MP Nicolao Anito plan of Palermo, 1760 238 MP Delisle/Lotter Africa, 1777 192 MP Lotter Southern Africa/Cape of Good Hope, 1722 Nicolas de Fer Malta, and 1731 Matthaus Seutter Corsica) to Wikimedia Commons.

Saves deterministic upload receipts to `batch33_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch33_science_maps_heraldry/meta.json')
FULL_DIR = Path('downloads/batch33_full')
RECEIPTS_PATH = Path('batch33_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Duńczewski, Stanisław (1701-1767) Autor': 1767,
	'Seutter, Matthäus (1678-1756). Autor': 1756,
	'Seutter, Matthäus (1678-1756)': 1756,
	'Delisle, Guillaume (1675-1726). Autor': 1726,
	'Fer, Nicolas de (1646-1720)': 1720,
	'Homann, Johann Baptist (1664-1724)': 1724,
	'Lotter, Tobias Conrad (1717-1777). Autor Wydawca': 1777,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Grieg, Edvard (1843-1907)': 1907,
	'Wagner, Richard (1813-1883) Kompozytor': 1883,
	'Brahms, Johannes (1833-1897) Kompozytor': 1897,
	'Brahe, Tycho (1546-1601)': 1601,
	'Rhodius, Ambrosius (1577-1633)': 1633,
	'Ludenius, Laurentius (1592-1654) Autor': 1654,
	'Agricola, Johann (1590-1668)': 1668,
	'Siemienowicz, Kazimierz (ok. 1600-1651?) Autor': 1651,
	'Siemienowicz, Kazimierz (ok. 1600-1651?)': 1651,
	'Heweliusz, Jan (1611-1687)': 1687,
	'Kircher, Athanasius (1602-1680)': 1680,
	'Tylkowski, Wojciech (1625-1695)': 1695,
	'Radwański, Feliks (1789-1861)': 1861,
}


@dataclass(frozen=True)
class CuratedBatch33Item:
	'''Curated upload specification for one Polona Batch 33 scientific treatise, map, heraldry print, or music score.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH33_ITEMS: tuple[CuratedBatch33Item, ...] = (
	CuratedBatch33Item(
		seq=40,
		stem='Tycho Brahe - Astronomiae Instauratae Mechanica, Wandsbek 1598 hand-colored first-edition title page with armillary portrait (Polona Berol. Liber. imer. rar. Fol. 159)',
		description_en=(
			'Hand-colored first-edition title page of Tycho Brahe\'s landmark astronomical instrument treatise '
			'"Tychonis Brahe Astronomiae Instauratae Mechanica", printed at Wandsbek by Philipp von Ohr in 1598, '
			'featuring the allegorical engraved emblem and manuscript presentation inscription.'
		),
		categories=('Astronomiae instauratae mechanica', 'Tycho Brahe', 'Books about astronomy'),
		author_override='Tycho Brahe (1546–1601)',
		date_override='1598',
	),
	CuratedBatch33Item(
		seq=43,
		stem='Ambrosius Rhodius - Optica Ambrosii Rhodii cui additus est tractatus De crepusculis, Wittenberg 1611 title page (Polona SD XVII.2.7668 adl.)',
		description_en=(
			'Title page of the early 17th-century treatise on optics and atmospheric twilight "Optica Ambrosii Rhodii... '
			'Cui additus est tractatus De crepusculis" by Ambrosius Rhodius (1577–1633), printed in Wittenberg by '
			'Laurentius Seuberlich for Samuel Seelfisch, 1611.'
		),
		categories=('Books about optics', '17th-century books'),
		author_override='Ambrosius Rhodius (1577–1633)',
		date_override='1611',
	),
	CuratedBatch33Item(
		seq=44,
		stem='Laurentius Ludenius - Disputatio extraordinaria de optica, Greifswald 1614 title page (Polona SD XVII.3.12728 adl.)',
		description_en=(
			'Title page of the 1614 academic treatise on optics "Disputatio extraordinaria de optica" by Laurentius '
			'Ludenius (1592–1654), printed at the University of Greifswald.'
		),
		categories=('Books about optics', '17th-century books'),
		author_override='Laurentius Ludenius (1592–1654)',
		date_override='1614',
	),
	CuratedBatch33Item(
		seq=46,
		stem='Johann Agricola - Chirurgia Parva, Das ist Wundartzney, Nuremberg 1646 title page (Polona BJ Bien. K. II. 21)',
		description_en=(
			'Rubricated title page of the 17th-century surgical treatise "Chirurgia Parva, Das ist: Wundartzney" '
			'by German physician and alchemist Johann Agricola (1590–1668), published in Nuremberg by Wolfgang Endter, 1646.'
		),
		categories=('Books about surgery', '17th-century books'),
		author_override='Johann Agricola (1590–1668)',
		date_override='1646',
	),
	CuratedBatch33Item(
		seq=48,
		stem='Kazimierz Siemienowicz - Artis Magnae Artilleriae Pars Prima, Amsterdam 1650 first-edition half-title (Polona SD XVII.4.2024)',
		description_en=(
			'First-edition Latin half-title of Kazimierz Siemienowicz\'s pioneering artillery, pyrotechnics, and '
			'multi-stage rocketry treatise "Artis magnae artilleriae pars prima", published in Amsterdam by Ioannes '
			'Ianssonius in 1650.'
		),
		categories=('Artis Magnae Artilleriae', 'Casimir Siemienowicz', '17th-century books'),
		author_override='Kazimierz Siemienowicz (c. 1600–1651)',
		date_override='1650',
	),
	CuratedBatch33Item(
		seq=53,
		stem='Kazimierz Siemienowicz - Vollkommene Geschutz-Feuerwerck- und Buchsenmeisterey-Kunst, Frankfurt am Main 1676 Baroque engraved frontispiece (Polona SD XVII.4.2408)',
		description_en=(
			'Baroque copperplate architectural frontispiece of the 1676 German edition of Kazimierz Siemienowicz\'s '
			'artillery and rocketry treatise "Vollkommene Geschütz-Feuerwerck- und Büchsenmeisterey-Kunst", published '
			'in Frankfurt am Main by Johann David Zunner.'
		),
		categories=('Artis Magnae Artilleriae', 'Casimir Siemienowicz', '17th-century books'),
		author_override='Kazimierz Siemienowicz (c. 1600–1651)',
		date_override='1676',
	),
	CuratedBatch33Item(
		seq=50,
		stem='Johannes Hevelius - Illustribus Viris Petro Gassendo et Ismaeli Bullialdo (1652 solar eclipse letter from Gdansk), Gdansk 1652 first page (Polona BJ St. Dr. 221359 III)',
		description_en=(
			'Opening folio of astronomer Johannes Hevelius\'s 1652 printed Latin letter from Gdańsk addressed to '
			'Pierre Gassendi and Ismaël Boulliau reporting his astronomical observations of the 8 April 1652 solar eclipse.'
		),
		categories=('Johannes Hevelius', 'Books about astronomy', '17th-century books'),
		author_override='Johannes Hevelius (1611–1687)',
		date_override='1652',
	),
	CuratedBatch33Item(
		seq=54,
		stem='Athanasius Kircher - Tariffa Kircheriana sive Mensa Pythagorica expansa, Rome 1679 title page (Polona SD XVII.1.7567 II)',
		description_en=(
			'Title page of Jesuit polymath Athanasius Kircher\'s mathematical calculation manual "Tariffa Kircheriana '
			'sive Mensa Pythagorica expansa", printed in Rome by Nicolaus Angelus Tinassius in 1679.'
		),
		categories=('Athanasius Kircher', '17th-century books'),
		author_override='Athanasius Kircher (1602–1680)',
		date_override='1679',
	),
	CuratedBatch33Item(
		seq=55,
		stem='Wojciech Tylkowski - Physicae Curiosae Pars Sexta (Aristotelis Mechanica), Oliwa Monastery 1680 title page (Polona BJ Bien. B. IV. 9)',
		description_en=(
			'Title page of Part 6 ("In qua Aristotelis Mechanica Explicantur") of Polish Jesuit natural philosopher '
			'Wojciech Tylkowski\'s "Physicae Curiosae", printed at the Cistercian Abbey Press in Oliwa, 1680.'
		),
		categories=('Wojciech Tylkowski', '17th-century books'),
		author_override='Wojciech Tylkowski (1625–1695)',
		date_override='1680',
	),
	CuratedBatch33Item(
		seq=58,
		stem='Teodor Tomasz Weichardt - Anatomia to iest Nauka Poznania Czesci Ciala ludzkiego, Krakow 1793 second-edition title page (Polona SD XVIII.1.4241)',
		description_en=(
			'Title page of the second Kraków edition of Teodor Tomasz Weichardt\'s Polish-language human anatomy '
			'textbook "Anatomia to iest Nauka Poznania Części Ciała ludzkiego", printed by Antoni Ignacy Gröbel, 1793.'
		),
		categories=('Books about anatomy', '18th-century books'),
		author_override='Teodor Tomasz Weichardt (1755–after 1818)',
		date_override='1793',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=61,
		stem='Feliks Radwanski - Portrait of Rafal Jozef Czerwiakowski (Jagiellonian University professor of anatomy and surgery), 1818 stipple engraving (Polona G.9749-III)',
		description_en=(
			'Oval stipple-engraved portrait of Polish surgeon and anatomist Rafał Józef Czerwiakowski (1743–1816), '
			'professor of anatomy, surgery, and obstetrics at the Jagiellonian University, by Feliks Radwański (1789–1861), 1818.'
		),
		categories=('Rafał Czerwiakowski', 'Surgeons from Poland'),
		use_artwork_template=True,
		author_override='Feliks Radwański (1789–1861)',
		date_override='1818',
	),
	CuratedBatch33Item(
		seq=3,
		stem='Jeremias Wolff - Ein praechtiges Tombeaux vor eine Generals-Person (Baroque marble funerary monument design with heraldic coat of arms), Augsburg pre-1724 engraving (Polona G.32202-WAF.362)',
		description_en=(
			'Baroque architectural engraving depicting an ornate marble and bronze funerary monument ("Ein praechtiges '
			'Tombeaux, vor eine Generals-Person") with military trophies, heraldic coat of arms, and equestrian relief, '
			'published by Jeremias Wolff in Augsburg before 1724.'
		),
		categories=('Tombs in art', 'Jeremias Wolff', 'Baroque engravings'),
		use_artwork_template=True,
		author_override='Jeremias Wolff (1663–1724, publisher)',
		date_override='before 1724',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=4,
		stem='Stanislaw Jozef Dunczewski - Herbarz wielu domow Korony Polskiey y W. X. Litewskiego Vol. 1, Zamosc 1757 title page (Polona SD XVIII.3.1500 I)',
		description_en=(
			'Title page of Volume 1 of Stanisław Józef Duńczewski\'s Polish-Lithuanian heraldic armorial "Herbarz wielu '
			'domow Korony Polskiey y W. X. Litewskiego", printed at the Zamość Academy Press in 1757.'
		),
		categories=('Armorials of Poland', 'Heraldry of Poland', '18th-century books'),
		author_override='Stanisław Józef Duńczewski (1701–1767)',
		date_override='1757',
	),
	CuratedBatch33Item(
		seq=23,
		stem='Joan Blaeu - Brasilia (Hand-colored 17th-century map of Brazil with royal arms and Atlantic sailing ships), Amsterdam 1667 map (Polona ZZK 23 462)',
		description_en=(
			'Hand-colored 17th-century copperplate map "Brasilia" oriented with west at top, depicting Portuguese Brazil '
			'with decorative cartouches, royal coat of arms, compass roses, and sailing ships, published by Joan Blaeu in '
			'Amsterdam, 1667.'
		),
		categories=('Old maps of Brazil', 'Joan Blaeu'),
		author_override='Joan Blaeu (1596–1673)',
		date_override='1667',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=7,
		stem='Matthaus Seutter and Tobias Conrad Lotter - Africa juxta navigationes et observationes recentissimas, Augsburg ca. 1740 hand-colored map (Polona ZZK 8 812)',
		description_en=(
			'Hand-colored 18th-century map "Africa : juxta navigationes et observat. recentissimas aucta correcta et in '
			'sua Regna et Status divisa" with allegorical cartouche depicting African wildlife and figures, drawn by '
			'Matthäus Seutter (1678–1756) and published by Tobias Conrad Lotter in Augsburg, ca. 1740.'
		),
		categories=('Old maps of Africa', 'Matthäus Seutter', 'Tobias Conrad Lotter'),
		author_override='Matthäus Seutter (1678–1756); Tobias Conrad Lotter (1717–1777)',
		date_override='ca. 1740',
	),
	CuratedBatch33Item(
		seq=8,
		stem='Guillaume Delisle and Tobias Conrad Lotter - Africa concinnata secundum observationes Academiae Regalis Scientiarum, Augsburg ca. 1760 hand-colored map (Polona ZZK 1 751)',
		description_en=(
			'High-resolution hand-colored 18th-century map of Africa "Africa concinnata secundum observationes membror. '
			'Acad. Regal. Scientiarum" by French royal cartographer Guillaume Delisle (1675–1726), engraved and published '
			'by Tobias Conrad Lotter in Augsburg, ca. 1760.'
		),
		categories=('Old maps of Africa', 'Guillaume Delisle', 'Tobias Conrad Lotter'),
		author_override='Guillaume Delisle (1675–1726); Tobias Conrad Lotter (1717–1777)',
		date_override='ca. 1760',
	),
	CuratedBatch33Item(
		seq=26,
		stem='Tobias Conrad Lotter - Africae pars Meridionalis cum Promontorio Bonae Spei (Map of Southern Africa and Cape of Good Hope with Table Bay inset), Augsburg ca. 1777 hand-colored map (Polona ZZK 12 197)',
		description_en=(
			'Hand-colored 18th-century map of Southern Africa and the Cape of Good Hope "Africae pars Meridionalis cum '
			'Promontorio Bonae Spei", including detailed inset plans of Table Bay, the Cape fortress, and coastal anchorages, '
			'by Tobias Conrad Lotter (1717–1777), Augsburg, ca. 1777.'
		),
		categories=('Old maps of Southern Africa', 'Old maps of South Africa', 'Tobias Conrad Lotter'),
		author_override='Tobias Conrad Lotter (1717–1777)',
		date_override='ca. 1777',
	),
	CuratedBatch33Item(
		seq=9,
		stem='Geographisches Institut Weimar - Charte von Nord-Africa nach den neuesten Entdeckungen, Weimar 1809 map (Polona ZZK 695)',
		description_en=(
			'Early 19th-century hand-colored copperplate map "Charte von Nord-Africa : nach den neuesten Entdeckungen" '
			'covering the Maghreb, Sahara, Egypt, and Mediterranean coast, published by the Geographisches Institut in '
			'Weimar, 1809.'
		),
		categories=('Old maps of North Africa', 'Old maps of Africa'),
		author_override='Geographisches Institut Weimar',
		date_override='1809',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=11,
		stem='Nicolas de Fer - L Isle de Malthe et celles de Goze et de Comino (Map of Malta, Gozo and Comino with Valletta inset), Paris 1722 map (Polona ZZK 13 226)',
		description_en=(
			'Detailed 18th-century copperplate map of Malta, Gozo, and Comino "L\'Isle de Malthe : et celles de Goze et '
			'de Comino" showing coastal watchtowers, harbors, and an inset plan of Valletta, by French geographer '
			'Nicolas de Fer (1646–1720), published in Paris, 1722.'
		),
		categories=('Old maps of Malta', 'Nicolas de Fer'),
		author_override='Nicolas de Fer (1646–1720)',
		date_override='1722',
	),
	CuratedBatch33Item(
		seq=12,
		stem='Johann Baptist Homann - Statuum totius Italiae novissima repraesentatio geographica (Italy with Sicily, Sardinia, Corsica and Malta), Nuremberg ca. 1730 hand-colored map (Polona ZZK 791)',
		description_en=(
			'Hand-colored 18th-century map of the Italian states "Statuum totius Italiae novissima repraesentatio '
			'geographica : simul exhibens insulas Siciliae, Sardiniae, Corsicae et Malta" by Johann Baptist Homann '
			'(1664–1724), Nuremberg, ca. 1730.'
		),
		categories=('Old maps of Italy', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='ca. 1730',
	),
	CuratedBatch33Item(
		seq=13,
		stem='Matthaus Seutter - Insula Corsica (Hand-colored 18th-century map of Corsica under the Republic of Genoa), Augsburg ca. 1731 map (Polona ZZK 3 438)',
		description_en=(
			'Hand-colored 18th-century map of Corsica "Insula Corsica, olim regni titulo insignis, nunc Genuensis '
			'Reipublicae potestati subjecta" with decorative heraldic cartouche, by Matthäus Seutter (1678–1756), '
			'Augsburg, ca. 1731.'
		),
		categories=('Old maps of Corsica', 'Matthäus Seutter'),
		author_override='Matthäus Seutter (1678–1756)',
		date_override='ca. 1731',
	),
	CuratedBatch33Item(
		seq=14,
		stem='Antonio Borg (attributed) - Piano della riviera o sia costa del Regno di Tunisi (Nautical chart of Tunisia and western Sicily), ca. 1768 map (Polona ZZK 23 977)',
		description_en=(
			'18th-century Mediterranean hydrographic chart "Piano della riviera o sia costa del Regno di Tunisi" '
			'spanning the Tunisian coastline from Tabarka to Djerba together with western Sicily and adjacent islands, '
			'attributed to Antonio Borg, ca. 1768.'
		),
		categories=('Old maps of Tunisia', 'Old maps of Sicily'),
		author_override='Antonio Borg (attributed, active 18th century)',
		date_override='ca. 1768',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=16,
		stem='Nicolao Anito - Pianta geometrica e novella della Citta di Palermo (Detailed 18th-century architectural plan of Palermo, Sicily), ca. 1777 map (Polona ZZK 3 815)',
		description_en=(
			'Large-scale 18th-century copperplate city plan of Palermo, Sicily "Pianta geometrica e novella secondo '
			'lo Stato presente della Città di Palermo Capitale del Regno di Sicilia" showing the historic center, '
			'harbor mole, fortifications, and surrounding countryside, by Nicolao Anito, ca. 1777.'
		),
		categories=('Old maps of Palermo', 'Old maps of Sicily'),
		author_override='Nicolao Anito (active 18th century)',
		date_override='ca. 1777',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=19,
		stem='Geographisches Institut Weimar - Charte von Sicilien und Malta, Weimar 1808 hand-colored map (Polona ZZK 515)',
		description_en=(
			'Hand-colored early 19th-century copperplate map "Charte von Sicilien und Malta" with an inset of the '
			'Maltese islands, published by the Geographisches Institut in Weimar, 1808.'
		),
		categories=('Old maps of Sicily', 'Old maps of Malta'),
		author_override='Geographisches Institut Weimar',
		date_override='1808',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=20,
		stem='Robert Wilkinson - Dominions of the King of Sardinia (Piedmont, Savoy and Kingdom of Sardinia), London 1808 hand-colored map (Polona ZZK 23 041)',
		description_en=(
			'Hand-colored early 19th-century British copperplate map "Dominions of the King of Sardinia : contain the '
			'island & Kingdom of Sardinia" including Piedmont and Savoy, published in London by Robert Wilkinson, 1808.'
		),
		categories=('Old maps of Sardinia', 'Old maps of Italy'),
		author_override='Robert Wilkinson (d. 1825, publisher)',
		date_override='1808',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=27,
		stem='G. W. Marks after Giuseppe Verdi - Potpourri pour le Piano a 4 mains sur I Vespri Siciliani Op. 156, Hamburg ca. 1850 lithographed title page (Polona Mus.III.94.778)',
		description_en=(
			'Ornamental blue-printed lithographed title page of G. W. Marks\'s four-hand piano potpourri Op. 156 on '
			'themes from Giuseppe Verdi\'s opera "I Vespri Siciliani", published in Hamburg by A. Cranz, mid-19th century.'
		),
		categories=('I vespri siciliani', 'Sheet music of Giuseppe Verdi'),
		author_override='G. W. Marks (arranger) after Giuseppe Verdi (1813–1901)',
		date_override='ca. 1855',
		allow_anonymous_override=True,
	),
	CuratedBatch33Item(
		seq=29,
		stem='Franz Liszt after Richard Wagner - Spinnerlied aus Der fliegende Hollander S. 440, Leipzig Breitkopf and Hartel ca. 1860-1867 score cover (Polona Mus.III.96.987)',
		description_en=(
			'Early Leipzig edition cover of Franz Liszt\'s concert piano transcription "Spinnerlied aus Der fliegende '
			'Holländer von Rich. Wagner" (S. 440), published by Breitkopf & Härtel, 1860–1867.'
		),
		categories=('Sheet music of Franz Liszt', 'Sheet music of Richard Wagner'),
		author_override='Franz Liszt (1811–1886) after Richard Wagner (1813–1883)',
		date_override='1860–1867',
	),
	CuratedBatch33Item(
		seq=31,
		stem='Edvard Grieg - Album fur Mannergesang nach norwegischen Volksweisen Op. 30, Leipzig C. F. Peters ca. 1880 illustrated score cover (Polona Mus.II.24.365)',
		description_en=(
			'Illustrated rose-printed German edition cover of Edvard Grieg\'s "Album für Männergesang nach norwegischen '
			'Volksweisen" Op. 30 (German translation by Wilhelm Henzen, 1850–1910), published in Leipzig by C. F. Peters, ca. 1880.'
		),
		categories=('Sheet music of Edvard Grieg',),
		author_override='Edvard Grieg (1843–1907)',
		date_override='ca. 1880',
	),
	CuratedBatch33Item(
		seq=32,
		stem='Richard Wagner - Siegfried (Four-hand piano reduction by Albert Heintz), Mainz Schott ca. 1880 score cover (Polona Mus.III.92.267)',
		description_en=(
			'Lifetime Mainz edition cover of Richard Wagner\'s music drama "Siegfried" arranged for four-hand piano '
			'by Albert Heintz (1822–1911), published by B. Schott\'s Söhne, ca. 1880.'
		),
		categories=('Siegfried (opera)', 'Sheet music of Richard Wagner'),
		author_override='Richard Wagner (1813–1883); arranged by Albert Heintz (1822–1911)',
		date_override='ca. 1880',
	),
	CuratedBatch33Item(
		seq=37,
		stem='Johannes Brahms - Funf Lieder fur eine tiefere Stimme mit Begleitung des Pianoforte Op. 105, Berlin N. Simrock 1889 first-edition cover (Polona Mus.III.91.538)',
		description_en=(
			'Original Berlin edition ("Original-Ausgabe") cover of Johannes Brahms\'s "Fünf Lieder für eine tiefere '
			'Stimme mit Begleitung des Pianoforte" Op. 105, published by N. Simrock in 1889.'
		),
		categories=('Sheet music of Johannes Brahms',),
		author_override='Johannes Brahms (1833–1897)',
		date_override='1889',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load previously recorded Batch 33 upload receipts if present.'''
	if not RECEIPTS_PATH.exists():
		return []
	return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Atomically persist Batch 33 upload receipts to disk.'''
	tmp = RECEIPTS_PATH.with_suffix('.tmp')
	tmp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
	tmp.replace(RECEIPTS_PATH)


def file_hashes(path: Path) -> tuple[str, str]:
	'''Compute SHA-1 and SHA-256 hex digests for a local image file.'''
	h1 = hashlib.sha1()
	h256 = hashlib.sha256()
	with path.open('rb') as fh:
		for chunk in iter(lambda: fh.read(1 << 20), b''):
			h1.update(chunk)
			h256.update(chunk)
	return h1.hexdigest(), h256.hexdigest()


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 33 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH33_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH33_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH33_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH33_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 33,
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
			f'UPLOADED [{order:02d}/{len(BATCH33_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 33,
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
		print(f'BATCH 33 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
