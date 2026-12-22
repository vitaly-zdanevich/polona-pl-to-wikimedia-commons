'''Unit tests with mock data for polona-pl-to-wikimedia-commons modules.'''

import io
import json
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import pytest

import commons_dedup
import commons_ops
import polona_client
import rights
import wikidata_ops


def _sample_search_hit(
	*,
	object_id: str = '4a445560-b1a9-450c-a561-99b5d3c818f6',
	old_id: str = '681443',
	title: str = 'Grodno, gimnazjum = Grodno, gimnazìâ',
	date_desc: str = '[ca 1910]',
	iso_date: str = '1910-01-01',
	creators: list[str] | None = None,
	categories: list[str] | None = None,
	call_number: str = 'Poczt.13813a',
	rights_text: str = 'Domena Publiczna. Wolno zwielokrotniać...',
) -> dict:
	'''Build a realistic mock Polona v2 search hit.'''
	basic: dict = {
		'title': {'values': [title]},
		'dateDescriptive': {'values': [date_desc]},
	}
	if creators is not None:
		basic['creatorForSearch'] = {'values': creators}
	return {
		'objectId': object_id,
		'basicFields': basic,
		'hiddenFields': {'date': {'values': [iso_date]}},
		'expandedFields': {
			'imprint': {'values': ['[S.l. : s.n., ca 1910].']},
			'physicalDescription': {'values': ['1 reprod. (pocztówka) : dr. ; 9x13 cm']},
			'category': {'values': categories or ['Pocztówki']},
			'metatype': {'values': ['pocztówki']},
			'language': {'values': ['polski', 'rosyjski']},
			'keywords': {'values': ['Grodno (Białoruś, obw. grodzieński)']},
			'callNumber': {'values': [call_number]},
			'rights': {'values': [rights_text]},
		},
		'attributes': {
			'idInOldSystem': {'stringValue': old_id},
			'instanceName': {'stringValue': 'Biblioteka Narodowa'},
		},
	}


def _sample_object_json(copyright_protected: bool = False) -> dict:
	'''Build a realistic mock Polona v2 digital-object JSON response.'''
	return {
		'uuid': '4a445560-b1a9-450c-a561-99b5d3c818f6',
		'copyrightProtected': copyright_protected,
		'instance': {'instanceName': 'Biblioteka Narodowa'},
		'license': {'baseName': 'Domena Publiczna' if not copyright_protected else 'Zawartość chroniona'},
		'metadata': {'rcbnID': '683132'},
		'tiles': [
			{
				'uuid': 'tile-1',
				'label': {'pl': '[1r]'},
				'info': 'https://polona.pl/iiif/3/img-1/info.json',
				'width': 3008,
				'height': 2000,
			},
			{
				'uuid': 'tile-2',
				'label': {'pl': '[1v]'},
				'info': 'https://polona.pl/iiif/3/img-2/info.json',
				'width': 3008,
				'height': 2000,
			},
			{
				'uuid': 'tile-empty',
				'label': {'pl': None},
				'info': None,
				'width': None,
				'height': None,
			},
		],
	}


def test_parse_search_hit_and_iiif_tiles() -> None:
	'''Verify Polona v2 metadata parsing, date bounds, and IIIF tile URLs.'''
	rec = polona_client.parse_search_hit(_sample_search_hit(), _sample_object_json())
	assert rec.object_id == '4a445560-b1a9-450c-a561-99b5d3c818f6'
	assert rec.old_id == '681443'
	assert rec.rcbn_id == '683132'
	assert rec.start_year == 1910
	assert rec.end_year == 1910
	assert rec.call_number == 'Poczt.13813a'
	assert rec.is_public_domain_claimed is True
	assert len(rec.tiles) == 2
	assert rec.tiles[0].image_url('max') == 'https://polona.pl/iiif/3/img-1/full/max/0/default.jpg'
	assert rec.tiles[0].image_url('!600,600') == 'https://polona.pl/iiif/3/img-1/full/!600,600/0/default.jpg'
	assert rec.item_url == 'https://polona.pl/item-view/4a445560-b1a9-450c-a561-99b5d3c818f6?page=0'


def test_parse_year_bounds_and_author_death_year() -> None:
	'''Verify date range, century, open-bound parsing, and NUKAT authority death-year extraction.'''
	assert polona_client.parse_year_bounds('[1880-1895]') == (1880, 1895)
	assert polona_client.parse_year_bounds('[19 w.]') == (1801, 1900)
	assert polona_client.parse_year_bounds('[przed 1900]') == (None, 1900)
	assert polona_client.parse_year_bounds('[nie po 1900]') == (None, 1900)
	assert polona_client.parse_year_bounds('[non post 1927]') == (None, 1927)
	assert polona_client.parse_year_bounds('[ante 1918]') == (None, 1918)
	assert polona_client.parse_year_bounds('[nie przed 1901]') == (1901, None)
	assert polona_client.parse_year_bounds('b.d.', '1923-01-01') == (1923, 1923)
	assert polona_client.parse_year_bounds('b.d.', '') == (None, None)
	assert polona_client.extract_author_death_year('Bułhak, Jan (1876-1950)') == 1950
	assert polona_client.extract_author_death_year('Kamieński, Antoni (1860-1933) Rytownik') == 1933
	assert polona_client.extract_author_death_year('Zuliani, Giovanni (1730-ok. 1814). Ryt') == 1814
	assert polona_client.extract_author_death_year('Dudrak, Andrzej Jan (1835-ante 1873). Rytownik') == 1873
	assert polona_client.extract_author_death_year('Kowalski, Jan (zm. 1938)') == 1938
	assert polona_client.extract_author_death_year('Boczkowski, Paweł (fl. ca 1875-1905)') is None
	assert polona_client.extract_author_death_year('Musiałowski, Antoni (czynny 1882-1889) Rytownik') is None
	assert polona_client.extract_author_death_year('Nowak, Jan (1920- )') is None
	assert polona_client.extract_author_death_year('Nowak, Jan (1880-po 1920)') is None


def test_parse_v2_creator_contributor_and_note_fields() -> None:
	'''Regression test: Polona v2 emits creatorForSearch, contributorForSearch, and metadata.note.'''
	hit = _sample_search_hit(
		title='Litwin i Białorusin',
		date_desc='[1912]',
		iso_date='1912-01-01',
		creators=['Kamieński, Antoni (1860-1933) Rytownik'],
	)
	hit['expandedFields']['contributorForSearch'] = {
		'values': ['Orda, Napoleon (1807-1883). Autor wzoru']
	}
	obj = _sample_object_json()
	obj['metadata']['note'] = 'Rycina z: "Szkice z Puszczy Białowieskiej", Warszawa 1912.'
	rec = polona_client.parse_search_hit(hit, obj)
	assert rec.creators == ('Kamieński, Antoni (1860-1933) Rytownik',)
	assert rec.contributors == ('Orda, Napoleon (1807-1883). Autor wzoru',)
	assert rec.note == 'Rycina z: "Szkice z Puszczy Białowieskiej", Warszawa 1912.'
	assert polona_client._clean_text('party\u00e2u\u030c') == 'party\u00e2\u01d4'


def test_rights_rejects_open_ended_lower_bound_date() -> None:
	'''Open-ended lower bounds like "[nie przed 1901]" must not pass as bounded pre-1905.'''
	hit = _sample_search_hit(date_desc='[nie przed 1901]', iso_date='1901-01-01')
	rec = polona_client.parse_search_hit(hit, _sample_object_json())
	assert rec.start_year == 1901
	assert rec.end_year is None
	dec = rights.evaluate_rights(rec, visual_2d_verified=True, current_year=2026)
	assert not dec.eligible
	assert 'missing bounded creation year' in dec.reason


def test_rights_rejects_copyright_protected_and_unverified_2d() -> None:
	'''Verify copyright-protected items and unverified visuals are rejected.'''
	prot = polona_client.parse_search_hit(_sample_search_hit(), _sample_object_json(copyright_protected=True))
	dec = rights.evaluate_rights(prot, visual_2d_verified=True, current_year=2026)
	assert not dec.eligible

	pd_rec = polona_client.parse_search_hit(_sample_search_hit(), _sample_object_json())
	dec2 = rights.evaluate_rights(pd_rec, visual_2d_verified=False, current_year=2026)
	assert not dec2.eligible


def test_rights_rejects_eu_pd_but_us_uraa_restored_creator() -> None:
	'''A 1935 work by a creator who died in 1950 is PD in Poland/EU but NOT US URAA PD.'''
	hit = _sample_search_hit(
		date_desc='1935',
		iso_date='1935-01-01',
		creators=['Bułhak, Jan (1876-1950)'],
		categories=['Książki'],
	)
	rec = polona_client.parse_search_hit(hit, _sample_object_json())
	dec = rights.evaluate_rights(rec, visual_2d_verified=True, current_year=2026)
	assert not dec.eligible
	assert 'not confirmed US PD' in dec.reason


def test_rights_accepts_pre1931_and_uraa_1996_creators_and_pd_poland() -> None:
	'''Verify pre-1931 creator, d. <= 1945 URAA creator, PL_URAA_1996, and PD-Poland.'''
	# 1. Pre-1931 work by Jan Bulhak (d. 1950 -> >70y EU and <=1930 US)
	h1 = _sample_search_hit(date_desc='1928', iso_date='1928-01-01', creators=['Bułhak, Jan (1876-1950)'], categories=['Grafika i Rysunek'])
	d1 = rights.evaluate_rights(polona_client.parse_search_hit(h1, _sample_object_json()), visual_2d_verified=True, current_year=2026)
	assert d1.eligible
	assert d1.license_wikitext == '{{PD-Art|PD-old-auto-expired|deathyear=1950}}'

	# 2. 1936 work by creator who died 1942 (<= 1945 URAA safe in Poland!)
	h2 = _sample_search_hit(date_desc='1936', iso_date='1936-01-01', creators=['Dronicz, Romuald (1897-1942)'])
	d2 = rights.evaluate_rights(polona_client.parse_search_hit(h2, _sample_object_json()), visual_2d_verified=True, current_year=2026)
	assert d2.eligible
	assert d2.license_wikitext == '{{PD-scan|PD-old-auto-1996|deathyear=1942|country=Poland}}'

	# 3. 1938 Polish photograph without copyright notice (PD-Poland)
	h3 = _sample_search_hit(date_desc='1938', iso_date='1938-01-01', creators=['Bułhak, Jan (1876-1950)'], categories=['Fotografia'])
	d3 = rights.evaluate_rights(polona_client.parse_search_hit(h3, _sample_object_json()), visual_2d_verified=True, is_polish_photo_no_notice=True, current_year=2026)
	assert d3.eligible
	assert d3.license_wikitext == '{{PD-Poland}}'

	# 4. 1937 anonymous/corporate Polish periodical (PL_URAA_1996)
	h4 = _sample_search_hit(date_desc='1937', iso_date='1937-01-01', categories=['Czasopisma'])
	d4 = rights.evaluate_rights(polona_client.parse_search_hit(h4, _sample_object_json()), visual_2d_verified=True, anonymous_published_country='PL_URAA_1996', current_year=2026)
	assert d4.eligible
	assert '{{PD-scan|PD-1996|country=Poland}}' in d4.license_wikitext
	assert '{{PD-anon-70-EU}}' in d4.license_wikitext

	# 5. Pre-1931 anonymous published postcard (PL/EU)
	h5 = _sample_search_hit(date_desc='1910', iso_date='1910-01-01')
	d5 = rights.evaluate_rights(polona_client.parse_search_hit(h5, _sample_object_json()), visual_2d_verified=True, anonymous_published_country='BY', current_year=2026)
	assert d5.eligible
	assert d5.license_wikitext == '{{PD-scan|PD-US-expired}}\n{{PD-Belarus}}'

	# 6. Over-120-year anonymous print (<= 1905)
	h6 = _sample_search_hit(date_desc='1895', iso_date='1895-01-01')
	d6 = rights.evaluate_rights(polona_client.parse_search_hit(h6, _sample_object_json()), visual_2d_verified=True, current_year=2026)
	assert d6.eligible
	assert d6.license_wikitext == '{{PD-scan|PD-old-assumed-expired}}'


def test_commons_ops_filename_and_wikitext() -> None:
	'''Verify filename sanitization, {{Polona}} source tag, and Institution mapping.'''
	safe = commons_ops.sanitize_commons_filename('Grodno: "Gimnazjum" [ca. 1910]?')
	assert safe == 'Grodno Gimnazjum ca. 1910.jpg'
	assert len(commons_ops.sanitize_commons_filename('А' * 200).encode('utf-8')) <= 230

	rec = polona_client.parse_search_hit(_sample_search_hit(), _sample_object_json())
	dec = rights.evaluate_rights(rec, visual_2d_verified=True, anonymous_published_country='BY', current_year=2026)
	wt = commons_ops.build_commons_wikitext(
		rec,
		dec,
		description_en='Historic postcard of the Grodno Gymnasium (ca. 1910).',
		description_be='Гістарычная паштоўка з гімназіяй у Гродне (каля 1910).',
		categories=('Hrodna', 'Category:1910 postcards'),
	)
	assert '{{Polona|id=681443|url=https://polona.pl/item-view/4a445560-b1a9-450c-a561-99b5d3c818f6?page=0}}' in wt
	assert '{{Institution:National Library, Warsaw}}' in wt
	assert 'Poczt.13813a' in wt
	assert '[[Category:Hrodna]]' in wt
	assert '[[Category:1910 postcards]]' in wt

	art_wt = commons_ops.build_commons_wikitext(
		rec,
		dec,
		description_en='Test engraving.',
		categories=('Hrodna',),
		use_artwork_template=True,
		author_override='{{Creator:Napoleon Orda}}',
		date_override='1875',
	)
	assert '{{Artwork' in art_wt
	assert '|artist = {{Creator:Napoleon Orda}}' in art_wt
	assert '|date = 1875' in art_wt

	sha_hits = commons_ops.parse_allimages_sha1_response({
		'query': {'allimages': [{'title': 'File:Existing.jpg'}, {'name': 'Bare.jpg'}, {'title': 'File:Existing.jpg'}]}
	})
	assert sha_hits == ['File:Existing.jpg', 'File:Bare.jpg']


def test_commons_dedup_id_and_perceptual_layers(tmp_path: Path) -> None:
	'''Verify UUID/old-ID/call-number matching AND cached perceptual dHash matching.'''
	local_img = Image.new('RGB', (800, 600))
	for x in range(800):
		for y in range(600):
			local_img.putpixel((x, y), ((x * 255) // 800, (y * 255) // 600, 128))
	local_path = tmp_path / 'local.jpg'
	local_img.save(local_path, format='JPEG')

	remote_buf = io.BytesIO()
	local_img.resize((1200, 900)).save(remote_buf, format='JPEG')
	remote_bytes = remote_buf.getvalue()

	class _Req:
		def __init__(self, payload: dict) -> None:
			self._payload = payload

		def submit(self) -> dict:
			return self._payload

	class _FakeSite:
		def __init__(self) -> None:
			self.calls = 0

		def simple_request(self, **kwargs: str) -> _Req:
			self.calls += 1
			if kwargs.get('list') == 'search':
				q = kwargs.get('srsearch', '')
				if 'Poczt.13813a' in q:
					return _Req({'query': {'search': [{'title': 'File:Existing Grodno.jpg'}]}})
				return _Req({'query': {'search': []}})
			if kwargs.get('list') == 'categorymembers':
				return _Req({'query': {'categorymembers': [{'title': 'File:HighRes Copy.jpg'}, {'title': 'File:SomeBook.pdf'}]}})
			if kwargs.get('prop') == 'imageinfo':
				return _Req({'query': {'pages': {'1': {'title': 'File:HighRes Copy.jpg', 'imageinfo': [{'width': 1200, 'height': 900, 'thumburl': 'https://example.test/thumb.jpg'}]}}}})
			return _Req({})

	fake = _FakeSite()
	rec = polona_client.parse_search_hit(_sample_search_hit(), _sample_object_json())
	id_hits = commons_dedup.find_commons_id_matches(fake, rec)
	assert len(id_hits) == 1
	assert id_hits[0]['match_type'] == 'call_number'
	assert id_hits[0]['title'] == 'File:Existing Grodno.jpg'

	cache: dict = {}
	with patch.object(commons_dedup, '_fetch_bytes', return_value=remote_bytes):
		hits1 = commons_dedup.find_commons_higher_res_matches(fake, local_path, categories=('Hrodna',), cache=cache)
		calls_after_first = fake.calls
		hits2 = commons_dedup.find_commons_higher_res_matches(fake, local_path, categories=('Hrodna',), cache=cache)
	assert len(hits1) == 1
	assert hits1[0]['title'] == 'File:HighRes Copy.jpg'
	assert hits1[0]['hamming'] == 0
	assert hits2 == hits1
	assert fake.calls == calls_after_first


def test_polona_client_mock_search_fetch_download(tmp_path: Path) -> None:
	'''Verify PolonaClient search, fetch_object, and download_image with mocked HTTP.'''
	client = polona_client.PolonaClient()
	search_payload = json.dumps({'totalElements': 1, 'hits': [_sample_search_hit()], 'aggregations': {}}).encode()
	obj_payload = json.dumps(_sample_object_json()).encode()

	with patch.object(client, '_request_bytes', side_effect=[search_payload, obj_payload, b'jpeg-bytes']):
		tot, hits, _ = client.search('Grodno', keyword_filters={'license': ['Domena Publiczna']}, start_date='1800-01-01', end_date='1930-12-31')
		assert tot == 1
		rec = client.fetch_full_record(hits[0])
		assert len(rec.tiles) == 2
		dest = tmp_path / 'out.jpg'
		raw, sha1_hex, sha256_hex = client.download_image(rec.tiles[0].image_url(), dest)
		assert raw == b'jpeg-bytes'
		assert len(sha1_hex) == 40
		assert len(sha256_hex) == 64


def test_wikidata_claim_target_exists() -> None:
	'''Verify claim_target_exists matches string targets and FilePage-like targets.'''
	class _Target:
		def title(self, with_ns: bool = True) -> str:
			return 'File:Test.jpg' if with_ns else 'Test.jpg'

	class _Claim:
		def __init__(self, target: object) -> None:
			self._t = target

		def getTarget(self) -> object:
			return self._t

	claims = {'P373': [_Claim('Hrodna')], 'P18': [_Claim(_Target())]}
	assert wikidata_ops.claim_target_exists(claims, 'P373', 'Hrodna') is True
	assert wikidata_ops.claim_target_exists(claims, 'P18', 'Test.jpg') is True
	assert wikidata_ops.claim_target_exists(claims, 'P18', 'Other.jpg') is False


def test_wikidata_atomic_edit_helpers() -> None:
	'''Verify add_image_to_wikidata_item and link_commons_category_to_wikidata use single atomic editEntity calls.'''
	import sys
	import types

	recorded_edits: list[dict] = []

	class _FakeSite:
		def login(self) -> None:
			pass

	class _FakeFilePage:
		def __init__(self, site: object, title: str) -> None:
			self._title = title

		def title(self, with_ns: bool = True) -> str:
			return self._title if with_ns else self._title.replace('File:', '', 1)

	class _FakeClaim:
		def __init__(self, repo: object, prop: str) -> None:
			self.prop = prop
			self.target: object = None

		def setTarget(self, target: object) -> None:
			self.target = target

		def toJSON(self) -> dict:
			return {'mainsnak': {'property': self.prop, 'datavalue': {'value': str(self.target)}}}

	class _FakeItemPage:
		def __init__(self, repo: object, qid: str) -> None:
			self.id = qid
			self.claims: dict = {}
			self.sitelinks: dict = {}

		def get(self) -> None:
			pass

		def editEntity(self, data: dict, summary: str = '') -> None:
			recorded_edits.append({'qid': self.id, 'data': data, 'summary': summary})

	fake_pwb = types.ModuleType('pywikibot')
	fake_pwb.config = types.SimpleNamespace(usernames={'wikidata': {}, 'commons': {}})  # type: ignore[attr-defined]
	fake_pwb.Site = lambda *args, **kwargs: _FakeSite()  # type: ignore[attr-defined]
	fake_pwb.ItemPage = _FakeItemPage  # type: ignore[attr-defined]
	fake_pwb.FilePage = _FakeFilePage  # type: ignore[attr-defined]
	fake_pwb.Claim = _FakeClaim  # type: ignore[attr-defined]

	with patch.dict(sys.modules, {'pywikibot': fake_pwb}):
		ok = wikidata_ops.add_image_to_wikidata_item('Q123', 'File:Sample.jpg', 'https://polona.pl/item-view/abc?page=0', 'add P18')
		res = wikidata_ops.link_commons_category_to_wikidata('Q123', 'Category:Sample Cat', 'link cat')

	assert ok is True
	assert res == {'p373_added': True, 'sitelink_added': True}
	assert len(recorded_edits) == 2
	assert 'references' in recorded_edits[0]['data']['claims'][0]
	assert recorded_edits[1]['data']['sitelinks']['commonswiki']['title'] == 'Category:Sample Cat'


def test_commons_ops_upload_retries_transient_stashfailed(tmp_path: Path) -> None:
	'''Verify upload_to_commons retries transient Swift stashfailed API errors cleanly.'''
	import sys
	import types

	img_path = tmp_path / 'map.jpg'
	img_path.write_bytes(b'fake-jpeg-data')
	attempts = {'count': 0}

	class _FakeAPIError(Exception):
		def __init__(self, code: str, info: str) -> None:
			super().__init__(f'{code}: {info}')
			self.code = code
			self.info = info

	class _FakeFileInfo:
		sha1 = 'a' * 40
		size = 14
		width = 1000
		height = 800

	class _FakeFilePage:
		def __init__(self, site: object, title: str) -> None:
			self._title = title

		def exists(self) -> bool:
			return False

		def title(self) -> str:
			return self._title

		def full_url(self) -> str:
			return f'https://commons.wikimedia.org/wiki/{self._title}'

		@property
		def latest_file_info(self) -> _FakeFileInfo:
			return _FakeFileInfo()

	class _FakeSite:
		def login(self) -> None:
			pass

		def upload(self, *args: object, **kwargs: object) -> bool:
			attempts['count'] += 1
			if attempts['count'] == 1:
				raise _FakeAPIError('stashfailed', 'An unknown error occurred in storage backend "local-swift-eqiad".')
			return True

	fake_pwb = types.ModuleType('pywikibot')
	fake_pwb.config = types.SimpleNamespace(usernames={'commons': {}})  # type: ignore[attr-defined]
	fake_pwb.Site = lambda *args, **kwargs: _FakeSite()  # type: ignore[attr-defined]
	fake_pwb.FilePage = _FakeFilePage  # type: ignore[attr-defined]
	fake_pwb.exceptions = types.SimpleNamespace(APIError=_FakeAPIError)  # type: ignore[attr-defined]

	with patch.dict(sys.modules, {'pywikibot': fake_pwb}), patch.object(commons_ops.time, 'sleep', return_value=None):
		result = commons_ops.upload_to_commons(img_path, 'Test_Map.jpg', '== desc ==', 'test summary', max_attempts=3)

	assert attempts['count'] == 2
	assert result['title'] == 'File:Test_Map.jpg'
	assert result['sha1'] == 'a' * 40
