'''Strict runtime zero-image guard for Wikipedia article embeds.

Guarantees that no Wikipedia article in any language is ever edited unless the
live page is a real non-redirect, non-disambiguation article that currently renders
zero article images (checking both wikitext media tags/infobox parameters and
MediaWiki API `prop=info|images|pageimages|revisions|pageprops`, which catches
Wikidata-transcluded infobox portraits, localized redirects, and disambiguation pages).
'''

import json
import re
import urllib.parse
import urllib.request
from typing import Any

USER_AGENT = 'PolonaZeroImageGuard/1.0 (https://commons.wikimedia.org/wiki/User:Vitaly_Zdanevich)'

# Matches explicit file links or galleries in wikitext across en/de/fr/pl/ru/uk/be/be-tarask.
WIKITEXT_FILE_RE = re.compile(
	r'\[\[\s*(?:File|Image|Datei|Bild|Fichier|Plik|Grafika|Файл|Изображение|Выява)\s*:|<\s*gallery\b',
	re.I,
)

# Matches non-empty image parameters inside infobox templates.
INFOBOX_IMAGE_RE = re.compile(
	r'^\s*\|\s*(?:image|image_name|img|grafika|plik|bild|изображение|выява|фото)\s*=\s*([^\n|{}<>]+)',
	re.I | re.M,
)

# Pure UI / maintenance / sister-project / portal / stub template icons that do not illustrate an article.
NON_CONTENT_ICON_RE = re.compile(
	r'(?:'
	r'Commons-logo|Wikisource-logo|Wikidata-logo|Wikiquote-logo|Wiktionary|Wikibooks|Wikinews|Wikivoyage|Wikipedia-logo|Wikipedia_interwiki|'
	r'Question_book|Ambox|Edit-clear|Symbol_|Nuvola_|Crystal_|Gnome-|Fairytale_|Blue_pencil|Lock-|Padlock|'
	r'Speaker_Icon|Sound-icon|Loudspeaker|Gtk-|OOjs_|Information_icon|Merge-|Disambig|P_vip|Qsicon|Folder_|Icon_|'
	r'Red_pog|Cscr-featured|Searchtool|Increase|Decrease|Steady|Stub|Portal|Broom_icon|Wiki_letter_w|'
	r'Text_document|Book_Hexagonal|Books-aj|Edit-find|Check_mark|X_mark|Emblem-|Info_Simple|Magnifying_glass|'
	r'Star_full|Semi-protection|Flag_of_|Coat_of_arms|Blason|COA_|POL_COA|HERB_|Herb_'
	r')',
	re.I,
)

MEDIA_AUDIO_EXT_RE = re.compile(r'\.(?:ogg|oga|ogv|flac|wav|mp3|mid|midi|opus|webm)$', re.I)


def is_content_image_title(title: str) -> bool:
	'''Return True if a MediaWiki `File:` title represents an actual article image rather than an icon or audio clip.'''
	clean = title.split(':', 1)[-1].replace(' ', '_')
	if MEDIA_AUDIO_EXT_RE.search(clean):
		return False
	if clean.lower().endswith('.svg'):
		# Most SVG inclusions on zero-image pages are UI/portal/flag/COA icons; treat non-icon SVGs conservatively as content.
		return not bool(NON_CONTENT_ICON_RE.search(clean))
	if NON_CONTENT_ICON_RE.search(clean):
		return False
	return True


# Matches localized MediaWiki redirect directives across en/de/fr/pl/ru/uk/be/be-tarask.
LOCALIZED_REDIRECT_RE = re.compile(
	r'^\s*#(?:redirect|weiterleitung|redirection|patrz|przekieruj|перенаправление|перенаправлення|перанакіраванне|перанакіраваньне)\b',
	re.I,
)


def evaluate_page_zero_images(page_data: dict[str, Any]) -> tuple[bool, str]:
	'''Evaluate a MediaWiki API page payload and return `(is_zero_image, reason)`.'''
	if 'missing' in page_data:
		return False, 'missing'
	if 'redirect' in page_data:
		return False, 'redirect'
	if 'disambiguation' in page_data.get('pageprops', {}):
		return False, 'disambiguation'
	wikitext = page_data.get('revisions', [{}])[0].get('slots', {}).get('main', {}).get('*', '')
	if LOCALIZED_REDIRECT_RE.match(wikitext):
		return False, 'redirect'
	pageimage = page_data.get('pageimage')
	if pageimage and is_content_image_title(str(pageimage)):
		return False, f'pageimage:{pageimage}'
	if WIKITEXT_FILE_RE.search(wikitext):
		return False, 'wikitext_file_or_gallery'
	for m in INFOBOX_IMAGE_RE.finditer(wikitext):
		val = m.group(1).strip()
		if val and not val.startswith('<!--'):
			return False, f'infobox_image:{val[:60]}'
	content_images = [
		im.get('title', '')
		for im in page_data.get('images', [])
		if im.get('title') and is_content_image_title(im['title'])
	]
	if content_images:
		return False, f'rendered_images:{content_images[:3]}'
	return True, 'zero_images'


def check_live_zero_images(lang: str, title: str, *, timeout: int = 20) -> tuple[bool, str]:
	'''Query live Wikipedia API (`prop=info|images|pageimages|revisions|pageprops`) and confirm zero images.'''
	params = urllib.parse.urlencode({
		'action': 'query',
		'format': 'json',
		'titles': title,
		'prop': 'info|images|pageimages|revisions|pageprops',
		'imlimit': '50',
		'rvprop': 'content',
		'rvslots': 'main',
	})
	url = f'https://{lang}.wikipedia.org/w/api.php?{params}'
	req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
	with urllib.request.urlopen(req, timeout=timeout) as resp:
		data = json.loads(resp.read().decode('utf-8'))
	page_data = next(iter(data.get('query', {}).get('pages', {}).values()))
	return evaluate_page_zero_images(page_data)
