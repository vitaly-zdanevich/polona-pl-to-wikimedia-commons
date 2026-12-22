'''Link verified Batch 5 archival maps as P18 + P854 on P18=0 Belarusian historical county/voivodeship Wikidata items.

Saves deterministic receipts to `wave3_wikidata_receipts.json`.
'''

import json
from pathlib import Path
import time
from typing import Any

import wikidata_ops


RECEIPTS_PATH = Path('wave3_wikidata_receipts.json')

# (qid, commons_filename, polona_url, summary)
WIKIDATA_LINKS: tuple[tuple[str, str, str, str], ...] = (
	(
		'Q149227',
		'Map of Asmiany County (Powiat oszmianski 1896) by Czeslaw Jankowski, 1896 (Polona ZZK 28 298).jpg',
		'https://polona.pl/item-view/e6b98a79-c2cf-48bd-a112-3d72ba21d8c8?page=0',
		'Add 1896 Czeslaw Jankowski map of Oshmyany County (Polona.pl) as P18 with P854 reference',
	),
	(
		'Q2498690',
		'Pinsk County in Southern Lithuania (Powiat Pinski w Litwie Poludniowey), 1772 multicolor manuscript map after Rizzi Zannoni (Polona ZZK 2 021).jpg',
		'https://polona.pl/item-view/a35235b1-ba11-4e76-8100-2f608debd839?page=0',
		'Add 1772 manuscript map of Pinsk County (Polona.pl) as P18 with P854 reference',
	),
	(
		'Q782119',
		'Palatinates of Minsk and Mscislau with Rahacou and Recyca by Nicolas Sanson, Paris 1666 (Polona ZZK 267).jpg',
		'https://polona.pl/item-view/6e69ff27-2ce2-486b-9241-78a11ecfe3ea?page=0',
		'Add 1666 Nicolas Sanson map of Minsk Voivodeship (Polona.pl) as P18 with P854 reference',
	),
	(
		'Q2464958',
		'Palatinates of Minsk, Mscislau, Polotsk and Vitebsk in Lithuania by Antonio Zatta, Venice 1782 (Polona ZZK 22 734).jpg',
		'https://polona.pl/item-view/89a5856e-6ced-411b-a6fa-069d1f348822?page=0',
		'Add 1782 Antonio Zatta map covering Mstsislaw Voivodeship (Polona.pl) as P18 with P854 reference',
	),
	(
		'Q2347987',
		'Palatinates of Minsk, Mscislau, Polotsk and Vitebsk in Lithuania by Antonio Zatta, Venice 1782 (Polona ZZK 22 734).jpg',
		'https://polona.pl/item-view/89a5856e-6ced-411b-a6fa-069d1f348822?page=0',
		'Add 1782 Antonio Zatta map covering Polotsk Voivodeship (Polona.pl) as P18 with P854 reference',
	),
	(
		'Q550403',
		'Palatinates of Minsk, Mscislau, Polotsk and Vitebsk in Lithuania by Antonio Zatta, Venice 1782 (Polona ZZK 22 734).jpg',
		'https://polona.pl/item-view/89a5856e-6ced-411b-a6fa-069d1f348822?page=0',
		'Add 1782 Antonio Zatta map covering Vitebsk Voivodeship (Polona.pl) as P18 with P854 reference',
	),
	(
		'Q2347977',
		'Palatinates of Navahrudak, Podlachia and Brest-Litovsk by Antonio Zatta, Venice 1781 (Polona ZZK 22 732).jpg',
		'https://polona.pl/item-view/f1dfdeef-5d41-4621-994d-12e032b4716b?page=0',
		'Add 1781 Antonio Zatta map covering Brest Litovsk Voivodeship (Polona.pl) as P18 with P854 reference',
	),
)


def main() -> None:
	'''Add verified P18 + P854 claims sequentially to P18=0 Wikidata items.'''
	receipts: list[dict[str, Any]] = json.loads(RECEIPTS_PATH.read_text(encoding='utf-8')) if RECEIPTS_PATH.exists() else []
	done = {r['qid'] for r in receipts}
	for qid, fname, url, summary in WIKIDATA_LINKS:
		if qid in done:
			print(f'SKIP already linked {qid}', flush=True)
			continue
		added = wikidata_ops.add_image_to_wikidata_item(qid, fname, url, summary)
		print(f'WIKIDATA {qid} P18 added={added} ({fname})', flush=True)
		receipts.append({'qid': qid, 'file': fname, 'polona_url': url, 'added': added})
		RECEIPTS_PATH.write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
		time.sleep(1.0)
	print(f'WAVE 3 WIKIDATA COMPLETE: {len(receipts)} items logged', flush=True)


if __name__ == '__main__':
	main()
