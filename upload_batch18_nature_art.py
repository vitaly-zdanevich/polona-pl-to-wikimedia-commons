'''Download full-resolution IIIF scans and upload Polona.pl Batch 18 (26 all-of-Polona landmarks of Renaissance anatomy and astronomy, natural history illustrations, European cathedrals, 17th-19th-c. Ottoman/Russian/Paris/Vienna/world maps up to 240 MP, London views, and Carl Czerny portrait) to Wikimedia Commons.

Saves deterministic upload receipts to `batch18_receipts.json` and skips any item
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
META_PATH = Path('downloads/batch18_nature_art/meta.json')
FULL_DIR = Path('downloads/batch18_full')
RECEIPTS_PATH = Path('batch18_receipts.json')

CREATOR_DEATH_YEARS: dict[str, int] = {
	'Mondino dei Liucci (ca 1270-ca 1326)': 1326,
	'Mascagni, Paolo (1752-1815)': 1815,
	'Monnin, Ernest. Rytownik': 1890,
	'Arnout, Jean Baptiste (1788-1865). Rytownik': 1865,
	'Picken, Thomas (fl. 1846-1870). Rytownik': 1870,
	'Misierowicz, Alojzy (1825-1905). Rytownik': 1905,
	'Mercator, Nicolaus (1620-1687)': 1687,
	'Bruyn, Nicolaes de (1571-1656). Ryt': 1656,
	'Sierakowski, Sebastian (1743-1824)': 1824,
	'Dietrich, Friedrich Christoph (1779-1847). Rytownik': 1847,
	'Lewicki, Jan Nepomucen (1795-1871). Rytownik': 1871,
	'Richter, Joseph (1780-1837)': 1837,
	'Homann, Johann Baptist (1664-1724). Autor Wydawca': 1724,
	'Weigel, Christoph (1654-1725). Autor Wydawca': 1725,
	'Winkles, Henry (1800-1860)': 1860,
	'Simpson, William (1823-1899)': 1899,
	'Reschka. Rytownik': 1900,
	'Höfel, Blasius (1792-1863). Rytownik': 1863,
}


@dataclass(frozen=True)
class CuratedBatch18Item:
	'''Curated upload specification for one Polona Batch 18 natural-history, science, architecture, or map scan.'''

	seq: int  # 1-based seq in downloads/batch18_nature_art/meta.json
	stem: str
	description_en: str
	categories: tuple[str, ...]
	use_artwork_template: bool = False
	author_override: str | None = None
	date_override: str | None = None
	allow_anonymous_override: bool = False


BATCH18_ITEMS: tuple[CuratedBatch18Item, ...] = (
	CuratedBatch18Item(
		seq=1,
		stem='Jacopo Berengario da Carpi - Carpi commentaria super anatomia Mundini, Bologna 1521 first edition title page (Polona SD XVI.Qu.2130)',
		description_en=(
			'Renaissance woodcut title page of Jacopo Berengario da Carpi\'s landmark anatomical treatise '
			'"Carpi commentaria cum amplissimis additionibus super anatomia Mundini" (commentary on Mondino de Luzzi), '
			'printed in Bologna by Hieronymus de Benedictis on 6 March 1521 — the first printed medical textbook '
			'illustrated with anatomical woodcuts drawn from nature.'
		),
		categories=('Jacopo Berengario da Carpi', 'Books about anatomy', 'Title pages'),
		author_override='Jacopo Berengario da Carpi (ca. 1460–ca. 1530); Mondino de Luzzi (ca. 1270–1326)',
		date_override='1521-03-06',
	),
	CuratedBatch18Item(
		seq=3,
		stem='Paolo Mascagni - Anatomia Universa XLIV tabulis aeneis, Pisa 1822 hand-colored head and neck anatomical plate (Polona 2.054.583)',
		description_en=(
			'Monumental hand-colored copperplate anatomical study of the human head and neck musculature and blood vessels '
			'from Paolo Mascagni\'s "Anatomia Universa" (Pisa: Niccolò Capurro, 1822), posthumously edited by Andrea Vaccà '
			'Berlinghieri, Giacomo Barzellotti, and Giovanni Rosini at the University of Pisa.'
		),
		categories=('Paolo Mascagni', 'Anatomical illustrations', 'Books about anatomy'),
		use_artwork_template=True,
		author_override='Paolo Mascagni (1752–1815)',
		date_override='1822',
	),
	CuratedBatch18Item(
		seq=5,
		stem='Ernest Monnin - Vulture, lizard, and serpent natural history engraving (Sep i inne zwierzeta), ca. 1836 (Polona G.48462-I)',
		description_en=(
			'Nineteenth-century natural history copperplate engraving by Ernest Monnin depicting a perched vulture, '
			'a lizard, and a coiled serpent, circa 1836.'
		),
		categories=('Vultures in art', '19th-century engravings of animals'),
		use_artwork_template=True,
		author_override='Ernest Monnin (19th-century engraver)',
		date_override='circa 1836',
	),
	CuratedBatch18Item(
		seq=8,
		stem='Jean-Baptiste Arnout - Notre-Dame Cathedral in Paris (Eglise Notre-Dame), 1836 lithograph (Polona G.5681-III)',
		description_en=(
			'Nineteenth-century architectural lithograph by Jean-Baptiste Arnout (1788–1865) showing the west facade '
			'of Cathédrale Notre-Dame de Paris and the bustling parvis square in 1836.'
		),
		categories=('Cathédrale Notre-Dame de Paris in art', 'Jean-Baptiste Arnout', 'Lithographs of Paris'),
		use_artwork_template=True,
		author_override='Jean-Baptiste Arnout (1788–1865)',
		date_override='1836',
	),
	CuratedBatch18Item(
		seq=9,
		stem='Thomas Ashburton Picken - St. Paul Cathedral in London, 1851 hand-colored lithograph (Polona G.5454-II)',
		description_en=(
			'Hand-colored architectural lithograph by Thomas Ashburton Picken (1815–1870) depicting Christopher Wren\'s '
			'St Paul\'s Cathedral in London with horse-drawn carriages and pedestrians in 1851.'
		),
		categories=('St. Paul\'s Cathedral in art', 'Thomas Ashburton Picken', 'Lithographs of London'),
		use_artwork_template=True,
		author_override='Thomas Ashburton Picken (1815–1870)',
		date_override='1851',
	),
	CuratedBatch18Item(
		seq=10,
		stem='Alojzy Misierowicz - Sejny Cathedral Basilica (Katedra w Sejnach), ca. 1855 lithograph (Polona G.60318-II)',
		description_en=(
			'Tinted mid-19th-century lithograph by Alojzy Misierowicz (1825–1905) depicting the Basilica of the Visitation '
			'of the Blessed Virgin Mary (former cathedral) in Sejny, Poland, circa 1855.'
		),
		categories=('Sejny', 'Alojzy Misierowicz'),
		use_artwork_template=True,
		author_override='Alojzy Misierowicz (1825–1905)',
		date_override='circa 1855',
	),
	CuratedBatch18Item(
		seq=12,
		stem='Nicolaus Mercator - Astronomia Sphaerica Decem Problematis, Gdansk 1651 first edition title page (Polona BJ St. Dr. 588463 I)',
		description_en=(
			'First-edition title page of mathematician and astronomer Nicolaus Mercator\'s (Nikolaus Kaufmann, 1620–1687) '
			'"Astronomia Sphaerica Decem Problematis omnis ex fundamento tradita", printed in Gdańsk (Danzig) by Andreas '
			'Hünefeld in 1651 (Jagiellonian Library copy).'
		),
		categories=('Books about astronomy', 'Title pages'),
		author_override='Nicolaus Mercator (1620–1687)',
		date_override='1651',
	),
	CuratedBatch18Item(
		seq=16,
		stem='Nicolaes de Bruyn - Geese and waterfowl in a river landscape (Gesi i inne ptaki wodne), 1594 Flemish engraving (Polona BJ Graf. I. 8995)',
		description_en=(
			'Late 16th-century Flemish ornithological copperplate engraving by Nicolaes de Bruyn (1571–1656), published in '
			'Antwerp by Assuerus van Londerseel in 1594, depicting geese, ducks, and aquatic birds along a riverbank '
			'(Jagiellonian Library copy).'
		),
		categories=('Nicolaes de Bruyn', '16th-century engravings of birds'),
		use_artwork_template=True,
		author_override='Nicolaes de Bruyn (1571–1656)',
		date_override='1594',
	),
	CuratedBatch18Item(
		seq=17,
		stem='Nicolaes de Bruyn - Landscape with parrots, exotic birds, butterfly, and dragonfly, 1594 Flemish engraving (Polona BJ Graf. I. 8998)',
		description_en=(
			'Late 16th-century Flemish ornithological copperplate engraving by Nicolaes de Bruyn (1571–1656), published in '
			'Antwerp by Assuerus van Londerseel in 1594, depicting parrots, songbirds, a butterfly, and a dragonfly in a '
			'river valley landscape (Jagiellonian Library copy).'
		),
		categories=('Nicolaes de Bruyn', '16th-century engravings of birds'),
		use_artwork_template=True,
		author_override='Nicolaes de Bruyn (1571–1656)',
		date_override='1594',
	),
	CuratedBatch18Item(
		seq=18,
		stem='Sebastian Sierakowski - Ornamental garden aviary elevation and floor plan (Klatka na rozne ptaki drobne), ca. 1801 drawing (Polona BJ Graf. I.R. 921)',
		description_en=(
			'Neoclassical architectural watercolor and ink elevation and floor plan for an ornamental chinoiserie-roofed '
			'garden aviary ("Klatka na różne ptaki drobne") by Polish architect and Jesuit Sebastian Sierakowski '
			'(1743–1824), Kraków, circa 1801 (Jagiellonian Library copy).'
		),
		categories=('Sebastian Sierakowski', 'Aviaries'),
		use_artwork_template=True,
		author_override='Sebastian Sierakowski (1743–1824)',
		date_override='circa 1801',
	),
	CuratedBatch18Item(
		seq=24,
		stem='Friedrich Christoph Dietrich - Folk costume of a wealthy Kielce burgher (Ubior majetnego Kielczanina), 1829 print (Polona G.44068-I)',
		description_en=(
			'Early 19th-century ethnographic print engraved by Friedrich Christoph Dietrich (1779–1847) portraying the '
			'traditional winter attire of a prosperous inhabitant of Kielce ("Ubiór majętnego Kielczanina"), 1829.'
		),
		categories=('Traditional clothing of Poland',),
		use_artwork_template=True,
		author_override='Friedrich Christoph Dietrich (1779–1847)',
		date_override='1829',
	),
	CuratedBatch18Item(
		seq=26,
		stem='Jan Nepomucen Lewicki - Everyday Krakowiak folk costumes (Krakowiacy, ubior codzienny), ca. 1841 lithograph (Polona G.44061-I)',
		description_en=(
			'Nineteenth-century ethnographic lithograph by Jan Nepomucen Lewicki (1795–1871) depicting a Krakowiak couple '
			'in traditional everyday folk dress with a scythe, published no later than 1841.'
		),
		categories=('Krakowiak', 'Traditional clothing of Poland', 'Jan Nepomucen Lewicki'),
		use_artwork_template=True,
		author_override='Jan Nepomucen Lewicki (1795–1871)',
		date_override='before 1841',
	),
	CuratedBatch18Item(
		seq=29,
		stem='Joseph Richter - Botanical study of wild meadow plants (Rosliny), pre-1837 sepia wash drawing (Polona R.4432-WAF.23)',
		description_en=(
			'Detailed botanical sepia wash and ink drawing of wild flowering plants by Joseph Richter (1780–1837), '
			'created before 1837 (Wilanów Album collection at the National Library of Poland).'
		),
		categories=('Drawings of plants',),
		use_artwork_template=True,
		author_override='Joseph Richter (1780–1837)',
		date_override='before 1837',
	),
	CuratedBatch18Item(
		seq=32,
		stem='Johann Baptist Homann - Imperium Turcicum in Europa, Asia et Africa, ca. 1737 hand-colored map (Polona ZZK 9 531)',
		description_en=(
			'Ultra-high-resolution (240 MP) hand-colored baroque copperplate map of the Ottoman Empire across Europe, '
			'Asia, and North Africa ("Imperium Turcicum in Europa, Asia et Africa..."), published in Nuremberg by '
			'Johann Baptist Homann\'s workshop circa 1737.'
		),
		categories=('18th-century maps of the Ottoman Empire', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='circa 1737',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=33,
		stem='An accurate map of the Russian Empire both in Europe and Asia, London 1785 engraving (Polona ZZK 21 230)',
		description_en=(
			'Eighteenth-century British copperplate map titled "An accurate map of the Russian Empire both in Europa '
			'and Asia", published in London by C. Dilly & G. Robinson in 1785.'
		),
		categories=('18th-century maps of the Russian Empire',),
		author_override='Published by C. Dilly & G. Robinson (London)',
		date_override='1785',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=34,
		stem='Robert Wilkinson - The Russian Empire in Europe and Asia, London 1814 hand-colored map (Polona ZZK 23 004)',
		description_en=(
			'Early 19th-century hand-colored British map of the Russian Empire from the Baltic Sea to Kamchatka and '
			'Russian America, published in London by Robert Wilkinson in 1814.'
		),
		categories=('19th-century maps of the Russian Empire',),
		author_override='Published by Robert Wilkinson (London)',
		date_override='1814',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=35,
		stem='Archibald Fullarton - Portions of the Russian Empire in eastern and western Asia (Aral Sea and Kamchatka), ca. 1860 illustrated map (Polona ZZK 22 993)',
		description_en=(
			'Mid-19th-century illustrated British atlas sheet by Archibald Fullarton & Co. (London and Edinburgh, '
			'circa 1860) pairing detailed maps of the Aral Sea / Kirghiz Steppe and Kamchatka Peninsula with ethnographic '
			'vignettes of Siberian and Central Asian peoples.'
		),
		categories=('19th-century maps of the Russian Empire',),
		author_override='Archibald Fullarton & Co. (London and Edinburgh)',
		date_override='circa 1860',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=38,
		stem='Nouveau plan routier de la ville de Paris, J. Moronval 1822 hand-colored ultra-high-resolution map (Polona ZZK 19 297)',
		description_en=(
			'Ultra-high-resolution (199 MP) hand-colored Restoration-era street map of Paris ("Nouveau plan routier de la '
			'ville de Paris, comprenant toutes les rues nouvelles et les principaux édifices"), published in Paris by '
			'J. Moronval in 1822.'
		),
		categories=('19th-century maps of Paris',),
		author_override='Published by J. Moronval (Paris)',
		date_override='1822',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=39,
		stem='Paris monumental et ses environs, ca. 1850 bird-eye panoramic map (Polona ZZK 2 972)',
		description_en=(
			'Ultra-high-resolution (178 MP) bird\'s-eye architectural pictorial map "Paris monumental et ses environs", '
			'printed in Paris by Imprimerie Drouart circa 1850 showing major Parisian monuments in elevation.'
		),
		categories=('19th-century maps of Paris',),
		author_override='Printed by Imprimerie Drouart (Paris)',
		date_override='circa 1850',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=40,
		stem='Ottoman Siege Camp before Vienna in 1683 (Dass Lager, welches die Turckische Armee uor Wien 1683 geschlagen), Merian Heirs 1691 map (Polona ZZK 16 782)',
		description_en=(
			'Seventeenth-century engraved plan of the Ottoman siege camp and fortifications during the 1683 Siege and '
			'Battle of Vienna ("Daß Läger, welches die Türckische Armee uor Wien 1683 geschlagen"), published in '
			'Frankfurt am Main by Matthäus Merian\'s Heirs in 1691.'
		),
		categories=('Battle of Vienna', '17th-century maps of Vienna'),
		author_override='Matthäus Merian\'s Heirs (Frankfurt am Main)',
		date_override='1691',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=42,
		stem='Artaria and Comp. - Grundriss der Stadt Wien, Vienna 1812 hand-colored ultra-high-resolution city plan (Polona ZZK 19 628)',
		description_en=(
			'Ultra-high-resolution (203 MP) hand-colored Napoleonic-era city plan of Vienna and its inner suburbs '
			'("Grundriss der Stadt Wien"), published in Vienna by Artaria & Comp. in 1812.'
		),
		categories=('19th-century maps of Vienna',),
		author_override='Artaria & Comp. (Vienna)',
		date_override='1812',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=44,
		stem='Johann Baptist Homann - Europa christiani orbis domina, Nuremberg 1706 hand-colored map (Polona ZZK 38 357)',
		description_en=(
			'Ultra-high-resolution (189 MP) hand-colored copperplate map of Europe ("Europa christiani orbis domina in sua '
			'imperia regna et status exacte divisa") by Johann Baptist Homann (1664–1724), published in Nuremberg in 1706.'
		),
		categories=('18th-century maps of Europe', 'Johann Baptist Homann'),
		author_override='Johann Baptist Homann (1664–1724)',
		date_override='1706',
	),
	CuratedBatch18Item(
		seq=46,
		stem='Christoph Weigel - Orbis terrarum veteribus cogniti typus (Ancient World map), Nuremberg ca. 1720 hand-colored map (Polona ZZK 15 108)',
		description_en=(
			'Hand-colored classical-geography hemisphere map of the Old World known to antiquity ("Orbis terrarum veteribus '
			'cogniti typus ad mentem veterum geographorum") by Christoph Weigel (1654–1725), Nuremberg, circa 1720.'
		),
		categories=('Old maps of the world', 'Christoph Weigel'),
		author_override='Christoph Weigel (1654–1725)',
		date_override='circa 1720',
	),
	CuratedBatch18Item(
		seq=52,
		stem='Henry Winkles - Tower of London (Tour a Londres - Thurm zu London), ca. 1834 steel engraving (Polona G.54276-WAF.1658)',
		description_en=(
			'Steel engraving by Henry Winkles (1800–1860), published in London by Tombleson & Co. circa 1834, depicting the '
			'Tower of London seen from the River Thames framed by an ornate nautical border.'
		),
		categories=('Tower of London in art', 'Henry Winkles'),
		use_artwork_template=True,
		author_override='Henry Winkles (1800–1860)',
		date_override='circa 1834',
	),
	CuratedBatch18Item(
		seq=54,
		stem='London and Greenwich Railway viaduct (Die Eisenbahn von London nach Greenwich), 1841 steel engraving (Polona G.5513-I)',
		description_en=(
			'Early railway steel engraving depicting the brick viaduct and steam trains of the London and Greenwich Railway '
			'— London\'s first railway line — published by the Bibliographisches Institut in Hildburghausen in 1841.'
		),
		categories=('Rail transport in London',),
		use_artwork_template=True,
		author_override='Bibliographisches Institut (Hildburghausen)',
		date_override='1841',
		allow_anonymous_override=True,
	),
	CuratedBatch18Item(
		seq=55,
		stem='William Simpson - London Bridge from above Bridge, 1852 tinted lithograph by Day and Son (Polona G.3829-III)',
		description_en=(
			'Ultra-high-resolution (149 MP) tinted lithograph by William Simpson (1823–1899), printed by Day & Son and '
			'published by Lloyd Brothers & Co. in London on 1 May 1852, showing John Rennie\'s New London Bridge, the '
			'Monument to the Great Fire, and River Thames shipping.'
		),
		categories=('London Bridge in art', 'William Simpson', 'Lithographs of London'),
		use_artwork_template=True,
		author_override='William Simpson (1823–1899)',
		date_override='1852-05-01',
	),
	CuratedBatch18Item(
		seq=59,
		stem='Blasius Hofel - Portrait of composer Carl Czerny (1791-1857), Vienna pre-1863 engraving (Polona G.32334-WAF.384)',
		description_en=(
			'Nineteenth-century portrait engraving of Austrian composer, pianist, and pedagogue Carl Czerny (1791–1857) '
			'by Blasius Höfel (1792–1863), published in Vienna by Cappi & Comp. (Wilanów Album collection).'
		),
		categories=('Carl Czerny', 'Blasius Höfel'),
		use_artwork_template=True,
		author_override='Blasius Höfel (1792–1863)',
		date_override='before 1863',
	),
)


def load_receipts() -> list[dict[str, Any]]:
	'''Load existing Batch 18 upload receipts if present.'''
	if RECEIPTS_PATH.exists():
		return json.loads(RECEIPTS_PATH.read_text(encoding='utf-8'))
	return []


def save_receipts(receipts: list[dict[str, Any]]) -> None:
	'''Persist Batch 18 upload receipts deterministically.'''
	RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(dry_run: bool = False) -> None:
	'''Download full-resolution Batch 18 scans and upload each verified item to Wikimedia Commons.'''
	meta = {int(r['seq']): r for r in json.loads(META_PATH.read_text(encoding='utf-8'))}
	client = PolonaClient(timeout=120)
	FULL_DIR.mkdir(parents=True, exist_ok=True)
	receipts = load_receipts()
	done_ids = {r['object_id'] for r in receipts if r.get('status') in {'uploaded', 'skipped_sha1'}}

	for order, item in enumerate(BATCH18_ITEMS, 1):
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
			print(f'DRY-RUN [{order:02d}/{len(BATCH18_ITEMS)}] OK {oid} | {rec.call_number} | {decision.license_wikitext}', flush=True)
			continue
		if oid in done_ids:
			print(f'SKIP [{order:02d}/{len(BATCH18_ITEMS)}] already recorded: {oid}', flush=True)
			continue

		tile = rec.tiles[0]
		local_path = FULL_DIR / f'{order:02d}_{oid[:12]}.jpg'
		if local_path.exists() and local_path.stat().st_size > 10_000:
			raw_bytes = local_path.read_bytes()
			sha1 = hashlib.sha1(raw_bytes).hexdigest()
			sha256 = hashlib.sha256(raw_bytes).hexdigest()
		else:
			t0 = time.monotonic()
			raw_bytes, sha1, sha256 = client.download_image(tile.image_url('max'), local_path, timeout=420)
			dt = time.monotonic() - t0
			print(
				f'DOWNLOADED [{order:02d}/{len(BATCH18_ITEMS)}] {len(raw_bytes) / 1048576:.2f} MiB '
				f'in {dt:.1f}s ({rec.call_number})',
				flush=True,
			)

		with Image.open(local_path) as im:
			width, height = im.size

		dup_sha1 = commons_ops.check_commons_sha1(sha1)
		if dup_sha1:
			print(f'SKIP SHA1 dup [{order:02d}]: {dup_sha1}', flush=True)
			receipts.append({
				'batch': 18,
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
			f'UPLOADED [{order:02d}/{len(BATCH18_ITEMS)}] -> {uploaded["title"]} '
			f'({uploaded["width"]}x{uploaded["height"]}, {uploaded["size"] / 1048576:.2f} MiB) in {dt_up:.1f}s',
			flush=True,
		)
		receipts.append({
			'batch': 18,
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
		print(f'BATCH 18 COMPLETE: {len([r for r in receipts if r.get("status") == "uploaded"])} uploaded', flush=True)


if __name__ == '__main__':
	import sys
	main(dry_run='--dry-run' in sys.argv)
