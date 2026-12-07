"""Offline integrity checks for optional app-user-testing JSON reports.

No artifact fetching, agent execution, scoring, canonical writes or live acceptance proof.
"""
import argparse
import json
from pathlib import Path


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

    obj(report, 'report')
    check(type(report.get('schema_version')) is int and report['schema_version'] == 1,
          'schema_version: expected 1')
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

    reviewers, reviewer_ids = rows('reviewers')
    check(len(reviewers) <= coverage['max_runs'], 'coverage: run budget exceeded')
    check(not coverage['independent_reviews'] or bool(reviewers), 'coverage: no independent reviews ran')
    run_refs, contexts = set(), set()
    for reviewer in reviewers:
        fields(reviewer, 'persona run_ref model context_ref', 'reviewer')
        obj(reviewer.get('model_options'), 'reviewer.model_options')
        flag(reviewer.get('fresh_context'), 'reviewer.fresh_context')
        texts(reviewer.get('context_sources'), 'reviewer.context_sources', required=True)
        texts(reviewer.get('limitations'), 'reviewer.limitations')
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
