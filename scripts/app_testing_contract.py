"""Offline integrity checks for optional app-user-testing JSON reports.

No artifact fetching, agent execution, scoring, canonical writes or live acceptance proof.
"""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit


def validate_report(report, kinds):
    """Reject inconsistent evidence claims; return the original report without mutation."""
    def check(condition, message):
        if not condition:
            raise ValueError(message)

    def obj(value, label):
        check(isinstance(value, dict), f'{label}: expected object')
        return value

    def text(value, label):
        check(isinstance(value, str) and bool(value.strip()), f'{label}: expected nonempty text')
        return value

    def fields(value, names, label):
        obj(value, label)
        for name in names.split():
            text(value.get(name), f'{label}.{name}')

    def flag(value, label):
        check(type(value) is bool, f'{label}: expected boolean')

    def texts(value, label, required=False):
        check(isinstance(value, list), f'{label}: expected list')
        check(not required or bool(value), f'{label}: missing evidence/provenance')
        for item in value:
            text(item, label)
        return value

    def rows(name):
        value = report.get(name)
        check(isinstance(value, list), f'{name}: expected list')
        ids = set()
        for row in value:
            obj(row, name)
            key = text(row.get('id'), f'{name}.id')
            check(key not in ids, f'{name}: duplicate ID {key}')
            ids.add(key)
        return value, ids

    def references(value, allowed, label, required=False):
        refs = texts(value, label, required)
        check(set(refs) <= allowed, f'{label}: unknown attempt reference')
        return refs

    def version(value, label):
        check(type(value) is int and value > 0, f'{label}: expected positive integer version')

    def canonical_id(value, label):
        text(value, label)
        check(value == value.strip() and not any(ord(c) < 32 or ord(c) == 127 for c in value),
              f'{label}: padded identifiers or control characters are not canonical')
        return value

    def record_key(value, label):
        canonical_id(value, label)
        scheme = value.partition(':')[0].lower()
        if scheme not in ('http', 'https'):
            return ('opaque', value)  # Unknown schemes/selectors retain exact case and spelling.
        check(not any(c.isspace() for c in value), f'{label}: HTTP(S) refs cannot contain raw whitespace')
        try:
            parsed = urlsplit(value)
            host, port = parsed.hostname, parsed.port
        except ValueError as error:
            raise ValueError(f'{label}: invalid HTTP(S) record ref') from error
        check(bool(host) and bool(parsed.netloc), f'{label}: use an absolute HTTP(S) record ref')
        default_port = 80 if scheme == 'http' else 443
        userinfo = parsed.netloc.rsplit('@', 1)[0] if '@' in parsed.netloc else None
        # Only scheme-defined equivalences. Preserve query/fragment delimiters and all
        # path/query/selector bytes; never fetch, follow redirects or infer server aliases.
        return ('http', scheme, userinfo, host, None if port == default_port else port,
                parsed.path or '/', parsed.query, '?' in value.partition('#')[0],
                parsed.fragment, '#' in value)

    obj(report, 'report')
    schema = report.get('schema_version')
    check(type(schema) is int and schema in (1, 2), 'schema_version: expected legacy 1 or audience-linked 2')
    basis = report.get('basis')
    check(basis in ('supplied_fixture', 'document_review', 'live_agent_attempts'), 'basis: invalid')
    flag(report.get('live_acceptance'), 'live_acceptance')
    check(not report['live_acceptance'] or basis == 'live_agent_attempts',
          'live_acceptance: supplied/document evidence cannot establish live acceptance')
    fields(report.get('target'), 'project_ref build_ref edition environment checked_at', 'target')
    fields(report.get('sources'), 'walkthrough feature_outline marketing_assets', 'sources')
    coverage = report.get('coverage')
    fields(coverage, 'rationale stop_condition', 'coverage')
    flag(coverage.get('independent_reviews'), 'coverage.independent_reviews')
    check(not coverage['independent_reviews'] or basis == 'live_agent_attempts',
          'coverage: fictional/document reviewers are not independent live agents')
    for name in ('max_runs', 'max_task_attempts'):
        check(type(coverage.get(name)) is int and coverage[name] >= 0, f'coverage.{name}: invalid budget')

    persona_versions = {}
    attributes = ('target_segment', 'goals_jobs', 'experience_context', 'constraints_budget',
                  'decision_criteria', 'expectations_frictions', 'personality',
                  'communication_style', 'review_style')
    audience = None
    if schema == 1:
        check('audience_review' not in report, 'legacy report: audience linkage requires schema version 2')
    else:
        audience = report.get('audience_review')
        fields(audience, 'source_id source_ref', 'audience_review')
        canonical_id(audience['source_id'], 'audience_review.source_id')
        audience_key = record_key(audience['source_ref'], 'audience_review.source_ref')
        version(audience.get('version'), 'audience_review.version')
        state = audience.get('state')
        check(state in ('prepared', 'saved', 'supplied'), 'audience_review.state: invalid')
        if state == 'saved':
            check(basis != 'supplied_fixture', 'fixture: cannot claim real persona persistence')
            text(audience.get('readback_ref'), 'audience_review.readback_ref')
        if state == 'supplied':
            check(basis == 'supplied_fixture', 'audience_review: supplied personas are fixture evidence only')
        fields(audience.get('input_refs'),
               'marketing_assets walkthrough feature_outline existing_icps market_audience_evidence marketing_crosswalk',
               'audience_review.input_refs')
        reconciliation = audience.get('icp_reconciliation')
        fields(reconciliation, 'rationale', 'audience_review.icp_reconciliation')
        outcome = reconciliation.get('outcome')
        check(outcome in ('reused', 'extended', 'none_found', 'unavailable'), 'icp_reconciliation.outcome: invalid')
        icp_refs = texts(reconciliation.get('source_refs'), 'icp_reconciliation.source_refs',
                         required=outcome in ('reused', 'extended'))
        profiles = audience.get('personas')
        check(isinstance(profiles, list), 'audience_review.personas: expected list')
        canonical_refs = {}
        canonical_ids = {}
        canonical_origins = {}
        for profile in profiles:
            fields(profile, 'source_id source_ref origin_review_ref', 'persona')
            canonical_id(profile['source_id'], 'persona.source_id')
            profile_key = record_key(profile['source_ref'], 'persona.source_ref')
            origin_key = record_key(profile['origin_review_ref'], 'persona.origin_review_ref')
            version(profile.get('version'), 'persona.version')
            version(profile.get('origin_review_version'), 'persona.origin_review_version')
            check(origin_key == audience_key and
                  profile['origin_review_version'] <= audience['version'],
                  'persona: preserve first audience-review provenance')
            key = (profile['source_id'], profile['version'])
            check(key not in persona_versions, 'persona: duplicate snapshot version')
            check(canonical_refs.setdefault(profile['source_id'], profile_key) == profile_key,
                  'persona: canonical source ref changed across versions')
            check(canonical_ids.setdefault(profile_key, profile['source_id']) == profile['source_id'],
                  'persona: canonical record ref aliases different source IDs')
            origin = (origin_key, profile['origin_review_version'])
            check(canonical_origins.setdefault(profile['source_id'], origin) == origin,
                  'persona: first-review origin changed across versions')
            persona_versions[key] = profile
            texts(profile.get('history_refs'), 'persona.history_refs', required=True)
            if profile['version'] > 1:
                text(profile.get('change_note'), 'persona.change_note')
                check(len(profile['history_refs']) > 1, 'persona: retain prior version history')
            context = texts(profile.get('source_context_refs'), 'persona.source_context_refs', required=True)
            matched_icps = texts(profile.get('icp_source_refs'), 'persona.icp_source_refs')
            check(set(matched_icps) <= set(icp_refs), 'persona: ICP links absent from reconciliation')
            obj(profile.get('attributes'), 'persona.attributes')
            for name in attributes:
                attribute = profile['attributes'].get(name)
                fields(attribute, 'value basis', f'persona.{name}')
                check(attribute['basis'] in ('documented', 'hypothesis'),
                      'persona: unsupported traits are hypotheses, not research or approval')
                sources = texts(attribute.get('source_refs'), f'persona.{name}.source_refs',
                                required=attribute['basis'] == 'documented')
                check(set(sources) <= set(context), 'persona: attribute source missing from source context')
                check((set(sources) & set(icp_refs)) <= set(matched_icps),
                      'persona: preserve matched canonical ICP links')
                if attribute['basis'] == 'hypothesis':
                    text(attribute.get('hypothesis_note'), f'persona.{name}.hypothesis_note')
        for (source_id, number), profile in persona_versions.items():
            for (other_id, earlier), previous in persona_versions.items():
                if source_id == other_id and earlier < number:
                    check(set(previous['history_refs']) <= set(profile['history_refs']),
                          'persona: later snapshot erased retained history')

    reviewers, reviewer_ids = rows('reviewers')
    check(len(reviewers) <= coverage['max_runs'], 'coverage: run budget exceeded')
    check(not coverage['independent_reviews'] or bool(reviewers), 'coverage: no independent reviews ran')
    run_refs, contexts = set(), set()
    assigned_personas, assigned_profiles, assigned_styles = set(), set(), set()
    for reviewer in reviewers:
        fields(reviewer, 'persona run_ref model context_ref', 'reviewer')
        obj(reviewer.get('model_options'), 'reviewer.model_options')
        flag(reviewer.get('fresh_context'), 'reviewer.fresh_context')
        texts(reviewer.get('context_sources'), 'reviewer.context_sources', required=True)
        texts(reviewer.get('limitations'), 'reviewer.limitations')
        if schema == 1:
            check('persona_ref' not in reviewer, 'legacy report: persona assignment requires schema version 2')
        else:
            binding = reviewer.get('persona_ref')
            fields(binding, 'source_id source_ref', 'reviewer.persona_ref')
            canonical_id(binding['source_id'], 'reviewer.persona_ref.source_id')
            binding_key = record_key(binding['source_ref'], 'reviewer.persona_ref.source_ref')
            version(binding.get('version'), 'reviewer.persona_ref.version')
            profile = persona_versions.get((binding['source_id'], binding['version']))
            check(profile is not None and binding_key == record_key(profile['source_ref'], 'persona.source_ref'),
                  'reviewer: unknown saved persona source/version')
            check(binding_key not in assigned_personas,
                  'reviewer: use different saved personas (canonical records, not versions or aliases)')
            fingerprint = tuple(profile['attributes'][name]['value'].strip().casefold() for name in attributes)
            check(fingerprint not in assigned_profiles, 'reviewer: relabelled clone is not a different profile')
            style = tuple(profile['attributes'][name]['value'].strip().casefold()
                          for name in ('personality', 'communication_style', 'review_style'))
            check(style not in assigned_styles, 'reviewer: different audience labels need distinct saved personalities')
            assigned_personas.add(binding_key)
            assigned_profiles.add(fingerprint)
            assigned_styles.add(style)
            required_context = {audience['source_ref'], profile['source_ref'], *profile['source_context_refs']}
            check(required_context <= set(reviewer['context_sources']),
                  'reviewer: saved persona and audience source context must be supplied')
            if basis == 'live_agent_attempts':
                check(audience['state'] == 'saved', 'reviewer: save/read back personas before live assignment')
        check(reviewer['run_ref'] not in run_refs, 'reviewer: reused run is not independent')
        if coverage['independent_reviews']:
            check(reviewer['context_ref'] not in contexts, 'reviewer: reused context is not independent')
            check(reviewer['fresh_context'], 'reviewer: independent live review needs fresh context')
        run_refs.add(reviewer['run_ref'])
        contexts.add(reviewer['context_ref'])
        if not reviewer['fresh_context']:
            check(bool(reviewer['limitations']), 'reviewer: disclose shared context limitation')

    attempts, attempt_ids = rows('attempts')
    check(len(attempts) <= coverage['max_task_attempts'], 'coverage: task-attempt budget exceeded')
    evidenced = set()
    live_passes = set()
    returned_reviewers = set()
    for attempt in attempts:
        fields(attempt, 'task initial_state action expected observed', 'attempt')
        reviewer_id = attempt.get('reviewer_id')
        if reviewer_id is not None:
            text(reviewer_id, 'attempt.reviewer_id')
            check(reviewer_id in reviewer_ids, 'attempt: unknown reviewer')
        status = attempt.get('status')
        check(status in ('PASS', 'FAIL', 'BLOCKED', 'NOT RUN'), 'attempt.status: invalid')
        evidence_type = attempt.get('evidence_type')
        check(evidence_type in ('live_ui', 'document', 'supplied_fixture', 'none'), 'attempt.evidence_type: invalid')
        refs = texts(attempt.get('evidence_refs'), 'attempt.evidence_refs')
        limitations = texts(attempt.get('limitations'), 'attempt.limitations')
        if basis == 'supplied_fixture':
            check(evidence_type in ('supplied_fixture', 'none'), 'fixture: cannot claim live/document execution')
        if basis == 'document_review':
            check(evidence_type in ('document', 'none'), 'document review: cannot claim UI execution')
        if evidence_type == 'live_ui':
            check(basis == 'live_agent_attempts' and attempt.get('reviewer_id') in reviewer_ids,
                  'live UI evidence needs an actual reviewer')
            check(bool(refs), 'live UI evidence needs an observation reference, including partial/blocked results')
        if status in ('PASS', 'FAIL'):
            check(bool(refs) and evidence_type != 'none', 'attempt: result needs observed evidence')
            evidenced.add(attempt['id'])
            if status == 'PASS':
                if evidence_type == 'live_ui':
                    live_passes.add(attempt['id'])
        else:
            check(bool(limitations), 'attempt: blocked/unrun needs a limitation')
        if coverage['independent_reviews']:
            check(evidence_type in ('live_ui', 'none'),
                  'coverage: supplied/document evidence is not a returned live task result')
            check(reviewer_id is not None, 'coverage: independent task result needs reviewer attribution')
            returned_reviewers.add(reviewer_id)
    if coverage['independent_reviews']:
        check(returned_reviewers == reviewer_ids,
              'coverage: every independent reviewer needs an attributed task result, including blocked/unrun')
    if report['live_acceptance']:
        text(report.get('acceptance_ref'), 'live_acceptance.acceptance_ref')
        check(bool(live_passes), 'live_acceptance: no live UI pass')

    claims, _ = rows('claims')
    for claim in claims:
        fields(claim, 'text source_ref', 'claim')
        verdict = claim.get('verdict')
        check(verdict in ('supported', 'contradicted', 'unverified'), 'claim.verdict: invalid')
        refs = references(claim.get('attempt_ids'), attempt_ids, 'claim.attempt_ids')
        limitations = texts(claim.get('limitations'), 'claim.limitations')
        links = claim.get('evidence_links')
        check(isinstance(links, list), 'claim.evidence_links: declare each attempt\'s relation to the claim')
        linked = set()
        relations = set()
        for link in links:
            fields(link, 'attempt_id relation rationale', 'claim.evidence_link')
            attempt_id = link['attempt_id']
            check(attempt_id in refs and attempt_id not in linked,
                  'claim.evidence_links: unknown or duplicate selected attempt')
            linked.add(attempt_id)
            relation = link['relation']
            check(relation in ('supports', 'contradicts', 'inconclusive', 'outside_scope'),
                  'claim.evidence_link.relation: invalid')
            if relation in ('supports', 'contradicts'):
                check(attempt_id in evidenced, 'claim: directional evidence needs an observed task result')
            relations.add(relation)
        check(linked == set(refs), 'claim.evidence_links: explain every selected attempt')
        qualification = claim.get('qualification')
        if qualification is not None:
            fields(qualification, 'scope counterevidence', 'claim.qualification')
            check(bool(limitations), 'claim: qualification needs explicit limitations')
        if verdict in ('supported', 'contradicted'):
            direction = 'supports' if verdict == 'supported' else 'contradicts'
            check(direction in relations, 'claim: verdict needs matching directional evidence')
            if relations - {direction}:
                check(qualification is not None and bool(limitations),
                      'claim: mixed evidence needs explicit scope, counterevidence treatment and limitations')
        else:
            check(bool(limitations), 'claim: unverified needs a limitation')

    routes, _ = rows('routes')
    for route in routes:
        fields(route, 'source_id source_ref source_revision destination_ref readiness next_prompt', 'route')
        check(route.get('kind') in kinds, 'route.kind: use canonical work types')
        check(route.get('finding_route') in ('content_gap', 'usability_defect', 'idea', 'proposal_change'),
              'route.finding_route: invalid')
        flag(route.get('owner_decision_needed'), 'route.owner_decision_needed')
        references(route.get('attempt_ids'), attempt_ids, 'route.attempt_ids')
        texts(route.get('provenance_refs'), 'route.provenance_refs', required=True)
        texts(route.get('dissent_refs'), 'route.dissent_refs')
        if route.get('duplicate_of') is not None:
            text(route['duplicate_of'], 'route.duplicate_of')
        fields(route.get('priority'),
               'impact repeatability claim_severity reach dependencies confidence effort cost', 'priority')
        origin = obj(route.get('origin'), 'route.origin')
        check(origin.get('classification') in ('strategic', 'technical', 'both', 'unclassified'),
              'route.origin.classification: invalid')
        for name, required in (('idea', 'source_id stage'), ('proposal', 'source_id canonical_ref')):
            check(name in origin, f'route.origin.{name}: missing independent origin field')
            if origin[name] is not None:
                fields(origin[name], required, f'origin.{name}')
                texts(origin[name].get('history_refs'), f'origin.{name}.history_refs', required=True)
        promotion = route.get('promotion')
        if promotion is not None:
            fields(promotion, 'canonical_proposal_ref idea_backlink_ref', 'promotion')
            texts(promotion.get('history_refs'), 'promotion.history_refs', required=True)
            check(origin['idea'] is not None and origin['proposal'] is not None,
                  'promotion: preserve idea and proposal origins independently')
            check(promotion['canonical_proposal_ref'] == origin['proposal']['canonical_ref'],
                  'promotion: link canonical project proposal')

    recording = obj(report.get('recording'), 'recording')
    flag(recording.get('requested'), 'recording.requested')
    flag(recording.get('playback_verified'), 'recording.playback_verified')
    texts(recording.get('limitations'), 'recording.limitations')
    status = recording.get('status')
    check(status in ('NOT REQUESTED', 'INCOMPLETE', 'COMPLETE'), 'recording.status: invalid')
    check(recording['requested'] == (status != 'NOT REQUESTED'), 'recording: request/status mismatch')
    if status == 'COMPLETE':
        check(basis == 'live_agent_attempts', 'recording: supplied/document evidence cannot complete recording')
        fields(recording, 'stream_start_ref finalized_asset_ref library_ref', 'recording')
        check(recording['playback_verified'], 'recording: missing finalized playback verification')
    elif status == 'INCOMPLETE':
        check(bool(recording['limitations']), 'recording: incomplete needs limitation')

    handoff = obj(report.get('handoff'), 'handoff')
    text(handoff.get('next_prompt'), 'handoff.next_prompt')
    check(handoff.get('reporting_state') in ('prepared', 'persisted', 'unavailable'), 'handoff.reporting_state: invalid')
    if handoff['reporting_state'] == 'persisted':
        check(basis != 'supplied_fixture', 'fixture: cannot claim persisted canonical updates')
        text(handoff.get('readback_ref'), 'handoff.readback_ref')
    flag(handoff.get('publication_authorized'), 'handoff.publication_authorized')
    if handoff['publication_authorized']:
        check(basis != 'supplied_fixture', 'fixture: cannot authorize publication')
        text(handoff.get('approval_ref'), 'handoff.approval_ref')
    check(handoff.get('retest_status') in ('PASS', 'FAIL', 'BLOCKED', 'NOT RUN'), 'handoff.retest_status: invalid')
    if handoff['retest_status'] in ('PASS', 'FAIL'):
        check(basis == 'live_agent_attempts', 'retest: no live retest from supplied/document evidence')
        text(handoff.get('retest_ref'), 'handoff.retest_ref')
    return report


def canonical_kinds(root):
    """Read the maintained vocabulary; never create a second Kind list."""
    for line in (root / 'workflows/WORK_TYPES.md').read_text().splitlines():
        if line.startswith('Kinds: '):
            return line.removeprefix('Kinds: ').removesuffix('.').split(', ')
    raise ValueError('Canonical Kind vocabulary unavailable')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    try:
        validate_report(json.loads(args.report.read_text()), canonical_kinds(Path(__file__).resolve().parents[1]))
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')
    print('PASS: report integrity only; artifacts and live behavior not verified')
