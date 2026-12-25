'''Download full-resolution IIIF scans and upload Polona.pl Batch 47 (26 museum-grade 1591-1893 Renaissance/Enlightenment mathematics, mechanics & Vilnius Academy treatises, monumental 78-381 MP global/European maps, and 19th-century Romantic opera scores: including 1591 Vilnius Andrzej Jurgiewicz, 1621 Mainz Bernardino Baldi In mechanica Aristotelis with Collegium Maius Kraków provenance, 1658 Frankfurt Henryk Martini Dantiscanus, 1753 Vilnius Tomasz Żebrowski Specimen mathematicum, 1760 Vilnius Józef Marquart, 1765 Warsaw mechanics theses, 1766 Vilnius/Grodno geometry theses, 1774 Warsaw Benjamin Hederich Arytmetyka, 1672 78 MP Merian Heirs Second Northern War Vistula-San siege map, ca. 1781 London John Fielding Partition of Poland map, 1804 170 MP Kraków cadastral plan of Mogilnica, 1810 Madrid 381 MP Dirección Hidrográfica Carta esférica of interior South America, 1825 Weimar 225 MP Carl Ferdinand Weiland Russian Empire in Europe/Asia/Alaska map, plus 1843-1893 Romantic opera scores by Józef Nowakowski/Bellini, Franz Liszt/Meyerbeer Le Prophète & Gounod Faust, Alexandre Goria/Donizetti, Alexandre Artôt/Bellini, Adolf Rzepko/Moniuszko, Joseph Ascher/Donizetti, Wilhelm Krüger/Moniuszko, Georges Bizet, Gustav Lange/Carmen, František Ondříček/Smetana, and Bedřich Smetana 1893 Berlin Art Nouveau chromolithographic cover of Zwei Wittwen / The Two Widows) to Wikimedia Commons.

Saves deterministic upload receipts to `batch47_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch47_world_maps_science_opera/meta.json')
FULL_DIR = Path('downloads/batch47_full')
RECEIPTS_PATH = Path('batch47_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Jurgiewicz, Andrzej (1560-1604)': 1604,
	'Baldi, Bernardino (1553-1617)': 1617,
	'Martini, Henryk (1612-1675)': 1675,
	'Żebrowski, Tomasz Przewodniczący': 1758,
	'Marquart, Józef (1739-1797) Autor': 1797,
	'Hederich, Beniamin (1675-1748) Autor': 1748,
	'Weiland, Carl Ferdinand (1782-1847)': 1847,
	'Nowakowski, Józef (1800-1865)': 1865,
	'Liszt, Ferenc (1811-1886) Kompozytor': 1886,
	'Liszt, Ferenc (1811-1886)': 1886,
	'Goria, Alexandre Édouard (1823-1860)': 1860,
	'Artôt, Alexandre (1815-1845)': 1845,
	'Rzepko, Adolf (1825-1892)': 1892,
	'Ascher, Joseph (1829-1869) Kompozytor': 1869,
	'Krüger, Wilhelm (1820-1883)': 1883,
	'Bizet, Georges (1838-1875). Kompozytor': 1875,
	'Lange, Gustav (1830-1889). Kompozytor': 1889,
	'Ondříček, František (1857-1922)': 1922,
	'Smetana, Bedřich (1824-1884)': 1884,
}


@dataclass(frozen=True)
class CuratedBatch47Item:
	'''Curated upload specification for one Polona Batch 47 treatise, monumental map, or opera score.'''

	seq: int
	stem: str
	description_en: str
	categories: tuple[str, ...]
	page_index: int = 0
	use_artwork_template: bool = False
	author_override: str = ''
	date_override: str = ''
	allow_anonymous_override: bool = False


BATCH47_ITEMS: tuple[CuratedBatch47Item, ...] = (
	CuratedBatch47Item(
		seq=1,
		stem='Andrzej Jurgiewicz - Anatomia libelli famosi et scurrilis Andreae Volani (Vilnius Academic Press 1591 Counter-Reformation polemic title page, Polona SD XVI.Qu.629 adl.)',
		description_en=(
			'Title page of Vilnius canon Andrzej Jurgiewicz\'s (1560–1604) 1591 Counter-Reformation polemic '
			'against Lithuanian Calvinist leader Andrzej Wolan ("Anatomia libelli famosi et scurrilis Andreae '
			'Volani"), printed in Vilnius at the Academic Press, 1591.'
		),
		categories=('16th-century books', 'Vilnius University'),
		author_override='Andrzej Jurgiewicz (1560–1604)',
		date_override='1591',
	),
	CuratedBatch47Item(
		seq=2,
		stem='Bernardino Baldi - In mechanica Aristotelis problemata exercitationes (Mainz 1621 mechanics treatise title page with Collegium Maius Krakow provenance, Polona BJ St. Dr. 593937 II)',
		description_en=(
			'Title page with woodcut lever diagram and Collegium Maius Kraków provenance inscription of Italian '
			'mathematician Bernardino Baldi\'s (1553–1617) landmark mechanics commentary "In mechanica Aristotelis '
			'problemata exercitationes", printed in Mainz by the Widow of Johann Albin, 1621; Jagiellonian '
			'Library, Kraków.'
		),
		categories=('17th-century books', 'Bernardino Baldi', 'Books about physics', 'Biblioteka Jagiellońska'),
		author_override='Bernardino Baldi (1553–1617)',
		date_override='1621',
	),
	CuratedBatch47Item(
		seq=3,
		stem='Henryk Martini (Henricus Martinius Dantiscanus) - Anatomia urinae galeno-spagyrica (Frankfurt Georg Fickwirt 1658 medical treatise title page, Polona SD XVII.1.61)',
		description_en=(
			'Title page of Gdańsk physician Henryk Martini\'s (1612–1675) medical and iatrochemical treatise '
			'"Anatomia urinae galeno-spagyrica ex doctrina Hippocratis et Galeni nec non recentiorum chymicorum", '
			'published in Frankfurt by Georg Fickwirt, 1658.'
		),
		categories=('17th-century books', 'Books about medicine'),
		author_override='Henryk Martini (1612–1675)',
		date_override='1658',
	),
	CuratedBatch47Item(
		seq=4,
		stem='Tomasz Zebrowski - Specimen mathematicum ex arithmetica geometria trigonometria et algebra (Vilnius Academy 1753 mathematics thesis title page, Polona SD XVIII.2.181)',
		description_en=(
			'Title page of the 1753 Vilnius University mathematical examination thesis "Specimen mathematicum, ex '
			'arithmetica, geometria, trigonometria, et algebra", presided over by Jesuit astronomer and '
			'mathematician Tomasz Żebrowski (1714–1758), founder of the Vilnius University Astronomical '
			'Observatory.'
		),
		categories=('18th-century books', 'Tomasz Żebrowski', 'Vilnius University', 'Books about mathematics'),
		author_override='Tomasz Żebrowski (1714–1758)',
		date_override='1753',
	),
	CuratedBatch47Item(
		seq=5,
		stem='Jozef Marquart - Propositiones Mathematicas Ex Algebra Sectionibus Conicis Cosmographia Gnomonica (Vilnius Piarist Press 1760 title page, Polona SD XVIII.3.507)',
		description_en=(
			'Title page of Vilnius Piarist College mathematical theses covering algebra, conic sections, '
			'cosmography, gnomonics, and military architecture ("Propositiones Mathematicas"), dedicated to '
			'Andrzej Ogiński and compiled by Józef Marquart (1739–1797), Vilnius: Piarist Press, 1760.'
		),
		categories=('18th-century books', 'Books about mathematics'),
		author_override='Józef Marquart (1739–1797)',
		date_override='1760',
	),
	CuratedBatch47Item(
		seq=6,
		stem='Conclusiones Philosophicae Ex Mechanica (Warsaw Jesuit Press 1765 Enlightenment physics broadsheet, Polona BJ St. Dr. 52448 I)',
		description_en=(
			'1765 Warsaw Jesuit Press academic physics thesis sheet "Conclusiones Philosophicae Ex Mechanica", '
			'discussing free fall, inclined planes, and pendulums; Jagiellonian Library, Kraków.'
		),
		categories=('18th-century books', 'Books about physics', 'Biblioteka Jagiellońska'),
		date_override='1765',
		allow_anonymous_override=True,
	),
	CuratedBatch47Item(
		seq=7,
		stem='Propositiones mathematicae ex geometria plana et solida et trigonometria (Vilnius Jesuit Academic Press for Grodno Studium Generale 1766 title page, Polona SD XVIII.2.72)',
		description_en=(
			'Title page of 1766 Enlightenment mathematical theses in plane and solid geometry, trigonometry, and '
			'mathematical analysis presented at the Franciscan Studium Generale in Grodno and printed at the '
			'Vilnius University Jesuit Academic Press.'
		),
		categories=('18th-century books', 'Vilnius University', 'Books about mathematics'),
		date_override='1766',
		allow_anonymous_override=True,
	),
	CuratedBatch47Item(
		seq=8,
		stem='Benjamin Hederich - Arytmetyka dla mlodzi szkolney (Warsaw Michal Groll 1774 Polish Enlightenment arithmetic textbook title page, Polona SD XVIII.1.1592)',
		description_en=(
			'Title page of the Polish translation of German lexicographer and educator Benjamin Hederich\'s '
			'(1675–1748) arithmetic schoolbook ("Arytmetyka podług reguł jmc. pana Beniamina Hederichsa... dla '
			'młodzi szkolney"), published in Warsaw by Michał Gröll, 1774.'
		),
		categories=('18th-century books', 'Benjamin Hederich', 'Books about mathematics'),
		author_override='Benjamin Hederich (1675–1748)',
		date_override='1774',
	),
	CuratedBatch47Item(
		seq=9,
		stem='Matthaus Merian Heirs - Abbildung desz Schwedischen und Pollischen Feldlager am Weixel und San (Frankfurt 1672 78 MP Second Northern War Vistula-San military map, Polona ZZK 18 651)',
		description_en=(
			'Detailed 1672 Theatrum Europaeum copperplate military map depicting the 1656 Second Northern War '
			'(Deluge) Swedish and Polish-Lithuanian fortified camps at the confluence of the Vistula and San '
			'rivers near Sandomierz, published in Frankfurt by the Heirs of Matthäus Merian.'
		),
		categories=('Old maps of Poland', 'Second Northern War', 'Matthäus Merian'),
		date_override='1672',
		allow_anonymous_override=True,
	),
	CuratedBatch47Item(
		seq=10,
		stem='John Fielding - Poland shewing the claims of Austria Russia and Prussia (London ca. 1781 hand-colored First Partition of Poland map, Polona ZZK 54 831 A)',
		description_en=(
			'Hand-colored ca. 1781 London map published by John Fielding illustrating the territorial boundaries '
			'of the First Partition of Poland ("Poland shewing the claims of Austria, Russia & Prussia").'
		),
		categories=('Old maps of Poland',),
		date_override='ca. 1781',
		allow_anonymous_override=True,
	),
	CuratedBatch47Item(
		seq=11,
		stem='Plan uber das Kameral Dorfen Mogilnica (Krakow 1804 170 MP hand-colored manuscript cadastral map, Polona ZZK 2 043)',
		description_en=(
			'Monumental 170 MP hand-colored 1804 Habsburg-era manuscript economic and cadastral survey plan of '
			'the royal estate village of Mogilnica ("Plan uiber das Kameral Dorfen Mogilnica"), Kraków, 1804.'
		),
		categories=('Old maps of Poland',),
		date_override='1804',
		allow_anonymous_override=True,
	),
	CuratedBatch47Item(
		seq=12,
		stem='Carta esferica de la parte interior de la America meridional (Madrid Direccion Hidrografica 1810 381 MP Spanish copperplate map of Argentina Chile and the Andes road, Polona ZZK 3 489)',
		description_en=(
			'Monumental 381 MP archival scan of the 1810 Spanish Royal Hydrographic Directorate engraved chart '
			'"Carta esférica de la parte interior de la América meridional", mapping the trans-Andean royal road '
			'linking Valparaíso, Santiago de Chile, Mendoza, Córdoba, and Buenos Aires across South America '
			'based on astronomical observations by Bauzá and Espinosa, Madrid: Dirección Hidrográfica, 1810.'
		),
		categories=('Old maps of South America', 'Old maps of Argentina', 'Old maps of Chile'),
		date_override='1810',
		allow_anonymous_override=True,
	),
	CuratedBatch47Item(
		seq=13,
		stem='Carl Ferdinand Weiland - General Charte des Russischen Reichs in Europa Asien und America (Weimar 1825 225 MP hand-colored map of the Russian Empire and Russian Alaska, Polona ZZK 2 962)',
		description_en=(
			'Monumental 225 MP archival scan of German cartographer Carl Ferdinand Weiland\'s (1782–1847) '
			'hand-colored 1825 map of the entire Russian Empire across Eastern Europe, Siberia, Kamchatka, and '
			'Russian America (Alaska) ("General Charte des Russischen Reichs in Europa, Asien und America"), '
			'published in Weimar by the Geographisches Institut, 1825.'
		),
		categories=('Old maps of Russia', 'Old maps of Alaska', 'Carl Ferdinand Weiland'),
		author_override='Carl Ferdinand Weiland (1782–1847)',
		date_override='1825',
	),
	CuratedBatch47Item(
		seq=14,
		stem='Jozef Nowakowski after Vincenzo Bellini - Polonaise sur des motifs favoris de l opera Norma (Warsaw Fr. Spiess 1843 piano score, Polona Mus.II.21.790 Cim.)',
		description_en=(
			'Opening engraved page of Polish pianist and Chopin confidant Józef Nowakowski\'s (1800–1865) '
			'"Polonaise sur des motifs favoris de l\'opéra Norma de Bellini", published in Warsaw by Fr. Spiess '
			'& Comp., 1843.'
		),
		categories=('Sheet music', 'Józef Nowakowski', 'Norma (opera)', 'Vincenzo Bellini'),
		author_override='Józef Nowakowski (1800–1865); after Vincenzo Bellini (1801–1835)',
		date_override='1843',
	),
	CuratedBatch47Item(
		seq=15,
		stem='Franz Liszt after Giacomo Meyerbeer - Illustrations du Prophete No. 2 Les Patineurs Scherzo (Leipzig Breitkopf and Hartel 1850 first edition title page, Polona Mus.III.91.835)',
		description_en=(
			'First edition title page of Franz Liszt\'s (1811–1886) virtuoso piano paraphrase "Illustrations du '
			'Prophète de Giacomo Meyerbeer, No. 2: Les Patineurs (Scherzo)" (S. 414/2), published in Leipzig by '
			'Breitkopf & Härtel, 1850.'
		),
		categories=('Sheet music', 'Franz Liszt', 'Le prophète', 'Giacomo Meyerbeer'),
		author_override='Franz Liszt (1811–1886); after Giacomo Meyerbeer (1791–1864)',
		date_override='1850',
	),
	CuratedBatch47Item(
		seq=16,
		stem='Alexandre Goria after Gaetano Donizetti - Nocturne de soiree sur Una Furtiva Lagrima Op. 34 (Mainz B. Schott ca. 1850 lithographic title page, Polona Mus.III.75.323)',
		description_en=(
			'Romantic ornamental title page of French pianist Alexandre Édouard Goria\'s (1823–1860) "Nocturne '
			'de soirée sur Una Furtiva Lagrima de Donizetti, Op. 34" (from "L\'elisir d\'amore"), published in '
			'Mainz by B. Schott\'s Söhne, ca. 1850.'
		),
		categories=('Sheet music', 'Alexandre Goria', 'Gaetano Donizetti'),
		author_override='Alexandre Édouard Goria (1823–1860); after Gaetano Donizetti (1797–1848)',
		date_override='ca. 1850',
	),
	CuratedBatch47Item(
		seq=17,
		stem='Franz Liszt after Giacomo Meyerbeer - Illustrations du Prophete No. 3 Pastorale Appel aux armes (Leipzig Breitkopf and Hartel 1850 first edition title page, Polona Mus.III.91.836)',
		description_en=(
			'First edition title page of Franz Liszt\'s (1811–1886) virtuoso piano paraphrase "Illustrations du '
			'Prophète de Giacomo Meyerbeer, No. 3: Pastorale, Appel aux armes" (S. 414/3), published in Leipzig '
			'by Breitkopf & Härtel, 1850.'
		),
		categories=('Sheet music', 'Franz Liszt', 'Le prophète', 'Giacomo Meyerbeer'),
		author_override='Franz Liszt (1811–1886); after Giacomo Meyerbeer (1791–1864)',
		date_override='1850',
	),
	CuratedBatch47Item(
		seq=18,
		stem='Franz Liszt after Charles Gounod - Valse de l opera Faust (Berlin Bote and Bock 1861 first edition title page, Polona Mus.III.83.349)',
		description_en=(
			'First edition Berlin Bote & Bock title page of Franz Liszt\'s (1811–1886) celebrated concert '
			'paraphrase "Valse de l\'opéra Faust de Gounod" (S. 407), 1861.'
		),
		categories=('Sheet music', 'Franz Liszt', 'Faust (opera)', 'Charles Gounod'),
		author_override='Franz Liszt (1811–1886); after Charles Gounod (1818–1893)',
		date_override='1861',
	),
	CuratedBatch47Item(
		seq=19,
		stem='Alexandre Artot after Vincenzo Bellini - Souvenir de Bellini Fantaisie brillante for violin and piano (Mainz B. Schott ca. 1880 title page, Polona Mus.III.116.411)',
		description_en=(
			'Mainz B. Schott\'s Söhne edition title page of Belgian virtuoso violinist Alexandre Artôt\'s '
			'(1815–1845) "Souvenir de Bellini: fantaisie brillante pour violon avec accompagnement de piano", '
			'ca. 1880.'
		),
		categories=('Sheet music', 'Vincenzo Bellini'),
		author_override='Alexandre Artôt (1815–1845); after Vincenzo Bellini (1801–1835)',
		date_override='ca. 1880',
	),
	CuratedBatch47Item(
		seq=20,
		stem='Adolf Rzepko after Stanislaw Moniuszko - Portefeuille des jeunes pianistes Op. 12 No. 10 Jawnuta (Warsaw Gebethner and Wolff ca. 1880 title page, Polona Mus.III.118.708-10)',
		description_en=(
			'Warsaw Gebethner & Wolff title page of Czech-Polish composer and conductor Adolf Rzepko\'s '
			'(1825–1892) piano transcription "Portefeuille des jeunes pianistes, Op. 12, No. 10: Jawnuta de '
			'St. Moniuszko", ca. 1880.'
		),
		categories=('Sheet music', 'Stanisław Moniuszko'),
		author_override='Adolf Rzepko (1825–1892); after Stanisław Moniuszko (1819–1872)',
		date_override='ca. 1880',
	),
	CuratedBatch47Item(
		seq=21,
		stem='Joseph Ascher after Gaetano Donizetti - La favorite Morceau de concert Op. 74 (Mainz B. Schott ca. 1880 illustrated title page, Polona Mus.III.88.209)',
		description_en=(
			'Illustrated lithographic title page of Dutch-French pianist Joseph Ascher\'s (1829–1869) "La '
			'favorite de Donizetti: morceau de concert pour piano, Op. 74", Mainz: B. Schott\'s Söhne, ca. 1880.'
		),
		categories=('Sheet music', 'Joseph Ascher', 'Gaetano Donizetti'),
		author_override='Joseph Ascher (1829–1869); after Gaetano Donizetti (1797–1848)',
		date_override='ca. 1880',
	),
	CuratedBatch47Item(
		seq=22,
		stem='Wilhelm Kruger after Stanislaw Moniuszko - Le cosaque melodie de Moniuszko Op. 123 (Warsaw Gebethner and Wolff 1888 Album du Pianiste title page, Polona Mus.III.154.194)',
		description_en=(
			'Warsaw Gebethner & Wolff "Album du Pianiste" title page of Württemberg court pianist Wilhelm '
			'Krüger\'s (1820–1883) transcription-fantasy "Le cosaque: mélodie de Moniuszko, Op. 123", Warsaw, '
			'1888.'
		),
		categories=('Sheet music', 'Stanisław Moniuszko'),
		author_override='Wilhelm Krüger (1820–1883); after Stanisław Moniuszko (1819–1872)',
		date_override='1888',
	),
	CuratedBatch47Item(
		seq=23,
		stem='Georges Bizet - Bak (La Toupie) Impromptu Op. 22 No. 2 from Jeux d enfants (Warsaw Echo Muzyczne 1888 ornate title page, Polona Mus.III.80.052)',
		description_en=(
			'Ornate Warsaw "Echo Muzyczne, Teatralne i Artystyczne" title page of Georges Bizet\'s (1838–1875) '
			'"Bąk (La Toupie): Impromptu Op. 22, No. 2" from "Jeux d\'enfants" for piano four hands, Warsaw, '
			'1888.'
		),
		categories=('Sheet music', 'Georges Bizet'),
		author_override='Georges Bizet (1838–1875)',
		date_override='1888',
	),
	CuratedBatch47Item(
		seq=24,
		stem='Gustav Lange after Georges Bizet - Habanera de l opera Carmen Op. 267 (Moscow P. Jurgenson ca. 1890 title page, Polona Mus.III.85.148)',
		description_en=(
			'Moscow P. Jurgenson edition title page of German composer Gustav Lange\'s (1830–1889) "Habanera de '
			'l\'opéra \'Carmen\' de Bizet (Fantaisie-Transcription, Op. 267)", ca. 1890.'
		),
		categories=('Sheet music', 'Gustav Lange', 'Georges Bizet', 'Carmen'),
		author_override='Gustav Lange (1830–1889); after Georges Bizet (1838–1875)',
		date_override='ca. 1890',
	),
	CuratedBatch47Item(
		seq=25,
		stem='Frantisek Ondricek after Bedrich Smetana - Fantasie uber Motive von F. Smetana Op. 9 (Leipzig N. Simrock 1886-1891 violin and piano score, Polona Mus.III.146.993)',
		description_en=(
			'Opening engraved page of Czech violinist and composer František Ondříček\'s (1857–1922) "Fantasie '
			'über Motive von F. Smetana für Violine und Piano, Op. 9", Leipzig: N. Simrock, 1886–1891.'
		),
		categories=('Sheet music', 'František Ondříček', 'Bedřich Smetana'),
		author_override='František Ondříček (1857–1922); after Bedřich Smetana (1824–1884)',
		date_override='1886–1891',
	),
	CuratedBatch47Item(
		seq=26,
		stem='Bedrich Smetana - Zwei Wittwen (Dve vdovy - The Two Widows) comic opera (Berlin Ed. Bote and G. Bock 1893 chromolithographic vocal score cover, Polona Mus.III.106.900)',
		description_en=(
			'Vibrant floral Art Nouveau chromolithographic cover of the bilingual German-Czech vocal score of '
			'Bedřich Smetana\'s (1824–1884) comic opera "Zwei Wittwen / Dvě vdovy" ("The Two Widows", libretto '
			'by Emanuel Züngel, German adaptation by Max Kalbeck), Berlin: Ed. Bote & G. Bock, 1893.'
		),
		categories=('Sheet music', 'Bedřich Smetana', 'The Two Widows'),
		author_override='Bedřich Smetana (1824–1884); libretto Emanuel Züngel (1840–1894)',
		date_override='1893',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 47 upload receipts from disk if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 47 upload receipts to disk.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Polona Batch 47 scans, validate rights, and upload to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=180)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH47_ITEMS, 1):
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
				f'DRY-RUN [{order:02d}/{len(BATCH47_ITEMS)}] OK seq={item.seq:02d} {oid} | '
				f'{rec.call_number} | {decision.license_wikitext} | {title[:65]}',
				flush=True,
			)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH47_ITEMS)}] already recorded: {oid}', flush=True)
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
				f'DOWNLOADED [{order:02d}/{len(BATCH47_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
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
				'batch': 47,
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
			f'UPLOADED [{order:02d}/{len(BATCH47_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 47,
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
		print(f'BATCH 47 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
