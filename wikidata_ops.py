'''Wikidata helpers for linking Polona.pl Wikimedia Commons uploads and periodical categories.'''

import os
from pathlib import Path
from typing import Any

from commons_ops import DEFAULT_PYWIKIBOT_DIR


def claim_target_exists(claims: dict[str, list[Any]], prop: str, target_value: str) -> bool:
	'''Return True if `claims[prop]` already contains a claim targeting `target_value`.'''
	for claim in claims.get(prop, []):
		target = claim.getTarget()
		if target is None:
			continue
		if isinstance(target, str) and target == target_value:
			return True
		title_fn = getattr(target, 'title', None)
		if callable(title_fn):
			title = str(title_fn(with_ns=False))
			if title == target_value or str(title_fn()) == target_value:
				return True
	return False


def add_image_to_wikidata_item(
	qid: str,
	commons_filename: str,
	source_url: str,
	summary: str,
	pywikibot_dir: Path = DEFAULT_PYWIKIBOT_DIR,
) -> bool:
	'''Add a P18 (image) claim with a P854 Polona reference URL to a Wikidata item.'''
	os.environ.setdefault('PYWIKIBOT_DIR', str(pywikibot_dir))
	import pywikibot

	pywikibot.config.usernames['wikidata']['wikidata'] = 'Vitaly Zdanevich'
	pywikibot.config.usernames['commons']['commons'] = 'Vitaly Zdanevich'
	repo = pywikibot.Site('wikidata', 'wikidata')
	repo.login()
	commons = pywikibot.Site('commons', 'commons')

	item = pywikibot.ItemPage(repo, qid)
	item.get()

	clean_name = commons_filename[len('File:'):] if commons_filename.startswith('File:') else commons_filename
	if claim_target_exists(item.claims, 'P18', clean_name):
		return False

	file_page = pywikibot.FilePage(commons, f'File:{clean_name}')
	claim = pywikibot.Claim(repo, 'P18')
	claim.setTarget(file_page)
	ref = pywikibot.Claim(repo, 'P854')
	ref.setTarget(source_url)
	claim_json = claim.toJSON()
	claim_json['references'] = [{'snaks': {'P854': [ref.toJSON()['mainsnak']]}}]
	item.editEntity({'claims': [claim_json]}, summary=summary)
	return True


def link_commons_category_to_wikidata(
	qid: str,
	category_name: str,
	summary: str,
	pywikibot_dir: Path = DEFAULT_PYWIKIBOT_DIR,
) -> dict[str, bool]:
	'''Ensure a Wikidata item has both P373 and a commonswiki sitelink in one atomic edit.'''
	os.environ.setdefault('PYWIKIBOT_DIR', str(pywikibot_dir))
	import pywikibot

	pywikibot.config.usernames['wikidata']['wikidata'] = 'Vitaly Zdanevich'
	repo = pywikibot.Site('wikidata', 'wikidata')
	repo.login()

	clean_cat = category_name[len('Category:'):] if category_name.startswith('Category:') else category_name
	item = pywikibot.ItemPage(repo, qid)
	item.get()

	patch_data: dict[str, Any] = {}
	p373_added = False
	if not claim_target_exists(item.claims, 'P373', clean_cat):
		claim = pywikibot.Claim(repo, 'P373')
		claim.setTarget(clean_cat)
		patch_data['claims'] = [claim.toJSON()]
		p373_added = True

	sitelink_added = False
	if 'commonswiki' not in item.sitelinks:
		patch_data['sitelinks'] = {'commonswiki': {'site': 'commonswiki', 'title': f'Category:{clean_cat}'}}
		sitelink_added = True

	if patch_data:
		item.editEntity(patch_data, summary=summary)

	return {'p373_added': p373_added, 'sitelink_added': sitelink_added}
