'''Conservative dual-jurisdiction (Poland/EU + US) legal eligibility gate for Polona.pl uploads.

Polona's own "Domena Publiczna" badge reflects Polish/EU copyright law ONLY and
does NOT guarantee United States public-domain status (URAA restoration on
1 January 1996). Every file uploaded to Wikimedia Commons must be public domain
in BOTH its source country (Poland/EU or historical jurisdiction) AND the
United States.

Legal references:
- https://commons.wikimedia.org/wiki/Commons:Copyright_rules_by_territory/Poland
- https://commons.wikimedia.org/wiki/Commons:Copyright_rules_by_territory/Belarus
- https://commons.wikimedia.org/wiki/Commons:Copyright_rules_by_territory/Russia
- https://commons.wikimedia.org/wiki/Template:PD-Poland
- https://commons.wikimedia.org/wiki/Template:PD-1996
- https://commons.wikimedia.org/wiki/Template:PD-old-auto-expired
- https://commons.wikimedia.org/wiki/Template:PD-old-auto-1996
'''

from dataclasses import dataclass
from datetime import datetime, timezone

from polona_client import PolonaRecord, extract_author_death_year


# On the US URAA date (1 January 1996), Poland's Act of 4 February 1994
# granted a 50-year post-mortem term (extended to 70 years only in 2000).
# Authors who died in or before 1945 were already PD in Poland on 1996-01-01.
POLAND_URAA_1996_MAX_DEATH_YEAR = 1945

# Under the same 1994 Act in force on 1996-01-01, anonymous/corporate Polish
# works published in or before 1945 were already PD in Poland on 1996-01-01.
POLAND_URAA_1996_MAX_ANON_PUB_YEAR = 1945

# Under Art. 3 of the Polish Copyright Act of 29 March 1926 and Art. 2 of the
# Act of 10 July 1952, photographs published in Poland before 23 May 1994
# without an explicit copyright notice entered PD in Poland immediately and
# stayed PD on 1996-01-01 (Template:PD-Poland). Cap at 1993 for safety.
POLAND_NO_NOTICE_PHOTO_MAX_YEAR = 1993

ANONYMOUS_PRE_CUTOFF_COUNTRY_TAGS = {
	'PL': 'PD-anon-70-EU',
	'EU': 'PD-anon-70-EU',
	'BY': 'PD-Belarus',
	'RU': 'PD-Russia-expired',
	'US': '',
}

ART_CATEGORIES = frozenset({'grafika i rysunek', 'rysunek', 'grafika', 'malarstwo'})


@dataclass(frozen=True)
class RightsDecision:
	'''Result of evaluating whether a Polona.pl scan may be uploaded to Commons.'''

	eligible: bool
	reason: str
	license_wikitext: str
	latest_creation_year: int | None
	verified_death_year: int | None


def _is_art_record(record: PolonaRecord) -> bool:
	'''Return True when the record represents a fine-art drawing/engraving/painting.'''
	return any(c.lower() in ART_CATEGORIES for c in record.categories)


def _resolve_death_years(
	creators: tuple[str, ...],
	author_death_years: dict[str, int] | None,
) -> tuple[dict[str, int], list[str]]:
	'''Resolve verified death years from explicit overrides and NUKAT authority strings.'''
	overrides = author_death_years or {}
	resolved: dict[str, int] = {}
	missing: list[str] = []
	for creator in creators:
		if creator in overrides:
			resolved[creator] = overrides[creator]
			continue
		parsed = extract_author_death_year(creator)
		if parsed is not None:
			resolved[creator] = parsed
		else:
			missing.append(creator)
	return resolved, missing


def evaluate_rights(
	record: PolonaRecord,
	*,
	visual_2d_verified: bool,
	author_death_years: dict[str, int] | None = None,
	allow_anonymous_override: bool = False,
	is_polish_photo_no_notice: bool = False,
	anonymous_published_country: str = '',
	published_pre_cutoff: bool = True,
	source_country_name: str = 'Poland',
	current_year: int | None = None,
) -> RightsDecision:
	'''Evaluate dual-jurisdiction (source country + US) public-domain status for one Polona scan.'''
	now_year = current_year if current_year is not None else datetime.now(timezone.utc).year
	us_pub_cutoff = now_year - 96  # 1930 in 2026
	latest_year = record.end_year or record.start_year
	wrapper = 'PD-Art' if _is_art_record(record) else 'PD-scan'

	if not record.is_public_domain_claimed or record.copyright_protected:
		return RightsDecision(
			eligible=False,
			reason='Polona record is marked copyright-protected or lacks Domena Publiczna status',
			license_wikitext='',
			latest_creation_year=latest_year,
			verified_death_year=None,
		)

	if not visual_2d_verified:
		return RightsDecision(
			eligible=False,
			reason='visual 2D faithful-reproduction verification required',
			license_wikitext='',
			latest_creation_year=latest_year,
			verified_death_year=None,
		)

	# Polish photographs published <= 1993 without explicit copyright reservation (Template:PD-Poland)
	if is_polish_photo_no_notice:
		if latest_year is None:
			return RightsDecision(
				eligible=False,
				reason='missing bounded creation year for Polish photograph',
				license_wikitext='',
				latest_creation_year=None,
				verified_death_year=None,
			)
		if latest_year > POLAND_NO_NOTICE_PHOTO_MAX_YEAR:
			return RightsDecision(
				eligible=False,
				reason=f'Polish photograph year {latest_year} exceeds no-notice cutoff {POLAND_NO_NOTICE_PHOTO_MAX_YEAR}',
				license_wikitext='',
				latest_creation_year=latest_year,
				verified_death_year=None,
			)
		return RightsDecision(
			eligible=True,
			reason=f'Polish photograph published <= {latest_year} without copyright notice (PD-Poland / URAA 1996)',
			license_wikitext='{{PD-Poland}}',
			latest_creation_year=latest_year,
			verified_death_year=None,
		)

	# Case 1: Named creators present -> verify every creator's death year (life+70 EU AND US PD)
	if record.creators and not allow_anonymous_override:
		resolved, missing = _resolve_death_years(record.creators, author_death_years)
		if missing:
			return RightsDecision(
				eligible=False,
				reason=f'missing verified death year for creator(s): {", ".join(missing)}',
				license_wikitext='',
				latest_creation_year=latest_year,
				verified_death_year=None,
			)
		max_death = max(resolved.values())
		if now_year - max_death <= 70:
			return RightsDecision(
				eligible=False,
				reason=f'not >70 years pma in EU/Poland (latest death {max_death})',
				license_wikitext='',
				latest_creation_year=latest_year,
				verified_death_year=max_death,
			)
		is_us_pub_pd = published_pre_cutoff and latest_year is not None and latest_year <= us_pub_cutoff
		is_uraa_pd = max_death <= POLAND_URAA_1996_MAX_DEATH_YEAR
		if not (is_us_pub_pd or is_uraa_pd):
			return RightsDecision(
				eligible=False,
				reason=f'not confirmed US PD (death={max_death} > {POLAND_URAA_1996_MAX_DEATH_YEAR}, year={latest_year})',
				license_wikitext='',
				latest_creation_year=latest_year,
				verified_death_year=max_death,
			)
		if is_us_pub_pd:
			tags = f'{{{{{wrapper}|PD-old-auto-expired|deathyear={max_death}}}}}'
		else:
			tags = f'{{{{{wrapper}|PD-old-auto-1996|deathyear={max_death}|country={source_country_name}}}}}'
		return RightsDecision(
			eligible=True,
			reason=f'verified creator death {max_death} satisfies EU/Poland and US public domain',
			license_wikitext=tags,
			latest_creation_year=latest_year,
			verified_death_year=max_death,
		)

	# Case 2: Anonymous / institutional / corporate work
	if latest_year is None:
		return RightsDecision(
			eligible=False,
			reason='missing bounded creation year for anonymous work',
			license_wikitext='',
			latest_creation_year=None,
			verified_death_year=None,
		)

	if not published_pre_cutoff:
		return RightsDecision(
			eligible=False,
			reason='unpublished anonymous work requires explicit publication/URAA verification',
			license_wikitext='',
			latest_creation_year=latest_year,
			verified_death_year=None,
		)

	if anonymous_published_country:
		if anonymous_published_country == 'PL_URAA_1996':
			if latest_year <= POLAND_URAA_1996_MAX_ANON_PUB_YEAR and (now_year - latest_year > 70):
				return RightsDecision(
					eligible=True,
					reason=f'anonymous/corporate Polish work dated <= {latest_year} (PD in Poland on 1996-01-01 and >70y EU)',
					license_wikitext=f'{{{{{wrapper}|PD-1996|country=Poland}}}}\n{{{{PD-anon-70-EU}}}}',
					latest_creation_year=latest_year,
					verified_death_year=None,
				)
			return RightsDecision(
				eligible=False,
				reason=f'anonymous Polish work year {latest_year} exceeds URAA 1996 cutoff {POLAND_URAA_1996_MAX_ANON_PUB_YEAR}',
				license_wikitext='',
				latest_creation_year=latest_year,
				verified_death_year=None,
			)
		if anonymous_published_country not in ANONYMOUS_PRE_CUTOFF_COUNTRY_TAGS:
			return RightsDecision(
				eligible=False,
				reason=f'unsupported anonymous published country: {anonymous_published_country}',
				license_wikitext='',
				latest_creation_year=latest_year,
				verified_death_year=None,
			)
		if latest_year <= us_pub_cutoff:
			extra_tag = ANONYMOUS_PRE_CUTOFF_COUNTRY_TAGS[anonymous_published_country]
			wt = f'{{{{{wrapper}|PD-US-expired}}}}' + (f'\n{{{{{extra_tag}}}}}' if extra_tag else '')
			return RightsDecision(
				eligible=True,
				reason=f'anonymous published work ({anonymous_published_country}) dated <= {latest_year} (<= US cutoff {us_pub_cutoff})',
				license_wikitext=wt,
				latest_creation_year=latest_year,
				verified_death_year=None,
			)
		return RightsDecision(
			eligible=False,
			reason=f'anonymous published work year {latest_year} is newer than US cutoff {us_pub_cutoff}',
			license_wikitext='',
			latest_creation_year=latest_year,
			verified_death_year=None,
		)

	# Case 2b: Strict >120-year rule when no jurisdiction override is specified
	max_anonymous_year = now_year - 121  # 1905 in 2026
	if latest_year > max_anonymous_year:
		return RightsDecision(
			eligible=False,
			reason=f'anonymous work year {latest_year} is newer than {max_anonymous_year}',
			license_wikitext='',
			latest_creation_year=latest_year,
			verified_death_year=None,
		)

	return RightsDecision(
		eligible=True,
		reason=f'unattributed 2D work dated <= {latest_year} (>120 years old, pre-US cutoff)',
		license_wikitext=f'{{{{{wrapper}|PD-old-assumed-expired}}}}',
		latest_creation_year=latest_year,
		verified_death_year=None,
	)
